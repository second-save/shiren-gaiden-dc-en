#!/bin/sh
# Hold directions in turn in the running game and shoot after each: tools/walk.sh SHEET DIR:ms ...  (also a, b, kNN)
cd "$(dirname "$0")/.."
PID=$(cat work/fc/pid); S=$1; shift; i=0; names=""
for d in "$@"; do
  osascript -l JavaScript tools/key.js $PID $d w900 >/dev/null
  i=$((i+1)); tools/shot.sh ${S}_$i; names="$names ${S}_$i"
done
work/venv/bin/python tools/grid.py ${S}_all 4 $names
