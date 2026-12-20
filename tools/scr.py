"""Script-container codec for SSCR.BIN / DATASCR.BIN (Chunsoft/Neverland script VM).

Text lives inline in bytecode:
  code   10|11 <cstring>                 message ops
  fmt    61 12 <operand:2> <cstring>     sprintf-style string
  menu   61 13 <operand:2> <2 bytes> <cstring>   menu entry
  set    98 <2 bytes> <cstring>          string assignment (labels, name pieces)
  dbg    61 0c <cstring>                 debug print (left alone)
  raw    <cstring> with no opcode in front (data tables, prompts)

A unit is a module: SSCR units have a 16-byte name first. The module starts with 64 u16 hash buckets, each the
offset of a list of (u16 symbol, u32 offset) closed by ffff: the exports. Data tables are runs of u16 offsets
relative to their own address. A raw string that grows is moved when something points at it: an export, a table
slot, or a table slot that points at the record it ends (records are rebuilt whole, inner offsets included).
String bytes: SJIS pairs, ASCII, \\n, 1F xx (wait/effect), 01 xx (colour).
Jump: 12 <s16 rel>, target = address of the s16 + rel.

A longer replacement is moved to the unit's tail: the op is overwritten by a jump, the island
holds the whole op plus a jump back. Hops through the dead bytes of other moved ops cover >32K.
"""
import os, re, struct

TXT = rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\x0a]|\x1f[\x01-\xff]|\x01[\x01-\x0f])'
OPERAND = rb'[\x50-\xff][\x00-\xff]'
SITE = re.compile(
    rb'(?P<code>[\x10\x11])(?P<s1>' + TXT + rb'+)\x00'
    rb'|(?P<fmt>\x61\x12' + OPERAND + rb')(?P<s2>' + TXT + rb'+)\x00'
    rb'|(?P<menu>\x61\x13' + OPERAND + rb'[\x00-\xff]{2})(?P<s3>' + TXT + rb'+)\x00'
    rb'|(?P<set>\x98(?:\x00[\x00-\x03]|\xb8\x00))(?P<s4>' + TXT + rb'+)\x00'      # string assign
    rb'|(?P<dbg>\x61\x0c)(?P<s5>' + TXT + rb'+)\x00')                               # debug print, never shown
LABEL = rb'(?<=\x00)(?:\x8f\x82|\x96\xee|\x8f\xf1|\x9a\xe2)'      # one-kanji item categories: shield, arrow, staff, pot
RAW = re.compile(rb'(?<![\x81-\x9f\xe0-\xea])(' + TXT + rb'{2,}|' + LABEL + rb')\x00')
JP = re.compile(r'[ぁ-ゖァ-ヺ一-鿿々〆]')
NAME = 'アスカ＠'  # player-name macro, kept verbatim
PLAIN = re.compile(r'[ぁ-んァ-ヶー]{2}|壺|[一-鿿]{3}')
SHORT = {'盾', '矢', '杖', '壺', '呪詛', '×石'}      # names too short for the rule in scan()


def has_jp(t):
    return bool(JP.search(t.replace(NAME, '')))


def _dec(b):
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if c in (0x1f, 0x01):
            out.append('{%02X%02X}' % (c, b[i + 1])); i += 2
        elif c >= 0x81:
            out.append(b[i:i + 2].decode('cp932')); i += 2
        else:
            out.append(chr(c)); i += 1
    return ''.join(out)


def enc(t):
    out = bytearray()
    for part in re.split(r'(\{[0-9A-F]{4}\})', t):
        if re.fullmatch(r'\{[0-9A-F]{4}\}', part):
            out += bytes.fromhex(part[1:5])
        else:
            out += part.encode('cp932')
    return bytes(out)


