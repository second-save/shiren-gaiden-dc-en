"""DATA*.BIN archives: index lives in 1NOSDC.BIN (0x108c x (u32 offset, u24 size | archive<<24)).
Texture record: u32 next (0 = last, else offset of next record from this one), u8 pixfmt (0=1555 1=565 2=4444),
u8 imgtype (PVR: 1 twiddled square, 3 VQ, 5/7 pal, 9 rect, 0xd twiddled rect), u16 w, u16 h at +8, name at +0x10, data at +0x20.
  arc.py names            list every texture name per archive entry
"""
import os, struct, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NAMES = 'SZU BG NAS IDA DAI MAS KAN SCR OBJ RND FIX.MAP TEST.MAP SHF.MAP SND APP'.split()
INDEX, COUNT = 0x8c16f548 - 0x8c010000, 0x108c


def fname(t):
    n = NAMES[t]
    return 'TEST.MAP' if n == 'TEST.MAP' else 'DATA' + n + ('' if '.' in n else '.BIN')


def entries(exe):
    for i in range(COUNT):
        off, sz = struct.unpack_from('<II', exe, INDEX + i * 8)
        if off != 0xffffffff:
            yield i, sz >> 24, off, sz & 0xffffff


def textures(blob):
    """Yield (offset, fmt, typ, w, h, name, size) for a chain of texture records."""
    o = 0
    while o + 0x20 <= len(blob):
        nxt, fmt, typ, w, h = struct.unpack_from('<IBB2xHH', blob, o)
        name = blob[o + 0x10:o + 0x20].split(b'\0')[0]
        if not (fmt <= 6 and 0 < w <= 1024 and 0 < h <= 1024 and name and all(32 <= c < 127 for c in name)):
            return
        yield o, fmt, typ, w, h, name.decode(), (nxt or len(blob) - o)
        if nxt == 0:
            return
        o += nxt


if __name__ == '__main__':
    src = os.path.join(ROOT, 'work', 'jp')
    exe = open(os.path.join(src, '1NOSDC.BIN'), 'rb').read()
    fh = {}
    for i, t, off, sz in entries(exe):
        if t in (7, 10, 11, 12, 13):
            continue
        f = fh.setdefault(t, open(os.path.join(src, fname(t)), 'rb'))
        f.seek(off); blob = f.read(sz)
        tx = list(textures(blob))
        print(NAMES[t], i, sz, 'tex', len(tx), ' '.join('%s:%dx%d:%d/%d' % (n, w, h, fm, ty) for o, fm, ty, w, h, n, s in tx[:12]), '...' if len(tx) > 12 else '', '' if tx else blob[:8].hex())
