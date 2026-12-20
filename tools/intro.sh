#!/bin/sh
# Cold boot, new game, then N batches of five A presses through the opening scenes: tools/intro.sh N [REC.mp4]
cd "$(dirname "$0")/.."
tools/boot.sh intro0 >/dev/null
[ -n "$2" ] && tools/rec.sh "$2"
PID=$(cat work/fc/pid)
k() { osascript -l JavaScript tools/key.js $PID "$@" >/dev/null; }
k a w3000 down w300 down w300 down w300 down w300 a w2500 up w500 a w14000 w87000
n=0
while [ $n -lt $1 ]; do k a w1900 a w1900 a w1900 a w1900 a w1900; n=$((n+1)); [ $((n%8)) -eq 0 ] && tools/shot.sh intro$n; done
tools/shot.sh intro_end
echo resets $(grep -c SYS_MISC work/fc/log.txt)