def scan(buf, start=0, end=None):
    """Yield (pos, kind, prefix_bytes, text) for every string site; raw sites fill the gaps."""
    end = len(buf) if end is None else end
    sites, covered = [], []
    for m in SITE.finditer(buf, start, end):
        kind = next(k for k in ('code', 'fmt', 'menu', 'set', 'dbg') if m.group(k))
        pre = m.group(kind)
        s = m.group('s1') or m.group('s2') or m.group('s3') or m.group('s4') or m.group('s5')
        try:
            t = _dec(s)
        except UnicodeDecodeError:
            continue
        sites.append((m.start(), kind, pre, t, m.end() - m.start()))
        covered.append((m.start(), m.end()))
    ci = 0
    for m in RAW.finditer(buf, start, end):
        while ci < len(covered) and covered[ci][1] <= m.start():
            ci += 1
        if ci < len(covered) and covered[ci][0] < m.end():
            continue
        try:
            t = _dec(m.group(1))
        except UnicodeDecodeError:
            continue
        # raw hits are unanchored: keep only plausible text (2+ JP chars; with a rare level-2 kanji, such as the one
        # for "pot", only next to a run of kana or of three kanji)
        if t in SHORT or len(JP.findall(t.replace(NAME, ''))) >= 2 and (PLAIN.search(t) or not re.search(
                rb'(?:^|[^\x81-\x9f\xe0-\xea])(?:\x98[\x9f-\xfc]|[\x99-\x9f\xe0-\xea].)', m.group(1))):
            sites.append((m.start(), 'raw', b'', t, m.end() - m.start()))
    sites.sort()
    return sites


def units(name, data, exe=None):
    """Split a container into (unit_id, start, end). SSCR stubs (id -1) are units too, so offsets can shift."""
    if name == 'SSCR':
        ents = sorted((off, i, k) for k, (i, off) in enumerate(
            struct.unpack_from('<iI', data, o) for o in range(0, 0x2e0, 8)))
        return [('SSCR%02d' % i if i >= 0 else 'SSCRstub%02d' % k, off,
                 ents[n + 1][0] if n + 1 < len(ents) else len(data)) for n, (off, i, k) in enumerate(ents)]
    out = []
    for k in range(59):
        off, sz = struct.unpack_from('<II', exe, DATASCR_INDEX + k * 8)
        out.append(('SCR%02d' % k, off, off + (sz & 0xffffff)))
    return out


# slots the search in table_entry gets wrong: {(unit name, string): slots}. [] = its only match is a chance one.
SLOT = {(b'ITEMMSG', 0x5fd8): []}
OPERAND = re.compile(rb'(?=\x1a\x88\x01\x6f..\x00\x00)', re.S)     # instruction with a signed slot: always a string
MONSTERS, NPCS = (0x504, 0x65e), (0x65e, 0x76e)         # CHRDATA slot tables
SKILLS = range(0x7cc7, 0x840b, 0x14)                    # ITEMDATA rows: u16 id, slots: help +2, name +6, reading +8


def follow(unit, p):
    return p + struct.unpack_from('<h', unit, p)[0]


def known_slots(unit, pos):
    """The slots of a string whose table layout is known, else None."""
    name = unit[:16].rstrip(b'\0')
    if name == b'ITEMDATA':
        ps = [r + d for r in SKILLS for d in (2, 6, 8) if follow(unit, r + d) == pos]
        if ps:
            return ps
    ps = [m.start() + 4 for m in OPERAND.finditer(unit) if follow(unit, m.start() + 4) == pos]
    return ps or SLOT.get((name, pos))


def tiers(unit):
    """{start: [slots]} of the CHRDATA monster level records (52 bytes, then the name). A monster slot leads to a
    family: u16 id, u16 slot of the model name, 6 bytes, then one slot per level up to the model name."""
    out = {}
    for p in range(*MONSTERS, 2):
        fam = follow(unit, p)
        for q in range(fam + 10, follow(unit, fam + 2), 2):
            ps = out.setdefault(follow(unit, q), [])
            if q not in ps:
                ps.append(q)
    return out


def table_entry(unit, pos, every=False):
    """Address of the self-relative u16 table entry that points at the raw string at pos (None if not unique)."""
    def target(p):
        return p + struct.unpack_from('<H', unit, p)[0]
    def is_str(t):
        return 0 < t < len(unit) and unit[t - 1] == 0
    ks = known_slots(unit, pos)
    if ks is not None:
        return ks if every else (ks or [None])[0]
    c = [p for p in range(max(0, pos - 0x1000), pos - 1) if target(p) == pos
         and (is_str(target(p + 2)) or is_str(target(p - 2)))]
    if len(c) > 1:      # chance hits have one string neighbour at most; a real table entry has two
        c = [p for p in c if is_str(target(p + 2)) and is_str(target(p - 2))]
    if every:           # neighbouring entries may share one string (two maps with the same name)
        return c if c and all(q - p == 2 for p, q in zip(c, c[1:])) else []
    return c[0] if len(c) == 1 else None


