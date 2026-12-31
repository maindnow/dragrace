#!/usr/bin/env bash
# vite build -> assets/www -> signed release APK + AAB in release/.
# Env: ANDROID_HOME (default /opt/android-sdk), WEB_DIST=/path/to/dist (skips vite, packs that folder).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export ANDROID_HOME="${ANDROID_HOME:-/opt/android-sdk}"
BT="$ANDROID_HOME/build-tools/37.0.0"
VERSION="$(sed -n 's/.*versionName = "\(.*\)".*/\1/p' "$ROOT/android/app/build.gradle.kts")"
APK="$ROOT/release/neon402-$VERSION.apk"
AAB="$ROOT/release/neon402-$VERSION.aab"

[[ -f $ROOT/android/keystore.properties ]] || { echo "Missing android/keystore.properties: run tools/android/keystore.sh <path.jks>" >&2; exit 1; }

gradle_args=()
if [[ -n ${WEB_DIST:-} ]]; then
  gradle_args+=("-PwebDist=$(realpath "$WEB_DIST")")
else
  (cd "$ROOT" && npm run build)
fi

(cd "$ROOT/android" && ./gradlew --console=plain "${gradle_args[@]}" :app:assembleRelease :app:bundleRelease)

mkdir -p "$ROOT/release"
cp "$ROOT/android/app/build/outputs/apk/release/app-release.apk" "$APK"
cp "$ROOT/android/app/build/outputs/bundle/release/app-release.aab" "$AAB"

echo "── sizes"
ls -l "$APK" "$AAB" | awk '{printf "%.1f MB  %s\n", $5/1e6, $NF}'
echo "── apksigner"
"$BT/apksigner" verify --verbose --print-certs "$APK" | grep -E '^(Verifies|Verified using v[23] |Signer #1 certificate SHA-256)'
jarsigner -verify "$AAB" | grep -q 'jar verified' && echo "AAB: jar verified"
echo "── zipalign (16 KB)"
"$BT/zipalign" -c -P 16 4 "$APK" && echo "aligned"
echo "native libs: $(unzip -Z1 "$APK" | grep -c '\.so$' || true)"
echo "── permissions"
"$BT/aapt2" dump permissions "$APK"
if "$BT/aapt2" dump permissions "$APK" | grep -q 'android\.permission\.INTERNET'; then
  echo "ERROR: network permission present" >&2; exit 1
fi
[[ $(stat -c %s "$APK") -le 120000000 ]] || echo "WARNING: APK exceeds the 120 MB budget"
