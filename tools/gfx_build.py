"""Graphics overrides.
gfx/disc/<path>      replaces the same path on the disc (same size or smaller)
gfx/png/<texture>.png  is encoded over every archive texture of that name, in place (needs numpy + Pillow)
"""
import os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def apply(g, put_file):
    base = os.path.join(ROOT, 'gfx', 'disc')
    for d, _, fs in os.walk(base):
        for f in fs:
            name = os.path.relpath(os.path.join(d, f), base)
            if name in g.files:
                put_file(g, name, open(os.path.join(d, f), 'rb').read())
    pngs = {f[:-4] for f in os.listdir(os.path.join(ROOT, 'gfx', 'png')) if f.endswith('.png')}
    if not pngs:
        return
    import struct, arc, bgz, tex
    from PIL import Image
    exe, files, done = bytearray(g.read('1NOSDC.BIN')), {}, set()
    for i, t, off, sz in arc.entries(bytes(exe)):
        if t in (7, 10, 11, 12, 13):
            continue
        fn = arc.fname(t)
        if fn not in files:
            files[fn] = [bytearray(g.read(fn)), False]
        buf = files[fn][0]
        packed = fn == 'DATABG.BIN'                 # the only archive whose entries are compressed
        blob = bytearray(bgz.unpack(bytes(buf[off:off + sz])) if packed else buf[off:off + sz])
        hit = False
        for o, fmt, typ, w, h, name, size in arc.textures(bytes(blob)):
            if name in pngs:
                px = tex.encode(Image.open(os.path.join(ROOT, 'gfx', 'png', name + '.png')), fmt, typ)
                assert len(px) == size - 0x20, (name, len(px), size)
                blob[o + 0x20:o + size] = px
                hit = True; done.add(name)
        if not hit:
            continue
        if packed:
            room = (sz + 2047) // 2048 * 2048       # entries start on sector boundaries
            blob = bgz.pack(bytes(blob))
            assert len(blob) <= room, 'DATABG entry %d: %d bytes packed, room for %d' % (i, len(blob), room)
            struct.pack_into('<I', exe, arc.INDEX + i * 8 + 4, t << 24 | len(blob))
        buf[off:off + len(blob)] = blob
        files[fn][1] = True
    assert done == pngs, pngs - done
    put_file(g, '1NOSDC.BIN', bytes(exe))
    for fn, (buf, dirty) in files.items():
        if dirty:
            put_file(g, fn, bytes(buf))
    print('textures replaced', len(done))