def exports(unit):
    """({target offset in unit: [positions of the u32 holding it]}, module base)."""
    out, base = {}, 0x10 if unit[:2].isalpha() else 0
    if len(unit) < base + 0x82:
        return out, base
    for p in sorted(set(struct.unpack_from('<64H', unit, base))):
        q = base + p
        while q + 6 <= len(unit) and struct.unpack_from('<H', unit, q)[0] != 0xffff:
            out.setdefault(base + struct.unpack_from('<I', unit, q + 2)[0], []).append(q + 2)
            q += 6
    return out, base


def records(unit, raws, hmax=96):
    """Records that end in strings and are reached through table slots (u16, relative to the slot) pointing at a
    fixed distance before their first string. Returns [(slots, start, end, [sites], {string index: inner pointer})].
    Chance hits are common among single u16s, so a slot only counts inside a run: three neighbours with the same
    head length, or four with head lengths that each have such a run."""
    n = len(unit)
    tgt = [p + unit[p] + (unit[p + 1] << 8) for p in range(n - 1)]
    chains, cur = [], []
    for s in raws:
        if cur and cur[-1][0] + cur[-1][4] != s[0]:
            chains.append(cur); cur = []
        cur.append(s)
    if cur:
        chains.append(cur)
    c_at, floor, prev_end = {}, {}, 0
    for ch in chains:
        c_at[ch[0][0]] = ch
        floor[ch[0][0]] = max(prev_end, ch[0][0] - hmax, 0x80)     # a head cannot reach into the strings before it
        prev_end = ch[-1][0] + ch[-1][4]
    firsts = sorted(c_at)
    import bisect

    def heads(p):                                 # head lengths under which the slot at p points at a record
        t, out = tgt[p], []
        i = bisect.bisect_right(firsts, t)
        while i < len(firsts) and firsts[i] - t <= hmax:
            if t >= floor[firsts[i]]:
                out.append(firsts[i] - t)
            i += 1
        return out

    hs = [heads(p) if p < n - 1 else [] for p in range(n)]
    valid = {}                                    # slot -> head length

    def runs(ok, need):
        for par in (0, 1):
            p = par
            while p < n - 1:
                q = p
                while q < n - 1 and ok(q):
                    q += 2
                if (q - p) // 2 >= need and len({tgt[x] for x in range(p, q, 2)}) >= need:
                    yield range(p, q, 2)
                p = max(q, p + 2)

    for h in range(1, hmax + 1):
        for r in runs(lambda q: h in hs[q], 3):
            for q in r:
                valid.setdefault(q, h)
    trusted = set(valid.values())
    for r in runs(lambda q: any(h in trusted for h in hs[q]), 4):
        for q in r:
            valid.setdefault(q, next(h for h in hs[q] if h in trusted))
    by = {}                                       # chain start -> [(slot, record start)]
    for q, h in valid.items():
        by.setdefault(tgt[q] + h, []).append((q, tgt[q]))
    starts = {t for v in by.values() for q, t in v}
    out = []
    for c0, v in sorted(by.items()):
        ch = c_at[c0]
        t, ce = min(t for q, t in v), ch[-1][0] + ch[-1][4]
        inner = {}
        for k, s in enumerate(ch[1:], 1):         # a u16 in the head that points at a later string of the record
            c = [q for q in range(t, c0 - 1) if tgt[q] == s[0]]
            if len(c) == 1:
                inner[k] = c[0]
        out.append((sorted(v), t, ce, ch, inner, ce in starts or ce in c_at))
    # strings must close the record: true when the next record (or string) starts right behind, for most of them
    share = sum(r[5] for r in out) / max(len(out), 1)
    out = [r[:5] for r in out] if share >= 0.6 else [r[:5] for r in out if r[5]]
    if unit.startswith(b'CHRDATA\0'):             # exact layout: the search above also hits stats and model names here
        out = [r for r in out if all(NPCS[0] <= p < NPCS[1] for p, _ in r[0])]
        at = {s[0]: s for s in raws}
        for t, ps in tiers(unit).items():
            s = at.get(t + 52) or at.get(t + 50)  # a monster id of 0x91f reads as a control code before the name
            if s:
                out.append((sorted((p, t) for p in ps), t, s[0] + s[4], [s], {}))
        out.sort(key=lambda r: r[1])
    return out


