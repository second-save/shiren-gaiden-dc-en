"""Batch tools.
  lint.py make             -> text/batch/bNN.json  (unique JP strings in first-appearance order)
  lint.py check [bNN ...]  -> validate text/en/bNN.json against its batch; exit 1 on any error
Rules: ASCII + {XXXX} codes + the アスカ＠ name token only; same codes, same %-specifiers in order;
lines <= JP lines; code/fmt lines <= 38 columns (<c> lines <= 40), menu <= 30; raw <= max bytes when given.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import scr, extract

ROOT = os.path.join(os.path.dirname(__file__), '..')
W = 38
# debug menus / cut content never shown to players
SKIP_UNITS = {'SSCR00', 'SSCR73'}
SKIP_RAW = {'SSCR02', 'SSCR06', 'SSCR86'}     # effect / map-type labels of the debug menus (SSCR82 is not one:
                                             # its place names show in the status panel)
BATCH_BYTES = 11000


def wanted(uid, kind):
    return kind != 'dbg' and uid not in SKIP_UNITS and not (kind == 'raw' and uid in SKIP_RAW)


def readings(uid, unit, sites):
    """{reading pos: name pos}: item records keep a kana reading after the name; it gets the name's translation."""
    if uid != 'SSCR04':
        return {}
    return {ch[1][0]: ch[0][0] for ps, t, ce, ch, inner in scr.records(unit, [s for s in sites if s[1] == 'raw'])
            if len(ch) == 2 and 1 in inner}


def collect():
    """{jp: {'kinds': set, 'max': int|None, 'first': id}} in first-appearance order."""
    out = {}
    for name, uid, unit in extract.all_units():
        sites = scr.scan(unit)
        rd = readings(uid, unit, sites)
        raws = [s for s in sites if s[1] == 'raw']
        free = {s[0] for r in scr.records(unit, raws) for s in r[3]} | set(scr.exports(unit)[0]) if raws else set()
        for pos, kind, pre, text, n in sites:
            if not scr.has_jp(text) or not wanted(uid, kind) or pos in rd:
                continue
            # unanchored 10/11 bytes in data tables look like one-kanji strings: drop them
            if len(scr.JP.findall(text)) < 2 and not re.search('[ぁ-ん]', text):
                continue
            e = out.setdefault(text, {'kinds': set(), 'max': None, 'first': '%s:%05x' % (uid, pos)})
            e['kinds'].add(kind)
            if kind == 'raw' and pos not in free and scr.table_entry(unit, pos) is None:
                e['max'] = min(n - 1, e['max'] or 999)      # nothing points at it: it has to fit where it is
    return out


def cols(line):
    line = re.sub(r'\{[0-9A-F]{4}\}', '', line).replace(scr.NAME, 'Asuka ').replace('%s', 'x' * 10).replace('%d', '9999')
    return len(line)


def check_one(b, en):
    errs = []
    jp, kind = b['jp'], b['kind']
    if not isinstance(en, str) or not en.strip('\n '):
        return ['empty']
    rest = re.sub(r'\{[0-9A-F]{4}\}', '', en).replace(scr.NAME, '').replace('<c>', '')
    bad = sorted(set(c for c in rest if not (c == '\n' or ' ' <= c <= '~')))
    if bad:
        errs.append('non-ASCII chars %r' % ''.join(bad))
    if sorted(re.findall(r'\{[0-9A-F]{4}\}', jp)) != sorted(re.findall(r'\{[0-9A-F]{4}\}', en)):
        errs.append('control codes differ')
    if re.findall(r'%[-0-9]*[sdXx]', jp) != re.findall(r'%[-0-9]*[sdXx]', en):
        errs.append('%-specifiers differ or reordered')
    if jp.count(scr.NAME) and not en.count(scr.NAME):
        errs.append('name token %s missing' % scr.NAME)
    if en.count('\n') > jp.count('\n') and kind != 'raw':
        errs.append('too many lines (%d > %d)' % (en.count('\n') + 1, jp.count('\n') + 1))
    if jp.startswith('\n') != en.startswith('\n') and kind == 'code':
        errs.append('leading newline must match the Japanese')
    if b.get('max') and len(re.sub(r'\{[0-9A-F]{4}\}', 'xx', en).replace(scr.NAME, 'x' * 8)) > b['max']:
        errs.append('too long: %d bytes, this string cannot move and has room for %d' % (
            len(re.sub(r'\{[0-9A-F]{4}\}', 'xx', en).replace(scr.NAME, 'x' * 8)), b['max']))
    lim = 30 if kind == 'menu' else W
    for ln in en.split('\n'):
        c, l = (cols(ln[3:]), 40) if ln.startswith('<c>') else (cols(ln), lim)
        if c > l:
            errs.append('line too wide (%d > %d): %r' % (c, l, ln))
    return errs


if __name__ == '__main__':
    bdir, edir = os.path.join(ROOT, 'text', 'batch'), os.path.join(ROOT, 'text', 'en')
    os.makedirs(bdir, exist_ok=True); os.makedirs(edir, exist_ok=True)
    if sys.argv[1] == 'make':
        items, cur, size = collect(), [], 0
        old = sorted(glob.glob(os.path.join(bdir, 'b*.json')))        # earlier batches stay; only new strings are batched
        have = {b['jp'] for f in old for b in json.load(open(f))}
        items = {jp: e for jp, e in items.items() if jp not in have}
        nb, base = len(old), 100000 * len(old)
        order = {'menu': 0, 'fmt': 1, 'set': 2, 'raw': 3, 'code': 4}
        for n, (jp, e) in enumerate(items.items()):
            kind = sorted(e['kinds'], key=order.get)[0]
            cur.append({'n': base + n, 'kind': kind, 'at': e['first'], 'jp': jp})
            if e['max']:
                cur[-1]['max'] = e['max']
            size += len(jp.encode('cp932'))
            if size >= BATCH_BYTES:
                json.dump(cur, open(os.path.join(bdir, 'b%02d.json' % nb), 'w'), ensure_ascii=False, indent=1)
                cur, size, nb = [], 0, nb + 1
        if cur:
            json.dump(cur, open(os.path.join(bdir, 'b%02d.json' % nb), 'w'), ensure_ascii=False, indent=1); nb += 1
        print(len(items), 'strings in', nb, 'batches')
    else:
        names = sys.argv[2:] or [os.path.basename(f)[:-5] for f in sorted(glob.glob(os.path.join(bdir, 'b*.json')))]
        bad = 0
        for nm in names:
            batch = json.load(open(os.path.join(bdir, nm + '.json')))
            p = os.path.join(edir, nm + '.json')
            if not os.path.exists(p):
                print(nm, 'MISSING'); bad += 1; continue
            en = json.load(open(p))
            for b in batch:
                errs = check_one(b, en.get(str(b['n']))) if str(b['n']) in en else ['missing']
                for e in errs:
                    bad += 1
                    print('%s #%d %s: %s' % (nm, b['n'], b['kind'], e))
        print('errors:', bad)
        sys.exit(1 if bad else 0)
