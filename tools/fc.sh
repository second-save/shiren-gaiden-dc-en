#!/bin/sh
# Start Flycast on a disc, isolated from the user's own config/saves (HOME -> empty work/fc/home), muted.
# usage: tools/fc.sh DISC.gdi   -> prints PID; window id in work/fc/win.  Then:
#   osascript -l JavaScript tools/key.js PID start w500 a ...    and    tools/shot.sh NAME
cd "$(dirname "$0")/.."
rm -rf work/fc/home/Library     # Flycast fails at start ("Verify Failed", black window) when its data folder exists
mkdir -p work/fc/home work/fc/shots
SAVE=$PWD/work/fc/${SAVE:-save}; mkdir -p "$SAVE"     # memory cards and states, kept between runs; STATE=file starts from a state
rm -f "$SAVE"/*.state
[ -n "$STATE" ] && cp "$STATE" "$SAVE/$(basename "$1" .gdi).state"
HOME=$PWD/work/fc/home /Applications/Flycast.app/Contents/MacOS/Flycast -config config:aica.Volume=0 -config audio:backend=null \
  -config "config:Dreamcast.VMUPath=$SAVE" -config "config:Dreamcast.SavestatePath=$SAVE" \
  -config "config:Dreamcast.AutoLoadState=${STATE:+yes}" "$1" > work/fc/log.txt 2>&1 &
echo $! > work/fc/pid
sleep 4
osascript -l JavaScript tools/winid.js $(cat work/fc/pid) > work/fc/win
cat work/fc/pid
