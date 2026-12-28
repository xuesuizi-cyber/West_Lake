#!/bin/bash
set -eu
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p work models
python3 art/prepare.py
python3 art/evening.py
python3 art/canopy.py
python3 art/textile.py
python3 art/lotus.py
python3 art/lamplight.py
python3 art/panorama.py
if [ $# = 0 ]; then set -- su willow lotus pools leifeng nanping moon snow; fi
printf '%s\n' "$@" | xargs -P 3 -n 1 bash -c '
  echo "Building $1"
  "$BLENDER" -b -t 4 --factory-startup --python-exit-code 1 --python model/build.py -- "$1" >"work/$1.log" 2>&1 || { tail -35 "work/$1.log"; exit 1; }
' _
