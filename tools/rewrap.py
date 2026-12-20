"""Re-wrap entries that fail the width lint after a term change: each run of lines between blank lines/page codes
is re-flowed to 38 columns, keeping the one-space indent of continuation lines.  usage: rewrap.py"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import lint
ROOT = os.path.join(os.path.dirname(__file__), '..')


def flow(text, width=38):
    lines = text.split('\n')
    tail = '\n' if text.endswith('\n') else ''
    words = ' '.join(l.strip() for l in lines if l.strip()).split(' ')
    indent = ' ' if len(lines) > 1 and lines[1].startswith(' ') or lines[0].startswith(' ') else ''
    out, cur = [], (' ' if lines[0].startswith(' ') else '')
    for w in words:
        if lint.cols((cur + ' ' + w) if cur.strip() else cur + w) > width and cur.strip():
            out.append(cur); cur = indent + w
        else:
            cur = (cur + ' ' + w) if cur.strip() else cur + w
    return '\n'.join(out + [cur]) + tail


left = 0
for f in sorted(glob.glob(os.path.join(ROOT, 'text', 'en', 'b*.json'))):
    en = json.load(open(f)); ch = False
    for b in json.load(open(f.replace('/en/', '/batch/'))):
        t = en.get(str(b['n']))
        if isinstance(t, str) and lint.check_one(b, t):
            t2 = re.sub(r'\ba (Electro)', r'an \1', t)
            if lint.check_one(b, t2):
                t2 = flow(t2)
            if lint.check_one(b, t2):
                left += 1; print(os.path.basename(f), b['n'], lint.check_one(b, t2), repr(t2), repr(b['jp']))
            else:
                en[str(b['n'])] = t2; ch = True
    if ch:
        json.dump(en, open(f, 'w'), ensure_ascii=False, indent=0)
print('left', left)
