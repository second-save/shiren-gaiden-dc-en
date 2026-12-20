#!/bin/sh
# Screenshot the running Flycast window to work/fc/shots/NAME.png (640 px wide)
cd "$(dirname "$0")/.."
screencapture -x -o -l$(cat work/fc/win) work/fc/shots/$1.png && sips -Z 640 work/fc/shots/$1.png >/dev/null
