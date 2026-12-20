#!/bin/sh
# Random walk and attack in the running dungeon until the console resets: tools/wander.sh NAME STEPS
# Keeps the shots of the last 12 steps in work/fc/shots/NAME_all.png. Prints the step and the reset count.
cd "$(dirname "$0")/.."
PID=$(cat work/fc/pid); n=0; base=$(grep -c SYS_MISC work/fc/log.txt); shots=""
while [ $n -lt $2 ]; do
  d=$(jot -r 1 1 4); d=$(echo up down left right | cut -d' ' -f$d)
  osascript -l JavaScript tools/key.js $PID $d:$(jot -r 1 300 1500) w200 a w500 a w400 >/dev/null
  n=$((n+1)); tools/shot.sh $1_$((n%12)); shots="$shots $1_$((n%12))"
  kill -0 $PID 2>/dev/null || { echo emulator gone; break; }
  [ $(grep -c SYS_MISC work/fc/log.txt) -gt $base ] && { echo RESET; break; }
done
work/venv/bin/python tools/grid.py $1_all 4 $(echo $shots | tr ' ' '\n' | tail -12)
echo "steps $n, resets $(($(grep -c SYS_MISC work/fc/log.txt) - base))"
