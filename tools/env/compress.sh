#!/usr/bin/env bash
# Texture compression to KTX2; safe to repeat after any asset build (converts only what is still webp/png).
#   tools/env/compress.sh            everything: sets (from pbr.py masters, if present), images, GLBs
#   tools/env/compress.sh glb [file.glb ...]   |   sets [key ...]   |   images
# Needs python3 with numpy + pillow. KTX-Software 4.4.2 (Apache 2.0) is fetched once into the cache.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export NEON_ENV_CACHE="${NEON_ENV_CACHE:-/tmp/neon402-env-cache}" PYTHONDONTWRITEBYTECODE=1
if [ -z "${KTX:-}" ]; then
  d="$NEON_ENV_CACHE/ktx"
  if [ ! -x "$d/bin/ktx" ]; then
    mkdir -p "$d"
    curl -fsSL https://github.com/KhronosGroup/KTX-Software/releases/download/v4.4.2/KTX-Software-4.4.2-Linux-x86_64.tar.bz2 | tar xj -C "$d" --strip-components=1
  fi
  export KTX="$d/bin/ktx" LD_LIBRARY_PATH="$d/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
exec python3 "$here/compress.py" "$@"
