"""Contact sheet: sheet.py OUT.png IN1.png IN2.png ... (2 columns)"""
import sys
from PIL import Image
ims = [Image.open(p).convert('RGB') for p in sys.argv[2:]]
w, h = ims[0].size
s = Image.new('RGB', (w * 2, h * ((len(ims) + 1) // 2)))
for i, im in enumerate(ims):
    s.paste(im.resize((w, h)), ((i % 2) * w, (i // 2) * h))
s.save(sys.argv[1])
