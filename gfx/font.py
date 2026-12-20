"""Draw the half-width font textures fontank000/001 (DATAAPP) into gfx/png: our own glyphs, heavier than the
thin original so English reads well. Each texture is 4bpp; a character block of 32 glyphs (8x4 cells of 16x26)
takes two bits of the nibble as a 4-level grey: 000 = 0x21-0x40 (bits 0-1), 0x41-0x60 (bits 2-3); 001 = 0x61-0x7e."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BIG = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 84, index=1)     # Menlo Bold
INK = 12                                     # width of one advance (side bearings included), in texels


def block(first):
    """32 glyphs, each one advance of a monospaced face squeezed to INK texels and centred in its 16-texel cell.
    The pitch is set in tools/patch_exe.py: 14 texels in dialogue boxes, but the small menu windows draw the same
    glyphs at about 0.87 size on a 10-pixel pitch, so the ink must stay under 10 texels or menu letters overlap."""
    adv = int(round(BIG.getlength('M')))
    im = Image.new('L', (128, 128), 0)
    for k in range(32):
        if first + k > 0x7e:
            continue
        cell = Image.new('L', (adv, 104), 0)                     # 4x supersampled, one advance wide
        ImageDraw.Draw(cell).text((adv // 2, 80), chr(first + k), font=BIG, fill=255, anchor='ms')
        im.paste(cell.resize((INK, 26), Image.LANCZOS), ((k % 8) * 16 + (16 - INK) // 2, (k // 8) * 26))
    return (np.asarray(im, np.uint16) * 3 + 127) // 255          # 0..3


def main():
    a = block(0x21) | block(0x41) << 2
    b = block(0x61)
    for name, v in (('fontank000', a), ('fontank001', b)):
        Image.fromarray((v * 17).astype(np.uint8), 'L').save(os.path.join(HERE, 'png', name + '.png'))




def hud():
    """system: the floor-counter kanji becomes 'F'; ForceTitle: the spirit-gauge kanji becomes 'Ki'. Both start from
    the Japanese textures."""
    import sys
    sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
    import arc, tex
    src = os.path.join(HERE, '..', 'work', 'jp')
    exe = open(os.path.join(src, '1NOSDC.BIN'), 'rb').read()
    i, t, off, sz = next(e for e in arc.entries(exe) if e[1] == 0)
    f = open(os.path.join(src, arc.fname(t)), 'rb'); f.seek(off); blob = f.read(sz)
    tx = {n: tex.decode(blob[o:o + s]) for o, fmt, typ, w, h, n, s in arc.textures(blob) if n in ('system', 'ForceTitle')}
    bold = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    s = tx['system']
    s.paste(0, (64, 4, 93, 33))                          # the kanji only: the cursor underline left of it stays
    d = ImageDraw.Draw(s); d.fontmode = '1'              # palette indices: no anti-aliasing (fill 6, outline 1)
    d.text((67, 29), 'F', font=ImageFont.truetype(bold, 27), fill=102, anchor='ls', stroke_width=1, stroke_fill=17)
    s.save(os.path.join(HERE, 'png', 'system.png'))
    a = np.asarray(tx['ForceTitle'].convert('RGBA')).astype(np.int32)
    gold = (a[..., 0] > a[..., 2]) & (a[..., 3] > 0)
    for y in range(a.shape[0]):                          # paint the kanji out with the nearest blue on its row
        blue = np.where(~gold[y] & (a[y, :, 3] > 200))[0]
        for x in np.where(gold[y])[0]:
            if len(blue):
                a[y, x, :3] = a[y, blue[np.abs(blue - x).argmin()], :3]
    im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    ImageDraw.Draw(im).text((32, 33), 'Ki', font=ImageFont.truetype(bold, 26), fill=(255, 204, 51, 255), anchor='mm',
                            stroke_width=2, stroke_fill=(68, 34, 0, 255))
    im.putalpha(tx['ForceTitle'].getchannel('A'))
    im.save(os.path.join(HERE, 'png', 'ForceTitle.png'))


if __name__ == '__main__':
    main(); hud()
