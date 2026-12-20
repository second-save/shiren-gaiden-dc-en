#!/bin/sh
# Cold boot a disc, load the save of the first dungeon's gate, walk in and fight: tools/fight.sh NAME DISC.gdi STEPS
cd "$(dirname "$0")/.."
tools/loadsave.sh $1_load $2
k() { osascript -l JavaScript tools/key.js $(cat work/fc/pid) "$@" >/dev/null; }
k a w3000 a w15000
k left:300 w500 down:700 w500 right:250 w500 down:1500 w500 right:130 w500 down:1500 w1500          # out of the house
menu() { tools/shot.sh $1_out; work/venv/bin/python -c "
from PIL import Image; import sys
im = Image.open('work/fc/shots/$1_out.png').convert('RGB'); s = im.width / 640
c = [im.getpixel((int(x * s), int(y * s))) for x, y in ((75, 125), (205, 125), (205, 190), (140, 190))]
sys.exit(not all(b > 45 and r < 60 and b > r + 12 for r, g, b in c))"; }       # the Proceed/Stay box is up
i=0; until menu $1; do                                                   # a villager wanders on the way: go around
  i=$((i+1)); [ $i -gt 12 ] && { echo "gate not reached"; exit 1; }
  [ $((i%3)) = 0 ] && k down:150 w300 || k up:150 w300
  k left:1500 w700
done
k a w2500 a w15000; tools/shot.sh $1_in
tools/wander.sh $1 $3
work/venv/bin/python tools/grid.py $1_way 3 $1_load $1_out $1_in
