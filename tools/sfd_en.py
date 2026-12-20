"""English text for the movies' burnt-in Japanese (run with work/venv python: numpy, Pillow, opencv).
  sfd_en.py end SRC.SFD DST.SFD            ending: subtitles, staff roll, "The End", copyright line
  sfd_en.py op SRC.SFD DST.SFD             opening: narration, title subtitle, copyright line
  sfd_en.py end|op SRC.SFD --preview DIR N..   write the edited frames N.. instead of encoding
Text on black is blanked and redrawn; text over the picture is inpainted. Frame numbers are display order.
"""
import json, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import sfd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SUP = '/System/Library/Fonts/Supplemental/'
FONTS = {'r': (SUP + 'Georgia Italic.ttf', 14), 'n': (SUP + 'Georgia.ttf', 19), 'c': (SUP + 'Georgia Italic.ttf', 13),
         's': (SUP + 'Georgia.ttf', 17), 'e': (SUP + 'Arial Rounded Bold.ttf', 22), 'k': (SUP + 'Arial.ttf', 17)}
W, H = sfd.W, sfd.H
SQUEEZE = 0.75      # 480 px are shown 640 wide: draw narrow so letters look normal on screen


def overlay(lines):
    """lines [(kind, x, y, text)] -> float alpha map; x < 0 centres the line on the frame."""
    ov = Image.new('L', (W, H), 0)
    for kind, x, y, text in lines:
        f = ImageFont.truetype(*FONTS[kind])
        l, t, r, b = f.getbbox(text)
        im = Image.new('L', (r + 4, b + 6), 0)
        ImageDraw.Draw(im).text((2, 2), text, font=f, fill=255)
        im = im.resize((max(1, round(im.width * SQUEEZE)), im.height), Image.LANCZOS)
        x = (W - im.width) // 2 if x < 0 else x
        assert x + im.width <= W, text
        ov.paste(im, (x, y - 4), im)
    return np.asarray(ov, np.float32)[..., None] / 255


def draw(fr, ov, a, shadow=False):
    if shadow:    # dark edge so white letters read over a picture
        sh = cv2.dilate(ov[..., 0], np.ones((3, 3), np.uint8))[..., None]
        fr = fr * (1 - sh * a * (0.8 if shadow == 1 else 1))
    return (fr * (1 - ov * a) + 235 * ov * a).astype(np.uint8)


C = '(Chunsoft)'


def col(x, ys, names):
    return [('n', x, y, n) for y, n in zip(ys, names)]


