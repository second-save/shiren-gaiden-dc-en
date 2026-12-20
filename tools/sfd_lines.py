"""Find burnt-in text lines in a Sofdec movie whose text sits on black bars (run with work/venv python).
  sfd_lines.py MOVIE.SFD OUTDIR   -> OUTDIR/lines.json [{id, t0, t1, box:[x0,y0,x1,y1]}], OUTDIR/sheetN.png (boxes numbered)
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

W, H, FPS = 480, 336, 30


def frames(path, every=1):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    n = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        if n % every == 0:
            yield n, np.frombuffer(b, np.uint8).reshape(H, W, 3)
        n += 1


def runs(flags, gap):
    out, start, last = [], None, None
    for i, f in enumerate(flags):
        if f:
            if start is None:
                start = i
            elif i - last > gap:
                out.append((start, last + 1)); start = i
            last = i
    if start is not None:
        out.append((start, last + 1))
    return out


def text_boxes(fr):
    a = fr.astype(np.int16)
    sat = a.max(2) - a.min(2)
    lum = a.mean(2)
    pic = (sat > 45) | ((lum > 40) & (lum < 110) & (sat > 20))
    rows = np.where(pic.sum(1) > 30)[0]
    text = (lum > 120) & (sat < 28)
    if len(rows):
        y0, y1 = rows[0], rows[-1]
        cols = np.where(pic[y0:y1 + 1].sum(0) > 20)[0]
        x0, x1 = (cols[0], cols[-1]) if len(cols) else (0, W - 1)
        text[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = False
    boxes = []
    for ya, yb in runs(text.any(1), 2):
        if yb - ya < 5:
            continue
        for xa, xb in runs(text[ya:yb].any(0), 22):
            if xb - xa >= 8:
                boxes.append((xa, ya, xb, yb))
    return boxes


def main(path, out):
    os.makedirs(out, exist_ok=True)
    lines, shots = [], {}
    for n, fr in frames(path, 10):
        for b in text_boxes(fr):
            for L in lines:   # same line if boxes nearly coincide and it was seen within the last second
                if n - L['n1'] <= 30 and all(abs(p - q) <= 6 for p, q in zip(b, L['box'])):
                    L['n1'] = n
                    L['box'] = [min(b[0], L['box'][0]), min(b[1], L['box'][1]), max(b[2], L['box'][2]), max(b[3], L['box'][3])]
                    break
            else:
                lines.append({'id': len(lines), 'n0': n, 'n1': n, 'box': list(map(int, b))})
        shots[n] = fr
        for k in [k for k in shots if k < n - 400]:
            del shots[k]
        for L in lines:   # keep a frame ~1 s into each line's life
            if 'shot' not in L and n - L['n0'] >= 30 and L['n1'] == n:
                L['shot'] = Image.fromarray(fr)
    lines = [L for L in lines if L['n1'] - L['n0'] >= 20]
    for i, L in enumerate(lines):
        L['id'] = i
    # sheets: one tile per distinct start frame
    groups = {}
    for L in lines:
        groups.setdefault(L['n0'] // 30, []).append(L)
    tiles = []
    for g in groups.values():
        im = g[0].get('shot')
        if im is None:
            continue
        im = im.copy().resize((W * 2, H * 2)); d = ImageDraw.Draw(im)
        for L in g:
            x0, y0, x1, y1 = [v * 2 for v in L['box']]
            d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=(255, 60, 60))
            d.text((x1 + 5, y0), str(L['id']), fill=(255, 255, 0))
        tiles.append(im)
    for s in range(0, len(tiles), 4):
        sh = Image.new('RGB', (W * 4, H * 4))
        for k, im in enumerate(tiles[s:s + 4]):
            sh.paste(im, ((k % 2) * W * 2, (k // 2) * H * 2))
        sh.save(os.path.join(out, 'sheet%d.png' % (s // 4)))
    json.dump([{'id': L['id'], 't0': L['n0'], 't1': L['n1'], 'box': [int(v) for v in L['box']]} for L in lines],
              open(os.path.join(out, 'lines.json'), 'w'), indent=0)
    print(len(lines), 'lines', len(tiles), 'tiles')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
