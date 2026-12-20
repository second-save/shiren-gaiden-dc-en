#!/bin/sh
# Start Flycast on a disc, isolated from the user's own config/saves (HOME -> empty work/fc/home), muted.
# usage: tools/fc.sh DISC.gdi   -> prints PID; window id in work/fc/win.  Then:
#   osascript -l JavaScript tools/key.js PID start w500 a ...    and    tools/shot.sh NAME
cd "$(dirname "$0")/.."
mkdir -p work/fc/home work/fc/shots
HOME=$PWD/work/fc/home /Applications/Flycast.app/Contents/MacOS/Flycast -config config:aica.Volume=0 -config audio:backend=null "$1" > work/fc/log.txt 2>&1 &
echo $! > work/fc/pid
sleep 4
osascript -l JavaScript tools/winid.js $(cat work/fc/pid) > work/fc/win
cat work/fc/pid
