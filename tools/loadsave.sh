#!/bin/sh
# Load the save made at the first dungeon's gate on a disc: tools/loadsave.sh NAME DISC.gdi   (NAME.png = the diary list; prints the resets)
cd "$(dirname "$0")/.."
kill -9 $(cat work/fc/pid) 2>/dev/null; sleep 1
mkdir -p work/fc/save; for c in A1 A2; do cp work/fc/states/gate_$c.bin work/fc/save/vmu_save_$c.bin; done
tools/fc.sh $2 >/dev/null; sleep 12
osascript -l JavaScript tools/key.js $(cat work/fc/pid) start w6000 start w3000 a w2500 a w3500 >/dev/null
tools/shot.sh $1; echo "$1 resets $(grep -c SYS_MISC work/fc/log.txt)"
