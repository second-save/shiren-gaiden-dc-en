"""Dump every Japanese string site of SSCR.BIN / DATASCR.BIN to text/jp/<unit>.json.
Entry: {"id": "<unit>:<hex pos>", "kind", "jp", "max": bytes available in place (raw only)}.
Every string, in script order, is listed in text/ctx/<unit>.txt alongside, for context."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import scr

ROOT = os.path.join(os.path.dirname(__file__), '..')
SRC = os.path.join(ROOT, 'work', 'jp')


def load():
    exe = open(os.path.join(SRC, '1NOSDC.BIN'), 'rb').read()
    return {'SSCR': open(os.path.join(SRC, 'SSCR.BIN'), 'rb').read(),
            'DATASCR': open(os.path.join(SRC, 'DATASCR.BIN'), 'rb').read()}, exe


def all_units():
    files, exe = load()
    for name, data in files.items():
        for uid, s, e in scr.units(name, data, exe):
            yield name, uid, data[s:e]


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'text', 'jp'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'text', 'ctx'), exist_ok=True)
    tot = 0
    for name, uid, unit in all_units():
        sites = scr.scan(unit)
        # roundtrip: every site re-encodes to its original bytes
        for pos, kind, pre, text, n in sites:
            assert pre + scr.enc(text) + b'\x00' == unit[pos:pos + n], (uid, hex(pos))
        ents, ctx = [], []
        for pos, kind, pre, text, n in sites:
            if scr.has_jp(text):
                e = {'id': '%s:%05x' % (uid, pos), 'kind': kind, 'jp': text}
                if kind == 'raw':
                    e['max'] = n - 1
                ents.append(e)
            ctx.append('%05x %s %s' % (pos, kind, json.dumps(text, ensure_ascii=False)))
        tot += len(ents)
        json.dump(ents, open(os.path.join(ROOT, 'text', 'jp', uid + '.json'), 'w'), ensure_ascii=False, indent=0)
        open(os.path.join(ROOT, 'text', 'ctx', uid + '.txt'), 'w').write('\n'.join(ctx) + '\n')
        nb = sum(len(e['jp'].encode('cp932', 'replace')) for e in ents)
        print(uid, 'size %6d  jp sites %5d  jp bytes %6d  %s' % (len(unit), len(ents), nb,
              ','.join('%s=%d' % (k, sum(1 for e in ents if e['kind'] == k)) for k in ('code', 'fmt', 'menu', 'raw'))))
    print('total', tot)
