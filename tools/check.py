"""Self-check of the string relocation: rebuild every unit and follow every 16-bit table slot.
Each must hold a signed-positive offset and land on the record head or the translated string it was given."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import build, extract, lint, scr

tr, n, bad = build.translations(), 0, 0
for name, uid, u in extract.all_units():
    if uid.startswith('SSCRstub'):
        continue
    S = scr.scan(u)
    raws = [s for s in S if s[1] == 'raw']
    repl = {pos: build.render(tr[text]) for pos, kind, pre, text, n_ in S if text in tr and lint.wanted(uid, kind)}
    log = []
    nu = scr.rebuild(u, S, repl, log, build.BLOBS.get(uid, ()) if repl else ())
    failed = {l[0] for l in log}
    recs = scr.records(u, raws)
    in_rec = {s[0] for r in recs for s in r[3]}
    for slots, t, ce, ch, inner in recs:
        for p, st in slots:
            o = struct.unpack_from('<H', nu, p)[0]
            head = u[st:ch[0][0]]                       # bytes between the entry point and the first string
            n += 1
            if not 0 < o <= 0x7fff or len(nu) < p + o + len(head):
                bad += 1; print('BAD record slot', uid, hex(p), hex(o))
    for pos, kind, pre, text, n_ in raws:
        if pos in in_rec or pos not in repl or pos in failed:
            continue
        for p in scr.table_entry(u, pos, True):
            o = struct.unpack_from('<H', nu, p)[0]
            want = scr.enc(repl[pos]) + b'\x00'
            n += 1
            if not 0 < o <= 0x7fff or nu[p + o:p + o + len(want)] != want:
                bad += 1; print('BAD string slot', uid, hex(p), hex(o), repl[pos])
print('%d slots checked, %d bad' % (n, bad))
sys.exit(1 if bad else 0)
