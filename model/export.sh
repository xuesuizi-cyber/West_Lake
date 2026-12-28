#!/bin/bash
set -eu
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p work
if [ $# = 0 ]; then set -- su willow lotus pools leifeng nanping moon snow; fi
printf '%s\n' "$@" | xargs -P 2 -n 1 bash -c '
  echo "Exporting $1"
  "$BLENDER" -b -t 5 --factory-startup "models/$1.blend" --python-exit-code 1 --python model/export.py >"work/$1-export.log" 2>&1 || { tail -22 "work/$1-export.log"; exit 1; }
' _
node model/pack.mjs
python3 art/mobile_mips.py
