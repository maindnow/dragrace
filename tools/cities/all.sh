#!/bin/sh
# builds, checks and previews: ./all.sh [city ...]
cd "$(dirname "$0")"; C=${*:-zurich geneva basel bern lausanne}
for n in $C; do python3 build.py $n 2>&1 | grep -v prune; python3 ../terrain/build.py $n; done; node validate.mjs $C
for n in $C; do python3 preview.py $n 2>&1 | grep "[0-9]s$\|Error\|line"; done
