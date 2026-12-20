"""Release trailer and README GIF, silent: title cards + clips of a recorded play-through and of the English movies.
The play-through is work/cap/intro2.mp4 (tools/intro.sh 70 work/cap/intro2.mp4, gitignored: record it first).
Usage: work/venv/bin/python tools/trailer.py [gif]   -> dist/asuka-en-trailer.mp4 | docs/media/asuka-en.gif
(needs ffmpeg; the gif also needs gifsicle)"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CAP, OP, END = 'work/cap/intro2.mp4', 'gfx/disc/OP.SFD', 'gfx/disc/END.SFD'
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
W, H, FPS = 1280, 720, 30
TMP = 'work/trailer'

# (source, start s, length s) or ('card', [(text, size, grey), ...], length s)
SEGS = [
    ('card', [('Shiren the Wanderer Gaiden', 58, 255), ('Swordswoman Asuka Arrives!', 44, 255), ('', 20, 0),
              ('Dreamcast · 2002 · never released in English', 30, 170)], 3.5),
    (OP, 14, 9),
    ('card', [('Now playable in English', 60, 255)], 2.5),
    (CAP, 0, 0),        # filled in below: CLIPS
    ('card', [('Story, items, monsters, menus,', 44, 255), ('graphics, movies and staff roll', 44, 255)], 3),
    (END, 60, 8),
    ('card', [('English patch v0.9 (beta)', 54, 255), ('', 20, 0), ('github.com/second-save/shiren-gaiden-dc-en', 36, 200),
              ('', 16, 0), ('Bring your own copy of the game', 28, 150)], 5),
]
# play-through clips (start s, length s), in order; they replace the (CAP, 0, 0) row
CLIPS = [(38, 7), (92, 6), (210, 8), (318, 7), (524, 7), (645, 9)]
GIF = [(OP, 56, 2.5), (CAP, 45, 3), (CAP, 212, 4), (CAP, 646, 4.5)]    # (source, start, length) for the README GIF


def card(lines, path):
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    fonts = [ImageFont.truetype(FONT, s) for _, s, _ in lines]
    hs = [d.textbbox((0, 0), t or ' ', font=f)[3] + s // 2 for (t, s, _), f in zip(lines, fonts)]
    y = (H - sum(hs)) // 2
    for (t, s, g), f, h in zip(lines, fonts, hs):
        d.text((W // 2, y), t, font=f, fill=(g, g, g), anchor='mt')
        y += h
    im.save(path)


def piece(k, seg):
    """One segment as a 1280x720 30 fps clip with a short fade at both ends."""
    out = '%s/%02d.mp4' % (TMP, k)
    src, a, b = seg
    if src == 'card':
        card(a, out + '.png')
        inp, n = ['-loop', '1', '-t', str(b), '-i', out + '.png'], b
        vf = 'fps=%d' % FPS
    else:
        inp, n = ['-ss', str(a), '-t', str(b), '-i', src], b
        vf = 'fps=%d,scale=960:720:flags=lanczos,pad=%d:%d:(ow-iw)/2:0' % (FPS, W, H)     # 4:3 picture, pillarboxed
    vf += ',fade=in:st=0:d=0.3,fade=out:st=%.2f:d=0.3' % (n - 0.3)
    subprocess.run(['ffmpeg', '-y', '-v', 'error'] + inp + ['-vf', vf, '-an', '-c:v', 'libx264', '-crf', '17',
                    '-pix_fmt', 'yuv420p', out], check=True)
    return out


def main():
    os.chdir(ROOT)
    os.makedirs(TMP, exist_ok=True)
    if sys.argv[1:] == ['gif']:
        parts = []
        for k, (src, a, b) in enumerate(GIF):
            p = '%s/g%02d.mp4' % (TMP, k)
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(a), '-t', str(b), '-i', src, '-vf',
                            'fps=8,scale=320:240:flags=lanczos', '-an', '-c:v', 'libx264', '-crf', '12', p], check=True)
            parts.append(p)
        open(TMP + '/g.txt', 'w').write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts))
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', TMP + '/g.txt', '-vf',
                        'split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4',
                        TMP + '/g.gif'], check=True)
        out = 'docs/media/asuka-en.gif'
        subprocess.run(['gifsicle', '-O3', '--lossy=80', TMP + '/g.gif', '-o', out], check=True)
        print(out, os.path.getsize(out))
        assert os.path.getsize(out) <= 1024 * 1024, 'GIF over 1 MB: shorten GIF or raise --lossy'
        return
    segs = []
    for s in SEGS:
        segs += [(CAP, a, b) for a, b in CLIPS] if s == (CAP, 0, 0) else [s]
    parts = [piece(k, s) for k, s in enumerate(segs)]
    open(TMP + '/list.txt', 'w').write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts))
    out = 'dist/asuka-en-trailer.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', TMP + '/list.txt', '-r', str(FPS), '-c:v', 'libx264',
                    '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
    print(out, os.path.getsize(out))


if __name__ == '__main__':
    main()
