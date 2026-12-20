"""Self-check of the string relocation: rebuild every unit, then
1. follow every 16-bit table slot: it must be in signed range and land on its record head or its translated string;
2. walk the monster, item and skill tables the way the game does, in the Japanese and the rebuilt unit side by side:
   every number must be the same and every name must be the translation;
3. outside strings and slots, no byte may change (this catches a slot that was only a chance match);
4. run every translated instruction from its old address, through the jumps: same opcode, the translated text, then
   the original argument count and arguments, then the original next instruction."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import build, extract, lint, scr

tr, n, bad = build.translations(), 0, 0


def err(*a):
    global bad
    bad += 1
    print('BAD', *a)


def cstr(u, p):
    return u[p:u.index(b'\0', p)]


def monsters(uid, u, nu, repl):
    """Main table -> family (id, model name, level slots) -> level record (52 bytes + name)."""
    k = 0
    for p in range(*scr.MONSTERS, 2):
        a, b = scr.follow(u, p), scr.follow(nu, p)
        ma, mb = scr.follow(u, a + 2), scr.follow(nu, b + 2)
        if u[a:a + 10] != nu[b:b + 10] or cstr(u, ma) != cstr(nu, mb):
            err('monster family', hex(p))
        for q in range(0, ma - a - 10, 2):
            ta, tb = scr.follow(u, a + 10 + q), scr.follow(nu, b + 10 + q)
            at = ta + 52 if ta + 50 not in repl else ta + 50
            want = scr.enc(repl[at]) if at in repl else cstr(u, at)
            k += 1
            if u[ta:at] != nu[tb:tb + at - ta] or cstr(nu, tb + at - ta) != want:
                err('monster level', hex(p), q // 2, cstr(nu, tb + at - ta), want)
    return k


def skills(uid, u, nu, repl):
    k = 0
    for r in scr.SKILLS:
        if any(u[r + d] != nu[r + d] for d in (0, 1, 4, 5, *range(10, 0x14))):
            err('skill row', hex(r))
        for d in (2, 6, 8):
            t = scr.follow(u, r + d)
            k += 1
            if cstr(nu, scr.follow(nu, r + d)) != (scr.enc(repl[t]) if t in repl else cstr(u, t)).rstrip(b' ') \
                    and cstr(nu, scr.follow(nu, r + d)).rstrip(b' ') != scr.enc(repl.get(t, '')).rstrip(b' '):
                err('skill string', hex(r), d, cstr(nu, scr.follow(nu, r + d)))
    return k


for name, uid, u in extract.all_units():
    if uid.startswith('SSCRstub'):
        continue
    S = scr.scan(u)
    raws = [s for s in S if s[1] == 'raw']
    repl = build.replacements(uid, u, S, tr, [])
    if not repl:
        continue
    log = []
    nu = scr.rebuild(u, S, repl, log, build.BLOBS.get(uid, ()))
    failed = {l[0] for l in log}
    recs = scr.records(u, raws)
    in_rec = {s[0] for r in recs for s in r[3]}
    slots_ok = set()
    for slots, t, ce, ch, inner in recs:
        for p, st in slots:
            o = struct.unpack_from('<h', nu, p)[0]
            head = bytearray(u[st:ch[0][0]])            # bytes between the entry point and the first string
            got = bytearray(nu[p + o:p + o + len(head)])
            for q in inner.values():                    # these point at the record's later strings, which shift
                for x in (head, got):
                    if q >= st:
                        x[q - st:q - st + 2] = b'\0\0'
            n += 1
            slots_ok.add(p)
            if head != got:
                err('record slot', uid, hex(p), hex(o))
    for pos, kind, pre, text, n_ in raws:
        if pos in in_rec or pos not in repl:
            continue
        ps = scr.table_entry(u, pos, True)
        slots_ok.update(ps)
        if pos in failed:
            continue
        for p in ps:
            o = struct.unpack_from('<h', nu, p)[0]
            want = scr.enc(repl[pos])
            n += 1
            if cstr(nu, p + o).rstrip(b' ') != want.rstrip(b' '):
                err('string slot', uid, hex(p), hex(o), repl[pos])
    if uid == 'SSCR03':
        n += monsters(uid, u, nu, repl)
    if uid == 'SSCR04':
        n += skills(uid, u, nu, repl)
    for pos, kind, pre, text, n_ in S:
        if kind == 'raw' or pos not in repl or pos in failed:
            continue
        def run(p):
            while nu[p] == 0x12 and p != end:
                p = scr.follow(nu, p + 1)
            return p
        args = b''
        if u[pos] != 0x10:                              # dialogue has no arguments; every other one has a count
            args = u[pos + n_:pos + n_ + 1 + 2 * u[pos + n_]]
        end = pos + n_ + len(args)
        p = run(pos)
        want = pre + scr.enc(repl[pos])
        e = nu.index(b'\0', p + len(pre)) + 1
        n += 1
        if nu[p:e - 1].rstrip(b' ') != want.rstrip(b' ') or nu[e:e + len(args)] != args or run(e + len(args)) != end:
            err('instruction', uid, hex(pos), repl[pos][:40], nu[e:e + 8].hex(' '), 'want', args.hex(' '))
    free = bytearray(len(u))                            # 1 = may change: strings, records, argument lists, slots
    exp, base = scr.exports(u)
    for s in S:
        tl = scr.trailer(u, s[0], s[1], s[4])
        free[s[0]:s[0] + s[4] + len(tl or b'')] = b'\1' * (s[4] + len(tl or b''))
    for slots, t, ce, ch, inner in recs:
        free[t:ce] = b'\1' * (ce - t)
    for start, size in build.BLOBS.get(uid, ()):
        free[start:start + size] = b'\1' * size
    for p in slots_ok:
        free[p:p + 2] = b'\1\1'
    for ps in exp.values():
        for p in ps:
            free[p:p + 4] = b'\1' * 4
    diff = [i for i in range(len(u)) if u[i] != nu[i] and not free[i]]
    if diff:
        err('bytes changed outside strings', uid, [hex(i) for i in diff[:8]])
    for x, ps in exp.items():                           # exports: same bytes behind each, or the translated string
        for p in ps:
            y = base + struct.unpack_from('<I', nu, p)[0]
            if x < len(u) and y != x and x not in repl and not any(s <= x < s + z for s, z in build.BLOBS.get(uid, ())):
                err('export moved', uid, hex(x))
            if y == x and x < len(u) and any(t <= x < ce for _, t, ce, _, _ in recs):
                err('export into a record', uid, hex(x))
    for l in log:
        print('note: no room, left Japanese', uid, hex(l[0]), l[1:])
print('%d pointers checked, %d bad' % (n, bad))
sys.exit(1 if bad else 0)
