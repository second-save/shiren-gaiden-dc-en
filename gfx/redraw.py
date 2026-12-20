"""Draw the English text textures into gfx/png/<texture name>.png (run with work/venv python).
Line positions copy the Japanese originals so the engine's quads still frame them."""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SUP = '/System/Library/Fonts/Supplemental/'
SERIF = SUP + 'Georgia.ttf'
SERIF_I = SUP + 'Georgia Italic.ttf'
TELOP = SUP + 'Trebuchet MS.ttf'
ROUND = SUP + 'Arial Rounded Bold.ttf'


def font(path, size):
    return ImageFont.truetype(path, size)


def credits(lines):
    """lines: (kind, x, y, text); kind r=role, n=name, c=company note. RGBA 4444-friendly white on clear."""
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for kind, x, y, text in lines:
        f = {'r': font(SERIF_I, 19), 'n': font(SERIF, 26), 'c': font(SERIF_I, 18)}[kind]
        assert x + d.textlength(text, font=f) <= 500, text
        d.text((x, y), text, font=f, fill=(255, 255, 255, 255), anchor='lt')
    return im


def telop(paras):
    """paras: (y_top, [lines]) centred; grey-ramp image whose values become palette indices 0..15."""
    im = Image.new('L', (512, 512), 0)
    f = font(TELOP, 21)
    for y, lines in paras:
        for k, text in enumerate(lines):
            # soft dark outline like the original glyphs: outline index ~5, fill 15
            layer = Image.new('L', (512, 512), 0)
            ImageDraw.Draw(layer).text((256, y + k * 30), text, font=f, fill=255, anchor='mt', stroke_width=2, stroke_fill=255)
            edge = layer.point(lambda v: 85 if v > 60 else 0)
            im = Image.composite(edge, im, layer.point(lambda v: 255 if v > 60 else 0))
            ImageDraw.Draw(im).text((256, y + k * 30), text, font=f, fill=255, anchor='mt')
            assert ImageDraw.Draw(im).textlength(text, font=f) <= 500, text
    return im


PAL = {}     # texture -> (outline index, fill index) of the Japanese lettering, filled by rows()


