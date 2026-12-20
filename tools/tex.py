"""Texture codec for arc.py records (run with work/venv python: needs numpy + Pillow).
  tex.py sheet ARCHIVE_TYPE FIRST_ID LAST_ID OUT.png   contact sheet of every texture in those entries
decode(blob_record) -> PIL image ; encode(img, fmt, typ) -> pixel bytes
"""
import os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import arc


def twiddle_map(w, h):
    """index[y, x] -> position in twiddled stream (square or 2:1 rectangles)."""
    def part(v):
        v = np.asarray(v, dtype=np.uint32)
        r = np.zeros_like(v)
        for b in range(10):
            r |= ((v >> b) & 1) << (2 * b)
        return r
    m = min(w, h)
    ys, xs = np.mgrid[0:h, 0:w]
    base = part(ys % m) | (part(xs % m) << 1)
    return (base + ((xs // m) + (ys // m)) * m * m).astype(np.int64)


def to_rgba(px, fmt):
    px = px.astype(np.uint32)
    if fmt == 0:
        a = (px >> 15) * 255; r = (px >> 10 & 31) * 255 // 31; g = (px >> 5 & 31) * 255 // 31; b = (px & 31) * 255 // 31
    elif fmt == 1:
        a = np.full(px.shape, 255); r = (px >> 11) * 255 // 31; g = (px >> 5 & 63) * 255 // 63; b = (px & 31) * 255 // 31
    else:
        a = (px >> 12) * 17; r = (px >> 8 & 15) * 17; g = (px >> 4 & 15) * 17; b = (px & 15) * 17
    return np.stack([r, g, b, a], -1).astype(np.uint8)


def decode(rec):
    nxt, fmt, typ, w, h = struct.unpack_from('<IBB2xHH', rec, 0)
    data = rec[0x20:]
    if typ in (5, 6):      # 4bpp palette indices, twiddled; shown as grey
        idx = np.frombuffer(data[:w * h // 2], np.uint8)
        nib = np.stack([idx & 15, idx >> 4], -1).reshape(-1)
        return Image.fromarray((nib[twiddle_map(w, h)] * 17).astype(np.uint8), 'L')
    if typ in (7, 8):      # 8bpp palette
        idx = np.frombuffer(data[:w * h], np.uint8)
        return Image.fromarray(idx[twiddle_map(w, h)], 'L')
    px = np.frombuffer(data[:w * h * 2], '<u2')
    if len(px) < w * h:
        return Image.new('L', (w, h), 128)
    px = px[twiddle_map(w, h)] if typ in (1, 2, 13) else px.reshape(h, w)
    return Image.fromarray(to_rgba(px, fmt), 'RGBA')


def encode(img, fmt, typ):
    w, h = img.size
    if typ in (5, 6):
        nib = (np.asarray(img.convert('L'), np.uint16) + 8) // 17
        flat = np.zeros(w * h, np.uint8); flat[twiddle_map(w, h).reshape(-1)] = nib.reshape(-1)
        return (flat[0::2] | flat[1::2] << 4).astype(np.uint8).tobytes()
    if typ in (7, 8):      # 8bpp palette indices straight from an 'L' image
        flat = np.zeros(w * h, np.uint8); flat[twiddle_map(w, h).reshape(-1)] = np.asarray(img.convert('L')).reshape(-1)
        return flat.tobytes()
    a = np.asarray(img.convert('RGBA'), np.uint32)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    if fmt == 0:
        px = (al >> 7) << 15 | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3
    elif fmt == 1:
        px = (r >> 3) << 11 | (g >> 2) << 5 | b >> 3
    else:
        px = ((al + 8) // 17) << 12 | ((r + 8) // 17) << 8 | ((g + 8) // 17) << 4 | (b + 8) // 17
    if typ in (1, 2, 13):
        flat = np.zeros(w * h, np.uint32); flat[twiddle_map(w, h).reshape(-1)] = px.reshape(-1); px = flat
    return px.astype('<u2').tobytes()


def load_entries(t, first, last):
    src = os.path.join(arc.ROOT, 'work', 'jp')
    exe = open(os.path.join(src, '1NOSDC.BIN'), 'rb').read()
    f = open(os.path.join(src, arc.fname(t)), 'rb')
    for i, tt, off, sz in arc.entries(exe):
        if tt == t and first <= i <= last:
            f.seek(off); yield i, off, f.read(sz)


if __name__ == '__main__':
    t, first, last, out = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    ims = []
    for i, off, blob in load_entries(t, first, last):
        for o, fmt, typ, w, h, name, size in arc.textures(blob):
            im = decode(blob[o:o + size]).convert('RGBA')
            bg = Image.new('RGBA', im.size, (60, 60, 90, 255)); bg.alpha_composite(im)
            ims.append(bg.convert('RGB').resize((256, 256)))
    cols = 5
    sheet = Image.new('RGB', (cols * 256, ((len(ims) + cols - 1) // cols) * 256))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * 256, (k // cols) * 256))
    sheet.save(out); print(len(ims), 'textures')