CARDS = [   # one per 8 s, first fully visible at frame 1326
    [('r', 41, 51, 'General Supervisor'), ('n', 52, 81, 'Koichi Nakamura'), ('c', 94, 108, C),
     ('r', 266, 161, 'Supervisors'), ('n', 273, 190, 'Seiichiro Nagahata'), ('c', 316, 218, C),
     ('n', 273, 248, 'Shin-ichiro Tomie'), ('c', 316, 275, C)],
    [('r', 267, 35, 'Music'), ('n', 275, 64, 'Koichi Sugiyama'), ('n', 275, 98, 'Hayato Matsuo'),
     ('r', 267, 172, 'Game Balance'), ('n', 275, 202, 'Daisuke Iizuka'), ('c', 320, 229, C),
     ('n', 275, 258, 'Jiro Ishii'), ('c', 320, 286, C)],
    [('r', 40, 53, 'Character Design'), ('n', 51, 82, 'Nao Ikeda'), ('c', 94, 109, C),
     ('n', 51, 138, 'Kaoru Hasegawa'), ('c', 94, 165, C), ('n', 51, 202, 'Shinichi Shibasaki')],
    [('r', 46, 41, 'Development Director'), ('n', 54, 71, 'Naoyuki Ukeda'), ('r', 45, 147, 'Planning / Scenario'),
     ('n', 54, 175, 'Hiroaki Saito'), ('r', 45, 234, 'Planning'), ('n', 54, 263, 'Moritaka Mizutani')],
    [('r', 266, 37, 'Main Programmer'), ('n', 275, 65, 'Akihiro Suzuki'), ('r', 265, 117, 'Programmers')] +
    col(275, (146, 175, 201, 228, 257, 284), ['Masataka Iida', 'Tsuyoshi Kaneko', 'Shinya Sato', 'Tomoyuki Nasu',
                                             'Tomoki Masuda', 'Daimo Matsuzawa']),
    [('r', 267, 35, 'Art Director'), ('n', 275, 65, 'Yoshimasa Ikeda'), ('r', 267, 105, 'Art'),
     ('n', 275, 133, 'Toshimi Aoyagi'), ('c', 311, 156, C), ('n', 275, 177, 'Mitsuhiko Ofuji'), ('c', 311, 201, C),
     ('n', 275, 223, 'Megumi Muranaka'), ('c', 311, 246, C), ('n', 275, 267, 'Atsushi Sugiyama'), ('c', 311, 291, C)],
    [('r', 41, 31, 'Art')] + col(48, (61, 88, 115, 141, 168, 195, 220, 246, 273), [
        'Satoshi Ishiguro', 'Toyoki Itoi', 'Erika Kame', 'Toru Sato', 'Keiji Takahashi', 'Kaori Nishioka', 'Koji Harada',
        'Koichi Tanihata', 'Shigeki Watanabe']),
    [('r', 35, 31, 'Visual Technology'), ('n', 47, 58, 'N. Kashaguma'), ('r', 35, 110, 'Sound'),
     ('n', 47, 135, 'Chiyoko Mitsumata'), ('c', 88, 161, C), ('r', 36, 191, 'Sound Effects')] +
    col(47, (220, 246, 273), ['Akiko Ishibashi', 'Takao Nakajima', 'Tomoko Morita']),
    [('r', 264, 49, 'Movie Production'), ('n', 274, 88, 'Sakai Graphics Ltd.')] +
    col(274, (135, 169, 196, 223, 251, 277), ['Noboru Shirahase', 'Ryuji Shimatani', 'Kokichi Yamamoto', 'Yusuke Yamazaki',
                                             'Tetsuo Nishikawa', 'Masayuki Kato']),
    [('r', 263, 60, 'Bug Check')] + col(274, (93, 120, 148, 177, 205), [
        'Akira Nishikawa', 'Hiroyuki Miyano', 'Kenji Takano', 'Genichiro Mizutani', 'Nao Murayama']) +
    [('n', 274, 239, 'Natsuko Takagi'), ('c', 316, 266, C)],
    [('r', 36, 56, 'Promotion')] + col(46, (85, 113, 141), ['Yasunobu Masahiro', 'Hiroshi Kawagishi', 'Ikuo Ishizaka']) +
    [('r', 36, 201, 'Publicity / PR'), ('n', 46, 225, 'Asami Seino'), ('r', 265, 201, 'Package / Manual Production')] +
    col(274, (225, 256, 284), ['Yoshihiro Sakuta', 'Toshiki Yamaguchi', 'Yu Kobayashi']),
    [('r', 36, 201, 'Product Management')] + col(46, (225, 256, 283), ['Naoki Aoki', 'Kenta Ueno', 'Takako Takusagawa']) +
    [('r', 268, 142, 'Special Thanks')] + col(276, (172, 199, 225, 256, 283), [
        'Takehiro Uematsu', 'Yasuya Takemura', 'Yuki Tamura', 'Makoto Takada', 'Yukinori Gotani']),
]
CARD0, CARD_LEN, FADE = 1326, 240, 5
SUBS = [   # (first, last, lines) with slack; the band's own brightness gates and fades them
    (400, 500, ['Villager: "Ohh! Here it comes! A big one!"']),
    (530, 610, ['"Tamayaaa!!"']),
    (615, 690, ['Eight Fiends: "Fugyaaaa!!!!!"']),
    (770, 870, ['"............"']),
    (890, 1080, ['Monk Tenshin: "Well, that should teach them', 'a lesson. Ho ho ho."']),
    (1090, 1310, ['Koppa: "Case closed... I guess?"']),
]
BAND = (275, 316)
OVER = [   # text over the picture: (first, last, box, lines)
    (4203, 4445, (30, 40, 210, 130), [('r', 38, 52, 'Production Coordinator'), ('n', 50, 76, 'Shinya Yamada'), ('c', 90, 100, C)]),
    (4443, 4712, (305, 258, 415, 295), [('e', 318, 266, 'The End')]),
]
COPY = (4916, 5040, (78, 128, 402, 159), [('k', -1, 135, '\u00a9 CHUNSOFT / KOICHI SUGIYAMA')])