DATASCR_INDEX = 0x8c173008 - 0x8c010000  # 59 x (u32 offset, u24 size | type<<24) in 1NOSDC.BIN


NEXT_OPS = {0x61, 0x12, 0x00, 0x1a, 0x15, 0x21, 0x20, 0x22, 0x1f, 0x98, 0x4d, 0x7e, 0x10, 0x11}
ARG_LEADS = {0x88, 0xb0, 0xb8, 0x70, 0x48, 0x80, 0x97, 0x00, 0xf0}     # operand types seen in argument lists


def trailer(unit, pos, kind, n):
    """Bytes after a string that belong to the same instruction: an argument count and that many 2-byte operands
    (opcode 11 and the fmt/menu/set ones; dialogue, opcode 10, has none). They have to move with the string: the game
    resets when it reads a jump as the count. None when the bytes do not parse (the string stays put)."""
    if kind not in ('fmt', 'menu', 'set') and unit[pos] != 0x11:
        return b''
    end = pos + n + 1 + 2 * unit[pos + n]
    if unit[pos + n] > 8 or end >= len(unit) or kind != 'code' and unit[end] not in NEXT_OPS \
            or any(unit[q] not in ARG_LEADS for q in range(pos + n + 1, end, 2)):
        return None
    return unit[pos + n:end]


def jump(frm, to):
    rel = to - (frm + 1)
    assert -0x8000 <= rel <= 0x7fff, 'jump out of range'
    return b'\x12' + struct.pack('<h', rel)


