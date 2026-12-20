"""Draw the English DATABG.BIN textures into gfx/png (run with work/venv python, needs work/jp extracted):
title logo and copyright line, boot copyright screen, trial-version end screens, and every map-name card.
Full-screen pictures are 640x480 split into <name>A (512x512: x 0-511) and <name>B (256x256: x 512-639,
rows 0-255 in its left half, rows 256-479 in its right half)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import arc, bgz, tex

SUP = '/System/Library/Fonts/Supplemental/'
ROUND = SUP + 'Arial Rounded Bold.ttf'
SANS = SUP + 'Arial.ttf'
BOLD = SUP + 'Arial Bold.ttf'
BOLD_I = SUP + 'Arial Bold Italic.ttf'
SERIF_BI = SUP + 'Georgia Bold Italic.ttf'
IMPACT = SUP + 'Impact.ttf'

CARDS = '''Izayoi Village|Izayoi Paddies|Kodama Pass|Matagi Village|Tengu's Wind Cave|Yamikumo Mine|Negoro Shrine|Tenrin Forest
Shirakami Swamp|Earth King's Crags|Kouga Village|Ninja Mansion|Jade Cavern|Ogre-Eye Tomb|Flame Dragon's Fang|Yokai Village
Water Dragon's Backbone|Meiouran|South Izayoi Paddies|East Tenrin Forest|Forest God's Underpass|East Shirakami Swamp
Bellows Copper Mine|Hourai Grotto|Mt. Hourai|Meiouran Summit|Kouga Castle|Kouga Castle Keep|Ruined Stone Fort
Ichido Village|Nikotama Village|Sanba Fort|Shimei Beach|Gokoku Valley|Mumyou Village|Shichiten|Yakagura Forest
Gennou Village|Yomiji Road|Relic Chamber|Miyako Old Aqueduct|Matsuri Approach|Fox Lane|Ice Trail|Pier|Himemori Pond
Wind Fields|Unforgotten Graveyard|Nine-Tail Falls|Misogi Stream|Buried Castle|Komainu Forest|Urn Plain
Wind Chime Grove|Tsumabiki Foothills|Kobushi Grotto|Bedrock Cave|Kasumi Hollow|Old King's Tomb|Aokubi Cemetery
Peacock Cavern|Hermit's Bolt-Hole|Fukuju Spring|Little Pass|Mujina Hill|Kagerou Village Ruins|Sumiya Mine
Nameless Ruins|Giant's Heart|Petrified Forest|Musubi Granary|West Abandoned Mine|Ember Moat|Oboro Reservoir
Beast's Lair|Sunken Labyrinth|Osoroshi Abyss|Millennium Ice Wall|Tsukuyomi River|Reeva's Shrine|Kron's Shrine
Kaka Roo's Shrine|Bufu's Shrine|Sakai's Shrine|Gitau's Shrine|Murado's Shrine|Doras's Shrine|Purification Chamber
Shirakami Swamp Shoal|Moss God's Mound|Starbloom Cannon|Starbloom Chamber|White Snake Isle|Mt. Snakehead|Castle Keep
Kouga's Hidden Hole|Reeva's Trial|Kron's Trial|Kaka Roo's Trial|Bufu's Trial|Sakai's Trial|Gitau's Trial
Murado's Trial|Doras's Trial|Road to Rescue'''.replace('\n', '|').split('|')     # MN00..MN99, MN9A..MN9E
assert len(CARDS) == 105, len(CARDS)


def font(path, size):
    return ImageFont.truetype(path, size)


def card(text, left=40, top=22, right=492):
    """White rounded text on black, 512x256; the grey values become palette indices 0..15."""
    im = Image.new('L', (512, 256), 0)
    d = ImageDraw.Draw(im)
    lines = [text]
    if d.textlength(text, font=font(ROUND, 40)) > right - left:       # too long for one line at a readable size
        w = text.split(' ')
        k = min(range(1, len(w)), key=lambda k: abs(len(' '.join(w[:k])) - len(' '.join(w[k:]))))
        lines = [' '.join(w[:k]), ' '.join(w[k:])]
    size = 56
    while max(d.textlength(l, font=font(ROUND, size)) for l in lines) > right - left:
        size -= 1
    for n, l in enumerate(lines):
        d.text((left, top + n * (size + 14)), l, font=font(ROUND, size), fill=255, anchor='lt')
    return im


def split(full, name, a_rest=None):
    """640x480 picture -> the A/B textures (a_rest: original A, kept below row 480)."""
    a = (a_rest or Image.new(full.mode, (512, 512))).copy()
    a.paste(full.crop((0, 0, 512, 480)), (0, 0))
    b = Image.new(full.mode, (256, 256))
    b.paste(full.crop((512, 0, 640, 256)), (0, 0)); b.paste(full.crop((512, 256, 640, 480)), (128, 0))
    return {name + 'A': a, name + 'B': b}


def join(a, b):
    f = Image.new(a.mode, (640, 480))
    f.paste(a.crop((0, 0, 512, 480)), (0, 0)); f.paste(b.crop((0, 0, 128, 256)), (512, 0)); f.paste(b.crop((128, 0, 256, 224)), (512, 256))
    return f


def originals():
    exe = open(os.path.join(HERE, '..', 'work', 'jp', '1NOSDC.BIN'), 'rb').read()
    f = open(os.path.join(HERE, '..', 'work', 'jp', 'DATABG.BIN'), 'rb')
    out = {}
    for i, t, off, sz in arc.entries(exe):
        if arc.fname(t) == 'DATABG.BIN':
            f.seek(off); p = bgz.unpack(f.read(sz))
            for o, fmt, typ, w, h, name, size in arc.textures(p):
                out[name] = (p, o, size)
    return out


def styled(canvas, xy, text, f, fill, edge=(255, 255, 255, 255), stroke=4, shadow=(5, 6), shear=0.0, anchor='ls'):
    """Logo lettering: fill (colour or gradient image) + outline + soft grey drop shadow, optionally slanted."""
    W, H = canvas.size
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).text(xy, text, font=f, fill=255, anchor=anchor)
    out = Image.new('L', (W, H), 0); ImageDraw.Draw(out).text(xy, text, font=f, fill=255, anchor=anchor, stroke_width=stroke, stroke_fill=255)
    if shear:
        m = (1, shear, -shear * xy[1], 0, 1, 0)
        mask = mask.transform((W, H), Image.AFFINE, m, Image.BICUBIC); out = out.transform((W, H), Image.AFFINE, m, Image.BICUBIC)
    if shadow:
        sh = ImageChops.offset(out, *shadow).filter(ImageFilter.GaussianBlur(1.2))
        canvas.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 110)] * 3 + [sh.point(lambda v: v * 170 // 255)]))
    canvas.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), c) for c in edge[:3]] + [out]))
    paint = fill if isinstance(fill, Image.Image) else Image.new('RGBA', (W, H), fill)
    canvas.paste(paint, (0, 0), mask)


def title(orig_full):
    im = Image.new('RGBA', (640, 480), (0, 0, 0, 0))
    for y0, y1 in ((330, 378), (398, 446)):                      # PRESS START BUTTON and the copyright line
        im.paste(orig_full.crop((0, y0, 640, y1)), (0, y0))
    # copyright line: only the two Japanese names go (x 74..392)
    im.paste((0, 0, 0, 0), (74, 398, 393, 446))
    t = 'CHUNSOFT / KOICHI SUGIYAMA'
    f = font(SANS, 24)
    lay = Image.new('RGBA', (int(ImageDraw.Draw(im).textlength(t, font=f)) + 12, 48), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((6, 31), t, font=f, fill=(255, 255, 255, 255), anchor='ls', stroke_width=2, stroke_fill=(70, 70, 70, 200))
    ImageDraw.Draw(lay).text((6, 31), t, font=f, fill=(255, 255, 255, 255), anchor='ls')
    lay = lay.resize((312, 48), Image.LANCZOS)
    im.alpha_composite(lay, (78, 398))
    # logo
    styled(im, (320, 112), 'MYSTERY DUNGEON', font(BOLD, 22), (20, 20, 20, 255), stroke=2, shadow=None, anchor='ms')
    styled(im, (320, 164), 'Shiren the Wanderer Gaiden', font(SERIF_BI, 40), (196, 16, 40, 255), edge=(30, 10, 10), stroke=2, shadow=(3, 4), anchor='ms')
    navy = (44, 40, 130, 255)
    styled(im, (40, 201), 'Swordswoman', font(BOLD_I, 34), navy, stroke=4)
    grad = Image.new('RGBA', (640, 480))
    px = grad.load()
    for x in range(640):                                         # red -> yellow -> red, like the original letters
        k = abs((x - 296) / 150.0); k = min(k, 1.0)
        c = (int(250 - 40 * k), int(225 * (1 - k) ** 1.3 + 20), int(30 * (1 - k) + 25), 255)
        for y in range(190, 320):
            px[x, y] = c
    styled(im, (296, 304), 'ASUKA', font(IMPACT, 104), grad, stroke=7, shadow=(6, 7), shear=0.18, anchor='ms')
    styled(im, (606, 304), 'Arrives!', font(BOLD_I, 38), navy, stroke=4, anchor='rs')
    return im


def boot(orig_full):
    im = orig_full.copy()
    im.paste((0, 0, 0, 255), (100, 180, 540, 228))
    ImageDraw.Draw(im).text((320, 204), '\u00a9 CHUNSOFT / KOICHI SUGIYAMA', font=font(SANS, 25), fill=(255, 255, 255, 255), anchor='mm')
    return im


def trial(orig_full):
    im = orig_full.copy()
    im.paste((0, 0, 0, 255), (120, 75, 560, 270))
    lines = ((98, 'Thank you for playing.'), (140, 'The trial version ends here.'),
             (206, 'The full game is due out in December.'), (249, 'We hope you will enjoy it.'))
    for y, t in lines:
        ImageDraw.Draw(im).text((131, y), t, font=font(SANS, 25), fill=(255, 255, 255, 255), anchor='lm')
    return im


def name_entry_labels():
    """Name-entry labels: two 8bpp strips of 26-pixel rows; a label is a run of pixels that wraps from one row to
    the next (203 = fill, 212 = outline). Each English label is drawn into the run of the label it replaces."""
    exe = open(os.path.join(HERE, '..', 'work', 'jp', '1NOSDC.BIN'), 'rb').read()
    i, t, off, sz = next(e for e in arc.entries(exe) if e[1] == 0)
    f = open(os.path.join(HERE, '..', 'work', 'jp', arc.fname(t)), 'rb'); f.seek(off); blob = f.read(sz)
    tx = {name: tex.decode(blob[o:o + size]) for o, fmt, typ, w, h, name, size in arc.textures(blob) if name.startswith('n_fonticon')}
    fnt = font(ROUND, 19)

    def put(im, segs, text):
        width = sum(x1 - x0 for r, x0, x1 in segs)
        lab = Image.new('L', (400, 26), 0)
        if text:
            d, x = ImageDraw.Draw(lab), 2
            for k, word in enumerate(text.split('\u00b7')):
                if k:
                    d.rectangle((x + 3, 12, x + 5, 14), fill=255); x += 9      # the separator dot
                d.text((x, 20), word, font=fnt, fill=255, anchor='ls'); x += int(d.textlength(word, font=fnt))
            w = x + 2
            lab = lab.crop((0, 0, w, 26))
            if w > width:
                lab = lab.resize((width, 26), Image.LANCZOS)
        fill = lab.point(lambda v: 255 if v > 110 else 0)
        edge = fill.filter(ImageFilter.MaxFilter(3))
        strip = Image.new('L', (width, 26), 0)
        strip.paste(212, (0, 0), edge.crop((0, 0, width, 26))); strip.paste(203, (0, 0), fill.crop((0, 0, width, 26)))
        x = 0
        for r, x0, x1 in segs:
            im.paste(strip.crop((x, 0, x + x1 - x0, 26)), (x0, r * 26)); x += x1 - x0

    a, b = tx['n_fonticon00'], tx['n_fonticon01']
    put(a, [(0, 0, 128), (1, 0, 24)], 'ABC\u00b7123\u00b7All')       # kana / katakana / alphanumeric pages
    put(a, [(1, 31, 78)], 'Kanji')
    put(a, [(1, 118, 128), (2, 0, 77)], 'Fill in')                 # oginau
    put(a, [(3, 10, 78)], 'End')
    put(a, [(3, 78, 124)], 'Del')
    put(b, [(0, 0, 128), (1, 0, 128), (2, 0, 72)], 'L/R Trigger: change page')
    put(b, [(2, 79, 128), (3, 0, 122)], 'L Trigger: fill in')
    put(b, [(3, 122, 128), (4, 0, 128)], '')                       # "R Trigger: voiced mark": no kana pages left
    return {'n_fonticon00': a, 'n_fonticon01': b}


def main():
    o = originals()
    out = {}

    def img(name):
        p, off, size = o[name]
        return tex.decode(p[off:off + size])
    for n, text in enumerate(CARDS):
        code = '%02d' % n if n < 100 else '9' + 'ABCDE'[n - 100]
        c = card(text)
        out['MN' + code + 'A'] = c.crop((0, 0, 256, 256)); out['MN' + code + 'B'] = c.crop((256, 0, 512, 256))
        if n < 18:                                               # the same eighteen names once more, without readings
            c = c.point(lambda v: (v + 42) // 85 * 85)             # 4 grey levels: these slots are smaller, this packs tighter
            out['mapname%02dA' % n] = c.crop((0, 0, 256, 256)); out['mapname%02dB' % n] = c.crop((256, 0, 512, 256))
    out.update(split(title(join(img('logoonlyA'), img('logoonlyB'))), 'logoonly'))
    out.update(split(boot(join(img('chunsoftA'), img('chunsoftB'))), 'chunsoft', img('chunsoftA')))
    out.update(split(trial(join(img('demo01A'), img('demo01B'))), 'demo01', img('demo01A')))
    d3 = img('demo03'); ink = [p for p in d3.get_flattened_data() if p[3] == 255]
    col = max(set(ink), key=ink.count)
    new = Image.new('RGBA', d3.size, d3.getpixel((0, 0)))
    ImageDraw.Draw(new).text((54, 96), 'Stay tuned!', font=font(BOLD, 48), fill=col, anchor='lm')
    out['demo03'] = new
    for name, im in out.items():
        assert name in o, name
    out.update(name_entry_labels())
    for name, im in out.items():
        im.save(os.path.join(HERE, 'png', name + '.png'))
    print('drew', len(out))
    return out


if __name__ == '__main__':
    main()
