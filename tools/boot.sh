#!/bin/sh
# Cold-boot build/disc.gdi (or $DISC) to the title, press START, and save a shot: tools/boot.sh NAME [extra keys...]
cd "$(dirname "$0")/.."
rm -rf work/fc/home/Library
tools/fc.sh ${DISC:-build/disc.gdi} >/dev/null
PID=$(cat work/fc/pid)
mkdir -p "work/fc/home/Library/Application Support/Flycast/data"   # without it the VMU cannot be written and the game resets later; made after launch, Flycast fails to start if it exists before
sleep 12; osascript -l JavaScript tools/key.js $PID start w6000 start w3000 a w2500 a w2500 a w2500 >/dev/null
sleep 22; osascript -l JavaScript tools/key.js $PID start w5000 >/dev/null
N=$1; shift
[ $# -gt 0 ] && osascript -l JavaScript tools/key.js $PID "$@" >/dev/null
tools/shot.sh $N
grep -c "SYS_MISC" work/fc/log.txt