def rows(name, paras):
    """One English line per Japanese line: each takes the 32-pixel row of the line it replaces, so it is shown
    whenever the game shows that row. Returns telop() input with one line per entry."""
    sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
    import arc, tex
    import numpy as np
    src = os.path.join(HERE, '..', 'work', 'jp')
    exe = open(os.path.join(src, '1NOSDC.BIN'), 'rb').read()
    ida = open(os.path.join(src, 'DATAIDA.BIN'), 'rb')
    for i, t, off, sz in arc.entries(exe):
        if arc.fname(t) != 'DATAIDA.BIN':
            continue
        ida.seek(off); blob = ida.read(sz)
        for o, fmt, typ, w, h, n, size in arc.textures(blob):
            if n == name:
                jp = np.asarray(tex.decode(blob[o:o + size]).convert('L')) // 17
                top = [int(v) for v in np.argsort(np.bincount(jp.ravel(), minlength=16)[1:])[::-1][:2] + 1]
                PAL[name] = (min(top), max(top))         # the two commonest indices: outline (low) and fill (high)
                ink = jp.max(1) > 3
                used = sorted({y // 32 for y in range(len(ink)) if ink[y]})
                groups = [[used[0]]]
                for r in used[1:]:
                    groups.append([r]) if r != groups[-1][-1] + 1 else groups[-1].append(r)
                assert len(groups) == len(paras), (name, groups)
                out = []
                for g, (y, lines) in zip(groups, paras):
                    assert len(lines) <= len(g), (name, lines[0])
                    out += [(g[k] * 32 + 4, [ln]) for k, ln in enumerate(lines)]
                return out
    raise KeyError(name)


C = '(Chunsoft)'
ED = {
 1: [('r', 60, 65, 'General Supervisor'), ('n', 72, 108, 'Koichi Nakamura'), ('c', 130, 146, C),
     ('r', 60, 225, 'Supervisors'), ('n', 72, 268, 'Seiichiro Nagahata'), ('c', 130, 306, C),
     ('n', 72, 348, 'Shin-ichiro Tomie'), ('c', 130, 386, C)],
 2: [('r', 60, 50, 'Music'), ('n', 72, 92, 'Koichi Sugiyama'), ('n', 72, 138, 'Hayato Matsuo'),
     ('r', 60, 245, 'Game Balance'), ('n', 72, 288, 'Daisuke Iizuka'), ('c', 130, 324, C),
     ('n', 72, 370, 'Jiro Ishii'), ('c', 130, 404, C)],
 3: [('n', 60, 118, 'Kaoru Hasegawa'), ('c', 115, 158, C),
     ('r', 60, 340, 'Character Design'), ('n', 72, 385, 'Nao Ikeda'), ('c', 130, 420, C)],
 4: [('r', 46, 85, 'Character Design'), ('n', 60, 130, 'Shinichi Shibasaki'),
     ('r', 62, 340, 'Development Director'), ('n', 75, 388, 'Naoyuki Ukeda')],
 5: [('r', 46, 78, 'Planning'), ('n', 58, 122, 'Moritaka Mizutani'),
     ('r', 60, 335, 'Planning / Scenario'), ('n', 75, 380, 'Hiroaki Saito')],
 6: [('r', 60, 48, 'Main Programmer'), ('n', 72, 92, 'Akihiro Suzuki'), ('r', 60, 163, 'Programmers')] +
    [('n', 72, 206 + 39 * k, n) for k, n in enumerate(['Masataka Iida', 'Tsuyoshi Kaneko', 'Shinya Sato',
                                                       'Tomoyuki Nasu', 'Tomoki Masuda', 'Daimo Matsuzawa'])],
 7: [('r', 60, 58, 'Art Director'), ('n', 72, 98, 'Yoshimasa Ikeda'), ('r', 60, 160, 'Art'),
     ('n', 72, 198, 'Toshimi Aoyagi'), ('c', 118, 230, C), ('n', 72, 262, 'Mitsuhiko Ofuji'), ('c', 118, 294, C),
     ('n', 72, 326, 'Megumi Muranaka'), ('c', 118, 358, C), ('n', 72, 390, 'Atsushi Sugiyama'), ('c', 118, 422, C)],
 8: [('r', 62, 62, 'Art')] +
    [('n', 72, 104 + 38 * k, n) for k, n in enumerate(['Satoshi Ishiguro', 'Toyoki Itoi', 'Erika Kame', 'Toru Sato',
        'Keiji Takahashi', 'Kaori Nishioka', 'Koji Harada', 'Koichi Tanihata', 'Shigeki Watanabe'])],
 9: [('r', 60, 52, 'Visual Technology'), ('n', 72, 92, 'N. Kashaguma'), ('r', 60, 165, 'Sound'),
     ('n', 72, 202, 'Chiyoko Mitsumata'), ('c', 130, 238, C), ('r', 60, 282, 'Sound Effects'),
     ('n', 72, 316, 'Akiko Ishibashi'), ('n', 72, 356, 'Takao Nakajima'), ('n', 72, 396, 'Tomoko Morita')],
 10: [('r', 58, 58, 'Movie Production'), ('n', 72, 104, 'Sakai Graphics Ltd.'), ('n', 72, 178, 'Noboru Shirahase')] +
     [('n', 72, 228 + 39 * k, n) for k, n in enumerate(['Ryuji Shimatani', 'Kokichi Yamamoto', 'Yusuke Yamazaki',
                                                        'Tetsuo Nishikawa', 'Masayuki Kato'])],
 11: [('r', 60, 85, 'Bug Check')] +
     [('n', 72, 128 + 40 * k, n) for k, n in enumerate(['Akira Nishikawa', 'Hiroyuki Miyano', 'Kenji Takano',
                                                        'Genichiro Mizutani', 'Nao Murayama'])] +
     [('n', 72, 344, 'Natsuko Takagi'), ('c', 130, 380, C)],
 12: [('r', 62, 75, 'Promotion'), ('n', 78, 120, 'Yasunobu Masahiro'), ('n', 78, 160, 'Hiroshi Kawagishi'),
      ('n', 78, 200, 'Ikuo Ishizaka'), ('r', 60, 280, 'Package / Manual Production'),
      ('n', 72, 324, 'Yoshihiro Sakuta'), ('n', 72, 364, 'Toshiki Yamaguchi'), ('n', 72, 404, 'Yu Kobayashi')],
 13: [('r', 46, 78, 'Product Management'), ('n', 60, 120, 'Naoki Aoki'),
      ('r', 60, 335, 'Publicity / PR'), ('n', 72, 380, 'Asami Seino')],
 14: [('n', 60, 120, 'Takako Takusagawa'), ('r', 60, 335, 'Product Management'), ('n', 75, 380, 'Kenta Ueno')],
 15: [('r', 60, 148, 'Special Thanks')] +
     [('n', 72, 194 + 40 * k, n) for k, n in enumerate(['Takehiro Uematsu', 'Yasuya Takemura', 'Yuki Tamura',
                                                        'Makoto Takada', 'Yukinori Gotani'])],
 16: [('r', 60, 200, 'Production Coordinator'), ('n', 75, 244, 'Shinya Yamada'), ('c', 130, 280, C)],
}
OP = {   # paragraph top is recomputed from the Japanese texture (see rows()); the first number is only a fallback
 'OPfont_01': [(4, ['The land of Tenrin.']),
               (68, ['Here the Tenrin Mountains form a vast ring,', 'and within that ring lies the Tenrin Forest.']),
               (164, ['It is a land wrapped in deep wilderness.', 'For the past half month, though,',
                      'one trouble has weighed on this land.'])],
 'OPfont_03': [(4, ['Deep in the forest stands a fortress,', 'home to a band of ninja called the Kouga.']),
               (100, ['Of all things, they have begun to attack', 'nearby villagers and travelers,',
                      'robbing them of their goods,', 'in one incident after another.',
                      'Yet the Kouga had always made', 'their living by slaying monsters,',
                      'and were known as keepers of the peace.', 'What could have changed them?', 'And yet,',
                      'no one with the means to answer that']),
               (452, ['was to be found in this land,', 'not a single soul, for now...'])],
 'OPfont_07': [(4, ['At the foot of the Tenrin Mountains', 'lies Izayoi Village.']),
               (100, ['It is a peaceful place,', 'blessed with rich farmland.', 'And Koppa, the talking weasel',
                      'who has roamed many a land,', 'was now staying in this village.']),
               (292, ['It was a day in early summer,', 'when grass and trees smell strongest.'])],
 'OPfont_10': [(8, ['In this world there are gods,', 'beloved by people far and wide,', "known as Reeva's Eight Beast Gods."]),
               (130, ['Their chief is Reeva, god of fate.', 'Kron, god of travel      Doras, god of magic',
                      'Bufu, god of food      Sakai, god of trade', 'Murado, god of homes      Gitau, god of thieves',
                      'Kaka Roo, god of traps']),
               (322, ['These are the eight gods.'])],
 'OPfont_12': [(8, ['The land of Sairai.', 'It is home to the renowned', '"Reeva Festival."']),
               (130, ["Drawing on the Eight Beast Gods' power,", 'it drives the miasma from the land',
                      'and calls in good fortune:', 'a grand celebration held once a year.']),
               (290, ['For wanderers above all, who live', 'by their luck, seeing this festival',
                      'mattered more than anything.'])],
 'OPfont_15': [(14, ['Now, in this land,', 'under the priestess Koyori,', 'who presides over the festival,']),
               (140, ['preparations for the Reeva Festival', 'were moving steadily along...',
                      'or so they should have been.'])],
}

if __name__ == '__main__':
    out = os.path.join(HERE, 'png')
    for k, lines in ED.items():
        credits(lines).save(os.path.join(out, 'EDkg_font_%02d.png' % k))
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((95, 138), 'The End', font=font(ROUND, 32), fill=(255, 255, 255, 255), anchor='lt')
    im.save(os.path.join(out, 'EDkg_font_17.png'))
    for name, paras in OP.items():
        im = telop(rows(name, paras))
        lo, hi = PAL[name]                               # telop() draws outline 85 / fill 255: move them onto this card's palette
        im.point(lambda v: 0 if v < 40 else lo * 17 if v < 110 else (hi - 2) * 17 if v < 170 else hi * 17).save(
            os.path.join(out, name + '.png'))
    print('drawn', len(ED) + 1 + len(OP))
