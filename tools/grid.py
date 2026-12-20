"""Contact sheet of Flycast shots: tools/grid.py OUT COLS NAME...  (names in work/fc/shots, without .png)"""
import sys
from PIL import Image
out, cols, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open('work/fc/shots/%s.png' % n).resize((640, 506)) for n in names]
s = Image.new('RGB', (640 * cols, 506 * -(-len(ims) // cols)))
for k, i in enumerate(ims):
    s.paste(i, ((k % cols) * 640, (k // cols) * 506))
s.save('work/fc/shots/%s.png' % out)
