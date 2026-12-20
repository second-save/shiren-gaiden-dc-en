"""In-place string patches in 1NOSDC.BIN (called by build.py). Each new string must fit the old slot."""
VMU = [   # save-file descriptions shown by the console's memory card manager (0x30-byte slots)
    (0x107758, '女剣士アスカ見参\u3000風来人番付', 'Asuka Kenzan: Wanderer Ranks'),
    (0x107788, '女剣士アスカ見参\u3000地形データ', 'Asuka Kenzan: Terrain Data'),
    (0x1077b8, '女剣士アスカ見参\u3000風来日記', 'Asuka Kenzan: Travel Diary'),
]

FW = str.maketrans({chr(c): chr(c + 0xfee0) for c in range(0x21, 0x7f)} | {' ': '\u3000'})
NAME_PAGES = [   # name entry: the hiragana and katakana pages become letters and digits (rows of 10 full-width cells)
    (0x108368, 'あいうえおはひふへほ', ['ABCDEFGHIJ', 'KLMNOPQRST', 'UVWXYZ+-!?', 'abcdefghij', 'klmnopqrst', 'uvwxyz    ']),
    (0x1083f8, 'アイウエオハヒフヘホ', ['0123456789', '+-!?      ', ' ' * 10, ' ' * 10, ' ' * 10, ' ' * 10]),
]


BASE, BLOCK = 0x8c010000, (0x109678, 0x10a348)   # names of unidentified items, each reached through one u32 pointer
FIXED = [   # (offset, Japanese, English): strings that stay in their own slot
    (0x107370, 'アスカ', 'Asuka'), (0x107378, 'Ａボタン', 'A Button'), (0x107384, 'Ｂボタン', 'B Button'),
    (0x107390, 'Ｘボタン', 'X Button'), (0x10739c, 'Ｙボタン', 'Y Button'), (0x1073a8, 'Ｌトリガー', 'L Trigger'),
    (0x1073b4, 'Ｒトリガー', 'R Trigger'),
]


def names(exe):
    """Rewrite the unidentified-item name block with text/exe.json and repoint its pointers."""
    import json, os, struct
    tr = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'text', 'exe.json')))
    lo, hi = BLOCK
    strs, o = [], lo
    while o < hi:
        e = exe.index(b'\0', o)
        if e > o:
            strs.append((o, bytes(exe[o:e])))
        o = e + 1
        while exe[o] == 0 and o < hi:
            o += 1
    ptrs = {}
    for i in range(0, len(exe) - 3, 4):
        v = struct.unpack_from('<I', exe, i)[0] - BASE
        if lo <= v < hi:
            ptrs.setdefault(v, []).append(i)
    assert all(len(ptrs.get(o, ())) == 1 for o, _ in strs), 'every string needs exactly one pointer'
    out = bytearray()
    for o, raw in strs:
        jp = raw.decode('cp932')
        new = tr[jp].encode('ascii') if jp in tr else raw
        struct.pack_into('<I', exe, ptrs[o][0], BASE + lo + len(out))
        out += new + b'\0'
    assert len(out) <= hi - lo, 'name block: %d bytes for %d' % (len(out), hi - lo)
    exe[lo:hi] = out.ljust(hi - lo, b'\0')


def apply(exe):
    exe = bytearray(exe)
    names(exe)
    import os
    # the text-spacing setter takes (left, right, top, bottom) glyph padding; the game calls it with (1, 1, 3, 3).
    # (0, -2) gives a 14.3 px pitch = 38 columns; a negative left pad pushes a window's first glyph out of its clip.
    # 0x42de6 is the cutscene dialogue box; 0x43fbc is field dialogue and every menu and status window, which draw
    # smaller (pitch 12 + padding), so gfx/font.py keeps the glyphs narrow enough for a 10 px pitch there.
    gap = int(os.environ.get('GAP', '-2')) & 0xff
    for off in (0x42de6, 0x43fbc):
        assert exe[off:off + 2] == b'\x01\xe5' and exe[off + 6:off + 8] == b'\x53\x64', hex(off)
        exe[off] = gap                       # mov #gap,r5
        exe[off + 6:off + 8] = b'\x00\xe4'    # delay slot: mov r5,r4 -> mov #0,r4
    for off, old, new in FIXED:
        o = old.encode('cp932')
        assert exe[off:off + len(o)] == o and len(new) <= len(o), hex(off)
        exe[off:off + len(o)] = new.encode('ascii').ljust(len(o), b'\0')
    for off, first, rows in NAME_PAGES:
        assert exe[off:off + 20] == first.encode('cp932'), hex(off)
        for k, row in enumerate(rows):
            n = row.translate(FW).encode('cp932')
            assert len(n) == 20 and exe[off + k * 0x18 + 20] == 0
            exe[off + k * 0x18:off + k * 0x18 + 20] = n
    for off, old, new in VMU:
        o, n = old.encode('cp932'), new.encode('ascii')
        assert exe[off:off + len(o)] == o, hex(off)
        assert len(n) <= len(o)                       # never longer than the string the game already stores
        exe[off:off + len(o)] = n.ljust(len(o), b' ')
    return bytes(exe)
