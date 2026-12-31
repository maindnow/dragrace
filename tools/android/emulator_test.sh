#!/usr/bin/env bash
# Smoke test on a Pixel 9 Pro AVD (1280x2856). Works without KVM (very slow: boot 10-40 min).
# Usage: tools/android/emulator_test.sh [apk]          install + test (boots the emulator if needed)
#        tools/android/emulator_test.sh --boot         only create/boot the emulator
#        DEBUG_APK=path/app-debug.apk ... [apk]        also test crash recovery + old-WebView screen
#        tools/android/emulator_test.sh --stop
# Env: ANDROID_HOME, OUT (screenshots/logs), BOOT_TIMEOUT / PAGE_TIMEOUT (seconds).
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export ANDROID_HOME="${ANDROID_HOME:-/opt/android-sdk}"
ADB="$ANDROID_HOME/platform-tools/adb"
SM="$ANDROID_HOME/cmdline-tools/latest/bin"
IMAGE="${IMAGE:-system-images;android-36;default;x86_64}"   # any installed/installable system image
AVD="${AVD:-neon402_pixel9pro_$(echo "$IMAGE" | cut -d';' -f2,3 | tr ';-' '__')}"
SERIAL=emulator-5554
PKG=ch.maind.neon402
OUT="${OUT:-$ROOT/test-results/android}"
BOOT_TIMEOUT="${BOOT_TIMEOUT:-3600}"
PAGE_TIMEOUT="${PAGE_TIMEOUT:-600}"
mkdir -p "$OUT"
FAILS=0
adbs() { timeout "${T:-120}" "$ADB" -s "$SERIAL" "$@"; }
ok()   { echo "PASS  $*"; }
bad()  { echo "FAIL  $*"; FAILS=$((FAILS+1)); }
note() { echo "NOTE  $*"; }
booted() { [[ "$(T=30 adbs shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]]; }

boot() {
  booted && return 0
  [[ -d $ANDROID_HOME/$(echo "$IMAGE" | tr ';' '/') ]] || yes | "$SM/sdkmanager" "$IMAGE" >/dev/null
  if ! "$ANDROID_HOME/emulator/emulator" -list-avds 2>/dev/null | grep -qx "$AVD"; then
    echo no | "$SM/avdmanager" create avd -n "$AVD" -k "$IMAGE" -d pixel_9_pro >/dev/null || return 1
    local cfg="${ANDROID_AVD_HOME:-$HOME/.android/avd}/$AVD.avd/config.ini"
    sed -i '/^hw\.ramSize=/d;/^hw\.cpu\.ncore=/d;/^disk\.dataPartition\.size=/d;/^vm\.heapSize=/d' "$cfg"
    printf 'hw.ramSize=4096\nhw.cpu.ncore=%s\ndisk.dataPartition.size=6G\nvm.heapSize=512M\n' "${NCORE:-4}" >> "$cfg"
  fi
  local accel=(); [[ -w /dev/kvm ]] || { accel=(-accel off); export ANDROID_I_WANT_MY_TCG=yes; }
  if ! pgrep -f "avd $AVD" >/dev/null; then
    echo "booting $AVD ${accel[*]:-(kvm)}"
    nohup "$ANDROID_HOME/emulator/emulator" -avd "$AVD" -port 5554 -no-window -no-audio -no-boot-anim \
      -no-snapshot -gpu swiftshader_indirect "${accel[@]}" > "$OUT/emulator.log" 2>&1 &
  fi
  local start=$SECONDS
  until booted; do
    sleep 30   # first: let the launcher exec qemu before checking it is alive
    (( SECONDS - start > BOOT_TIMEOUT )) && { echo "boot timeout, see $OUT/emulator.log" >&2; return 1; }
    pgrep -f "avd $AVD" >/dev/null || { echo "emulator died:" >&2; tail -20 "$OUT/emulator.log" >&2; return 1; }
  done
  echo "booted after $((SECONDS - start)) s"
  if [[ ! -w /dev/kvm ]]; then   # software emulation: give system_server far longer timeouts, restart it once
    adbs root >/dev/null; sleep 5
    adbs shell 'setprop ro.hw_timeout_multiplier 10; stop; setprop sys.boot_completed 0; start'
    until booted; do (( SECONDS - start > BOOT_TIMEOUT )) && return 1; sleep 30; done
  fi
  adbs shell setprop debug.hwui.drawing_enabled true   # ATD images disable drawing
  adbs shell settings put global window_animation_scale 0
  adbs shell settings put global transition_animation_scale 0
  adbs shell settings put global animator_duration_scale 0
  adbs shell settings put global hide_error_dialogs 1
  adbs shell settings put secure immersive_mode_confirmations confirmed
  adbs shell svc power stayon true
  adbs shell wm dismiss-keyguard
  # WM_SIZE=640x1428 WM_DENSITY=240 renders the same dp layout with a quarter of the pixels
  [[ -n ${WM_SIZE:-} ]] && adbs shell wm size "$WM_SIZE"
  [[ -n ${WM_DENSITY:-} ]] && adbs shell wm density "$WM_DENSITY"
  return 0
}

logs() { T=120 adbs logcat -d -v time > "$OUT/logcat.txt" 2>/dev/null; }
wait_log() { # pattern [timeout]
  local start=$SECONDS
  until logs; grep -q -- "$1" "$OUT/logcat.txt"; do
    (( SECONDS - start > ${2:-120} )) && return 1
    sleep 10
  done
}
shot() { T=180 adbs exec-out screencap -p > "$OUT/$1.png"; python3 - "$OUT/$1.png" <<'PY'
import struct, sys
b = open(sys.argv[1], 'rb').read(24)
print(*struct.unpack('>II', b[16:24])) if len(b) == 24 else print(0, 0)
PY
}
resumed() { adbs shell dumpsys activity activities 2>/dev/null | grep -E 'ResumedActivity' | grep -q "$PKG"; }
start_app() { T=600 adbs shell am start -W -n "$PKG/.MainActivity" "$@"; }

case "${1:-}" in
  --stop) "$ADB" -s "$SERIAL" emu kill; exit 0 ;;
  --boot) boot; exit $? ;;
esac

APK="${1:-$(ls -t "$ROOT"/release/*.apk 2>/dev/null | head -1)}"
[[ -f $APK ]] || { echo "no APK; run tools/android/build.sh" >&2; exit 2; }
boot || exit 3
echo "APK: $APK"
WV="$(adbs shell dumpsys webviewupdate | grep -m1 'Current WebView package' | tr -d '\r')"; note "$WV"

T=900 adbs uninstall "$PKG" >/dev/null 2>&1
T=900 adbs install "$APK" >/dev/null && ok "install" || { bad "install"; exit 1; }
T=120 adbs logcat -G 8M >/dev/null 2>&1; adbs logcat -c
start_app > "$OUT/am_start.txt" 2>&1
wait_log 'NEON402 *( *[0-9]*): page ready' "$PAGE_TIMEOUT" && ok "page loaded" || bad "page did not finish loading"
sleep "${SETTLE:-30}"
read -r W H < <(shot 01_start)
[[ $W -gt $H && $H -gt 0 ]] && ok "landscape ${W}x${H}" || bad "not landscape (${W}x${H})"
resumed && ok "activity in foreground" || bad "activity not in foreground"

adbs shell input keyevent HOME; sleep 10
start_app >/dev/null 2>&1; sleep 15
resumed && ok "pause/resume: back in foreground" || bad "pause/resume"
read -r W H < <(shot 02_resumed)
[[ $W -gt $H && $H -gt 0 ]] && ok "landscape after resume" || bad "after resume ${W}x${H}"

adbs shell input tap $((W / 2)) $((H / 2)); sleep 15
shot 03_tap >/dev/null
resumed || { adbs shell input keyevent BACK; sleep 8; }   # close a share sheet etc.

adbs shell input keyevent BACK; sleep 12
resumed && ok "1st back handled by the page (app still open)" || note "1st back closed the app"
adbs shell input keyevent BACK; sleep 12
resumed && note "app still open after 2nd back (page handles it)" || ok "back closes the app from the menu"

logs
grep -E 'NEONTEST|NEON402|NEON402Web' "$OUT/logcat.txt" | sed 's/^/      /' | head -60
if grep -q 'NEONTEST READY' "$OUT/logcat.txt"; then   # shell placeholder: check the JS side too
  for p in 'bridge true' 'wasm ok' 'vibrate ok' 'event pause' 'event resume' 'back depth 1' 'back depth 0' 'external blocked\|external 404'; do
    grep -q "NEONTEST.*\($p\)" "$OUT/logcat.txt" && ok "js: $p" || bad "js: $p"
  done
fi
grep -E "FATAL EXCEPTION|ANR in $PKG|renderer gone" "$OUT/logcat.txt" && bad "crash/ANR in logcat" || ok "no crash/ANR"
grep -E 'E/NEON402Web' "$OUT/logcat.txt" | grep -v NEONTEST && note "JavaScript errors above" || ok "no JavaScript errors"

if [[ -n ${DEBUG_APK:-} ]]; then
  T=900 adbs uninstall "$PKG" >/dev/null 2>&1
  T=900 adbs install "$DEBUG_APK" >/dev/null || bad "install debug APK"
  adbs logcat -c
  start_app >/dev/null 2>&1; wait_log 'page ready' "$PAGE_TIMEOUT" || bad "debug: page load"
  adbs logcat -c; start_app --ez crashRenderer true >/dev/null 2>&1
  wait_log 'renderer gone' 180 && wait_log 'page ready .*recovered=1' "$PAGE_TIMEOUT" && ok "renderer crash -> recovered" || bad "renderer recovery"
  sleep 20; shot 04_recovered >/dev/null
  adbs shell am force-stop "$PKG"; start_app --ei minWebView 999 >/dev/null 2>&1; sleep 20
  shot 05_old_webview >/dev/null; note "check $OUT/05_old_webview.png (update message)"
  logs; grep -q 'FATAL EXCEPTION' "$OUT/logcat.txt" && bad "debug: crash in logcat" || ok "debug: no crash"
  T=900 adbs uninstall "$PKG" >/dev/null 2>&1; T=900 adbs install "$APK" >/dev/null
fi

echo "screenshots + logs: $OUT   failures: $FAILS"
exit $(( FAILS > 0 ))