def rebuild(unit, sites, repl, log=None, blobs=()):
    """unit: bytes of one block/section. sites: scan() output relative to unit. repl: {pos: new_text}.
    blobs: [(start, size)] plain data reached only through export pointers; it moves to the tail to leave a hole
    within reach of the 16-bit tables. Returns new bytes (same prefix, grown tail)."""
    out = bytearray(unit)
    tail = bytearray()
    base = len(out)
    REACH = 32000
    pool = []                     # [start, end) dead ranges usable for hops
    holes = []                    # [start, end) text left behind by strings moved through an export
    todo, fits = [], []
    exp, mbase = exports(unit)
    raws = [s for s in sites if s[1] == 'raw']
    for start, size in blobs:
        for q in exp[start]:                      # KeyError: not an export target, so not movable
            struct.pack_into('<I', out, q, base + len(tail) - mbase)
        tail += unit[start:start + size]
        holes.append([start, start + size])

    def place(blob, slots=()):
        """Offset for blob: the tail, or a hole when a slot cannot reach the tail. Slots are read as signed 16-bit
        (no original offset is above 0x72f5; a string moved 0xcdf4 away showed as garbage in the menu)."""
        at = base + len(tail)
        if all(0 < at - p <= 0x7fff for p in slots):
            tail.extend(blob)
            return at
        for h in holes:
            if h[1] - h[0] >= len(blob) and all(0 < h[0] - p <= 0x7fff for p in slots):
                at = h[0]
                out[at:at + len(blob)] = blob
                h[0] += len(blob)
                return at
        return None

    def fail(pos, n, t):
        if log is not None:
            log.append((pos, n - 1, t))

    in_rec = set()
    recs = [r for r in records(unit, raws) if any(s[0] in repl for s in r[3])]
    for r in recs:
        in_rec.update(s[0] for s in r[3])
    # 1. strings an export points at (long descriptions): they leave holes for step 2
    for pos, kind, pre, text, n in raws:
        if pos not in repl or pos in in_rec or pos not in exp:
            continue
        new, p = enc(repl[pos]) + b'\x00', table_entry(unit, pos)
        if len(new) <= n and not (recs and base > 0x7000):   # a big unit needs the holes: its tail is out of reach
            out[pos:pos + n] = new + b'\x00' * (n - len(new))
            continue
        at = place(new, [p] if p is not None else [])
        if at is None:
            fail(pos, n, repl[pos]); continue
        for q in exp[pos]:
            struct.pack_into('<I', out, q, at - mbase)
        if p is not None:
            struct.pack_into('<H', out, p, at - p)
        holes.append([pos, pos + n])
    # 2. records, rebuilt whole, and table strings: collected, then settled together (see settle)
    items = []                    # (start, end, new bytes, [(slot, entry offset in the bytes)], sites)
    for slots, t, ce, ch, inner in recs:
        nb, offs = bytearray(unit[t:ch[0][0]]), []
        for pos, kind, pre, text, n in ch:
            offs.append(len(nb))
            nb += enc(repl[pos]) + b'\x00' if pos in repl else unit[pos:pos + n]
        for k, q in inner.items():
            struct.pack_into('<H', nb, q - t, offs[k] - (q - t))
        # NPC records: the u16 at +2 points at an ASCII model name ("N29") right after the name, and the game does not
        # find a moved one (the character is not spawned, then the scene resets). They stay in place; the name is an
        # editor label (dialogue carries its own speaker names), so one that is too long is cut to the room it has.
        m = re.compile(rb'[\x21-\x7e]{2,}\x00').match(unit, ce)
        if m and t + 2 + struct.unpack_from('<H', unit, t + 2)[0] == ce and len(nb) > ce - t:
            pos, n = ch[0][0], ch[0][4]
            nb = bytearray(unit[t:pos]) + enc(repl[pos])[:n - 1].rstrip(b' /.') + b'\x00'
        if m and t + 2 + struct.unpack_from('<H', unit, t + 2)[0] == ce:
            out[t:ce] = nb + b'\x00' * (ce - t - len(nb))
            continue
        items.append((t, ce, bytes(nb), [(p, st - t) for p, st in slots], ch))
    # 3. everything else
    for pos, kind, pre, text, n in sites:
        if pos not in repl or pos in in_rec or (kind == 'raw' and pos in exp):
            continue
        new = pre + enc(repl[pos]) + b'\x00'
        if kind == 'raw':
            ps = table_entry(unit, pos, True)
            if ps:
                items.append((pos, pos + n, new, [(p, 0) for p in ps], [(pos, kind, pre, text, n)]))
            elif len(new) <= n:     # a bare string may be walked over, so it keeps its length
                out[pos:pos + n] = new[:-1] + b' ' * (n - len(new)) + b'\x00'
            else:
                fail(pos, n, repl[pos])
        elif len(new) <= n:
            out[pos:pos + n] = new[:-1] + b' ' * (n - len(new)) + b'\x00'
            tr = trailer(unit, pos, kind, n)
            if n >= 12 and tr is not None:
                fits.append((pos, n + len(tr), bytes(out[pos:pos + n]) + tr))
        elif trailer(unit, pos, kind, n) is None:
            fail(pos, n, repl[pos])
        else:
            tr = trailer(unit, pos, kind, n)
            todo.append((pos, n + len(tr), new + tr))
            pool.append([pos + 3, pos + n + len(tr)])
    # settle the items. One that grew goes to the tail when every slot reaches it (signed 16-bit), else into a hole.
    # Holes are the places of items already moved; when none fits, an item that still fits its place is sent to the
    # tail to make one, or a code string that fits is sent there through a jump.
    def reach(at, slots):
        return all(0 < at + d - p <= 0x7fff for p, d in slots)

    def move(it, at):
        start, end, blob, slots, ch = it
        if at >= base:
            tail.extend(blob)
        else:
            out[at:at + len(blob)] = blob
        for p, d in slots:
            struct.pack_into('<H', out, p, at + d - p)
        holes.append([start, end])

    def hole(size, slots):
        """The highest place a hole offers within reach, so the low ones stay for slots that reach no further."""
        top = min(p + 0x7fff - d for p, d in slots)
        best = None
        for h in holes:
            at = min(h[1] - size, top)
            if at >= h[0] and reach(at, slots) and (best is None or at > best[1]):
                best = (h, at)
        if best is None:
            return None
        h, at = best
        holes.remove(h)
        holes.extend(r for r in ([h[0], at], [at + size, h[1]]) if r[1] > r[0])
        return at

    stay = sorted((it for it in items if len(it[2]) <= it[1] - it[0]), key=lambda it: it[0] - it[1])   # largest first
    later = []
    for it in items:
        if len(it[2]) > it[1] - it[0]:
            if reach(base + len(tail), it[3]):
                move(it, base + len(tail))
            else:
                later.append(it)
    for it in later:
        at = hole(len(it[2]), it[3])
        while at is None:
            ev = next((x for x in stay if reach(base + len(tail), x[3])), None)
            if ev is not None:
                stay.remove(ev); move(ev, base + len(tail))
            else:
                c = next((f for f in fits if f[1] - 3 >= len(it[2]) and reach(f[0] + 3, it[3])), None)
                if c is not None:
                    fits.remove(c); todo.append(c); holes.append([c[0] + 3, c[0] + c[1]])
                else:       # a hole exists but too far: an item in between moves into it and leaves its own place
                    for x in stay:
                        if x[1] - x[0] >= len(it[2]) and reach(x[0], it[3]):
                            at = hole(len(x[2]), x[3])
                            if at is not None:
                                stay.remove(x); move(x, at)
                                break
                    else:   # last resort: the unused end of an item that stays
                        k = next((k for k, x in enumerate(stay) if x[1] - x[0] - len(x[2]) >= len(it[2])
                                  and reach(x[0] + len(x[2]), it[3])), None)
                        if k is None:
                            break
                        x = stay[k]
                        holes.append([x[0] + len(x[2]), x[1]])
                        stay[k] = (x[0], x[0] + len(x[2])) + x[2:]
            at = hole(len(it[2]), it[3])
        if at is None:
            for pos, kind, pre, text, n in it[4]:
                if pos in repl:
                    fail(pos, n, repl[pos])
        else:
            move(it, at)
    for start, end, blob, slots, ch in stay:
        out[start:end] = blob + b'\x00' * (end - start - len(blob))
    spare = [(pos, n + len(trailer(unit, pos, kind, n)), unit[pos:pos + n] + trailer(unit, pos, kind, n))
             for pos, kind, pre, text, n in sites
             if kind != 'raw' and pos not in repl and n >= 9 and trailer(unit, pos, kind, n) is not None]
    spare += fits                 # strings that fit where they are can still be moved out to make hop space

    def hop_slot(lo, hi):
        """3 free bytes with start in [lo, hi]; prefer the one nearest hi."""
        best = None
        for r in pool:
            s = max(r[0], lo)
            if r[1] - r[0] >= 3 and s <= hi and s + 3 <= r[1]:
                cand = min(hi, r[1] - 3)
                if best is None or cand > best[1]:
                    best = (r, cand)
        if best is None:
            return None
        r, at = best
        if at == r[0]:
            r[0] += 3
        elif at + 3 == r[1]:
            r[1] -= 3
        else:
            pool.append([at + 3, r[1]]); r[1] = at
        return at

    def route(frm, to):
        """Write jumps from frm (3 bytes available there) to `to`, hopping as needed."""
        cur = frm
        while abs(to - cur) > REACH:
            lo, hi = (cur + 3, cur + REACH) if to > cur else (cur - REACH, cur - 3)
            at = hop_slot(lo, hi) if to > cur else hop_slot_low(lo, hi)
            if at is None:
                # force-move an untouched string in range to create dead space
                c = [s for s in spare if lo <= s[0] + 3 <= hi]
                assert c, 'no hop space between %#x and %#x' % (cur, to)
                s = max(c, key=lambda s: s[0]) if to > cur else min(c, key=lambda s: s[0])
                spare.remove(s)
                pool.append([s[0] + 3, s[0] + s[1]])
                todo.append(s)
                continue
            put(cur, jump(cur, at))
            cur = at
        put(cur, jump(cur, to))

    def hop_slot_low(lo, hi):
        best = None
        for r in pool:
            s = max(r[0], lo)
            if r[1] - r[0] >= 3 and s <= hi and s + 3 <= r[1]:
                if best is None or s < best[1]:
                    best = (r, s)
        if best is None:
            return None
        r, at = best
        if at == r[0]:
            r[0] += 3
        elif at + 3 == r[1]:
            r[1] -= 3
        else:
            pool.append([at + 3, r[1]]); r[1] = at
        return at

    def put(at, b):
        if at >= base:
            tail[at - base:at - base + len(b)] = b
        else:
            out[at:at + len(b)] = b

    i = 0
    while i < len(todo):
        pos, n, new = todo[i]
        i += 1
        keep = (bytes(out), bytes(tail), [r[:] for r in pool], todo[:], spare[:])
        island = base + len(tail)
        tail += new + b'\x00\x00\x00'       # room for the return jump
        try:
            route(pos, island)
            route(island + len(new), pos + n)
        except AssertionError:              # no way there or back: leave this string as it was
            out[:], tail[:], pool[:], todo[:], spare[:] = keep[0], keep[1], keep[2], keep[3], keep[4]
            pool[:] = [r for r in pool if r != [pos + 3, pos + n]]
            fail(pos, n, '(code) ' + new.decode('cp932', 'replace'))
    return bytes(out) + bytes(tail)
