#!/bin/sh
# Record the running Flycast window's picture (not the title bar) from the screen: tools/rec.sh OUT.mp4
# Stop with: kill -INT $(cat work/fc/recpid).  The window must stay uncovered; check the result before using it.
# shortcut: assumes the window is on the main 2x display ("Capture screen 0"); pass another name as $2.
cd "$(dirname "$0")/.."
B=$(osascript -l JavaScript -e 'ObjC.import("CoreGraphics"); var b=ObjC.deepUnwrap(ObjC.castRefToObject($.CGWindowListCopyWindowInfo(0,0))).filter(w=>w.kCGWindowNumber=='$(cat work/fc/win)')[0].kCGWindowBounds; [b.Width*2, (b.Height-28)*2, b.X*2, (b.Y+28)*2].join(":")')
nohup ffmpeg -y -loglevel error -f avfoundation -capture_cursor 0 -framerate 30 -i "${2:-Capture screen 0}" \
  -vf "crop=$B" -r 30 -c:v libx264 -preset veryfast -crf 14 -pix_fmt yuv420p "$1" > work/fc/rec.log 2>&1 &
echo $! > work/fc/recpid