def end_editor(lines_json):
    det = json.load(open(lines_json))
    cards = []
    for k, lines in enumerate(CARDS):
        s = CARD0 + k * CARD_LEN
        boxes = [L['box'] for L in det if min(L['t1'], s + CARD_LEN - 10) - max(L['t0'], s) >= 20]
        mask = np.zeros((H, W), bool)
        for x0, y0, x1, y1 in boxes:
            mask[max(0, y0 - 5):y1 + 6, max(0, x0 - 5):x1 + 6] = True
        cards.append((s, mask, overlay(lines)))
    subs = [(a, b, overlay([('s', -1, BAND[0] + 3 + 18 * i, t) for i, t in enumerate(ls)])) for a, b, ls in SUBS]
    over = [(a, b, box, overlay(ls)) for a, b, box, ls in OVER]
    copy_ov = overlay(COPY[3])
    last = CARD0 + len(CARDS) * CARD_LEN - FADE      # 4201: the last card cuts to black

    def card_alpha(k, n):
        s = CARD0 + k * CARD_LEN
        up = min(1.0, max(0.0, (n - (s - FADE - 1)) / (FADE + 1)))
        down = 0.0 if n > last else min(1.0, max(0.0, (s + CARD_LEN - n) / (FADE + 1))) if k < len(CARDS) - 1 else 1.0
        return min(up, down)

    hold = [None]

    def edit(n, fr):
        if cards[0][0] - FADE <= n <= last + 2:
            k = (n + FADE - CARD0) // CARD_LEN
            if k >= 1 and n < CARD0 + k * CARD_LEN:
                return hold[0]          # cross-fade between cards: hold the old card, then cut (0.17 s)
            out = fr.copy()
            live = [(k, card_alpha(k, n)) for k in range(len(cards))]
            live = [(k, a) for k, a in live if a > 0]
            for k, _ in live:
                out[cards[k][1]] = 0
            if n > last:
                out[cards[-1][1]] = 0
            for k, a in live:
                out = draw(out, cards[k][2], a)
            hold[0] = out
            return out
        for a, b, ov in subs:
            if a <= n <= b:
                band = fr[BAND[0]:BAND[1]]
                m = band.max() / 210
                if m < 0.1:
                    return None
                out = fr.copy(); out[BAND[0] - 2:BAND[1] + 2] = 0
                return draw(out, ov, min(1.0, m))
        for a, b, (x0, y0, x1, y1), ov in over:
            if a <= n <= b:
                r = fr[y0:y1, x0:x1].astype(np.int16)
                txt = ((r.mean(2) > 150) & (r.max(2) - r.min(2) < 40)).astype(np.uint8)
                if txt.sum() < 60:
                    return None
                out = fr.copy()
                out[y0:y1, x0:x1] = cv2.inpaint(np.ascontiguousarray(out[y0:y1, x0:x1]), cv2.dilate(txt, np.ones((9, 9), np.uint8)), 5, cv2.INPAINT_TELEA)
                return draw(out, ov, min(1.0, txt.sum() / 500), shadow=True)
        a, b, (x0, y0, x1, y1), _ = COPY
        if a <= n <= b:
            m = fr[y0:y1, x0:x1].max() / 222
            if m < 0.1:
                return None
            out = fr.copy(); out[y0:y1, x0:x1] = 0
            return draw(out, copy_ov, min(1.0, m))
        return None
    return edit


NARR = [   # opening narration: (fade-in start, in end, fade-out start, out end, JP box, lines), black brush text on fog
    (74, 92, 148, 166, (141, 150, 338, 176), ['Journeying through countless lands,']),
    (162, 178, 228, 244, (117, 149, 363, 175), ['meeting all manner of people,']),
    (240, 258, 312, 328, (163, 152, 315, 176), ['facing down hardship,']),
    (324, 338, 390, 404, (122, 151, 365, 175), ['testing their own wit and courage...']),
    (402, 416, 488, 502, (103, 135, 378, 191), ['Guided by Kron, the god of travel,', 'such people']),
    (500, 518, 578, 594, (117, 153, 361, 176), ['came to be called wanderers.']),
    (628, 642, 714, 730, (118, 139, 364, 191), ['And this is the tale of one swordswoman who,', "in the midst of her wanderer's training,"]),
    (724, 740, 840, 862, (90, 139, 398, 191), ['came to visit two certain lands...']),
]
TITLE = (3100, (25, 278, 450, 312), [('t', -1, 238, 'Shiren the Wanderer Gaiden: Swordswoman Asuka Arrives!'),
                                     ('t', -1, 288, '\u00a9 CHUNSOFT / KOICHI SUGIYAMA   \u00a9 SEGA, 2002')], 500)
FONTS['t'] = (SUP + 'Arial Rounded Bold.ttf', 16)
FONTS['b'] = (SUP + 'Georgia Bold.ttf', 18)


