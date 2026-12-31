#!/usr/bin/env bash
# Creates the upload keystore (outside the repo) and android/keystore.properties. Never overwrites.
# Usage: tools/android/keystore.sh /path/outside/repo/upload.jks
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
JKS="${1:?usage: keystore.sh /path/outside/repo/upload.jks}"
PROPS="$ROOT/android/keystore.properties"
case "$(realpath -m "$JKS")" in "$ROOT"/*) echo "Keystore must live outside the repo." >&2; exit 1;; esac
if [[ -e $JKS || -e $PROPS ]]; then
  echo "Already present: keep using it (app updates need the same key)."; exit 0
fi
umask 077
mkdir -p "$(dirname "$JKS")"
NEON_PW="$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)"
export NEON_PW
keytool -genkeypair -keystore "$JKS" -storetype PKCS12 -alias upload -keyalg RSA -keysize 4096 -validity 10000 \
  -storepass:env NEON_PW -keypass:env NEON_PW -dname "CN=NEON 402, O=maind, C=CH"
printf 'storeFile=%s\nstorePassword=%s\nkeyAlias=upload\nkeyPassword=%s\n' "$(realpath "$JKS")" "$NEON_PW" "$NEON_PW" > "$PROPS"
echo "Created $JKS and $PROPS. Back both up somewhere safe."
