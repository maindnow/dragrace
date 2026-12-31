#!/usr/bin/env bash
# Rebuild public/assets/env (except cities/). Needs: python3 with bpy, numpy, pillow; node + npm; DejaVu fonts.
set -euo pipefail
cd "$(dirname "$0")"
export NEON_ENV_CACHE="${NEON_ENV_CACHE:-/tmp/neon402-env-cache}" PYTHONDONTWRITEBYTECODE=1
export NEON_NODE="${NEON_NODE:-$NEON_ENV_CACHE/node/node_modules}"
if [ ! -d "$NEON_NODE/@gltf-transform/core" ]; then
  npm i --silent --prefix "$(dirname "$NEON_NODE")" @gltf-transform/cli wawoff2 \
    @fontsource/{monoton,tilt-neon,audiowide,bungee,yellowtail,russo-one}
fi
python3 hdri_textures.py
python3 fx.py
python3 signs_windows.py
python3 fetch_models.py
python3 props.py
python3 own_props.py
python3 manifest.py
python3 contact_sheet.py "$NEON_ENV_CACHE/contact_sheet.png"
# last: cleaned masters, then GPU compression (Blender in contact_sheet.py cannot read KTX2)
python3 pbr.py
./compress.sh
python3 audit.py "$NEON_ENV_CACHE/audit" --src "$NEON_ENV_CACHE/masters" $(python3 -c 'from hdri_textures import TEXTURES; print(*TEXTURES)')