def strokes(fr, box):
    """(bg - lum) inside the box, and which pixels are neutral: brush strokes are thin, dark and grey."""
    x0, y0, x1, y1 = box
    r = fr[y0:y1, x0:x1]
    lum = r.mean(2).astype(np.int16)
    bg = cv2.morphologyEx(lum.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8)).astype(np.int16)   # thin strokes vanish
    return bg - lum, lum, r.max(2).astype(np.int16) - r.min(2) < 30


def op_editor(src):
    found = {}
    refs = {(b + c) // 2: k for k, (a, b, c, d, box, ls) in enumerate(NARR)}
    for n, fr in enumerate(sfd.frames(src)):      # first pass: each line's stroke mask at full strength
        if n in refs:
            x0, y0, x1, y1 = NARR[refs[n]][4]
            box = (x0 - 6, y0 - 6, x1 + 6, y1 + 6)
            dark, lum, grey = strokes(fr, box)
            full = np.zeros((H, W), bool)
            full[box[1]:box[3], box[0]:box[2]] = (dark > 18) & grey & (lum < 110)
            found[refs[n]] = (box, full, dark)
        if n > max(refs):
            break
    narr = []
    for k, (a, b, c, d, _, ls) in enumerate(NARR):
        box, full, dark = found[k]
        x0, y0, x1, y1 = box
        near = np.zeros((H, W), np.uint8)       # neighbours cross-fade in the same place: judge a line by strokes only it has
        for j in (k - 1, k + 1):
            if j in found:
                near |= found[j][1].astype(np.uint8)
        own = full & (cv2.dilate(near, np.ones((5, 5), np.uint8)) == 0)
        own = (own if own.sum() > 80 else full)[y0:y1, x0:x1]
        ov = overlay([('b', -1, (153 if len(ls) == 1 else 139) + 26 * i, t) for i, t in enumerate(ls)])
        narr.append((a - 20, d + 40, box, own, float(np.median(dark[own])), cv2.dilate(full.astype(np.uint8), np.ones((5, 5), np.uint8)), ov))
    t0, (tx0, ty0, tx1, ty1), tl, tfull = TITLE
    title_ov = overlay(tl)
    plate = [None]

    def edit(n, fr):
        live = []
        for a, d, box, own, full, grow, ov in narr:
            if a < n < d:
                alpha = min(1.0, float(np.median(strokes(fr, box)[0][own])) / full)    # how much of the line is showing
                if alpha > 0.04:
                    live.append((alpha, box, grow, ov))
        if live:
            x0, y0 = min(l[1][0] for l in live), min(l[1][1] for l in live)
            x1, y1 = max(l[1][2] for l in live), max(l[1][3] for l in live)
            mask = np.zeros((H, W), np.uint8)
            for l in live:
                mask |= l[2]
            out = fr.copy()        # one inpaint for all the lines showing, or one line's strokes smear into the other's holes
            out[y0:y1, x0:x1] = cv2.inpaint(np.ascontiguousarray(out[y0:y1, x0:x1]), np.ascontiguousarray(mask[y0:y1, x0:x1]), 3, cv2.INPAINT_TELEA)
            for alpha, _, _, ov in live:
                out = (out * (1 - ov * alpha) + 25 * ov * alpha).astype(np.uint8)
            return out
        if n >= t0:
            r = fr[ty0:ty1, tx0:tx1].astype(np.int16)
            cnt = int(((r.mean(2) > 190) & (r.max(2) - r.min(2) < 30)).sum())
            if n <= t0 + 135:
                plate[0] = fr[ty0:ty1, tx0:tx1].copy()       # the pan has stopped and the line is not up yet: clean strip
                return None
            a = min(1.0, cnt / tfull)
            out = fr.copy()
            out[ty0:ty1, tx0:tx1] = plate[0]
            return draw(out, title_ov, a, shadow=2)
        return None
    return edit


if __name__ == '__main__':
    which, src, dst = sys.argv[1:4]
    edit = {'end': lambda: end_editor(os.path.join(ROOT, 'gfx', 'end_lines.json')), 'op': lambda: op_editor(src)}[which]()
    if dst == '--preview':
        want = {int(a) for a in sys.argv[5:]}
        os.makedirs(sys.argv[4], exist_ok=True)
        for n, fr in enumerate(sfd.frames(src)):
            new = edit(n, fr)       # every frame: the editors keep state
            if n in want:
                Image.fromarray(fr if new is None else new).save(os.path.join(sys.argv[4], '%05d.png' % n))
            if n > max(want):
                break
    else:
        sfd.patch(src, dst, edit)
