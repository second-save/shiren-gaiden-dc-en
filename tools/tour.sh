#!/bin/sh
# Cold boot, new game, prologue, first schoolhouse line: tools/tour.sh NAME -> work/fc/shots/NAME.png
cd "$(dirname "$0")/.."
tools/boot.sh ${1}_menu a w3000 down w300 down w300 down w300 down w300 a w2500 up w500 a w14000 >/dev/null
PID=$(cat work/fc/pid)
osascript -l JavaScript tools/key.js $PID w87000 >/dev/null
tools/shot.sh ${1}_a
for i in 1 2 3 4 5 6; do osascript -l JavaScript tools/key.js $PID a w2500 a w2500 a w2500 a w2500 >/dev/null; done
tools/shot.sh $1
