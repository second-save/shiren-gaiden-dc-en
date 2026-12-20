"""Build the translated disc: build/disc.gdi from rom/jp + text/en/*.json (+ gfx/ overrides).

  build.py            full build
  build.py --test     also force-move the first English strings of each DATASCR block (trampoline smoke test)
"""
import re, glob, json, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import scr, lint
from gdi import Gdi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC, OUT, WORK = os.path.join(ROOT, 'rom', 'jp'), os.path.join(ROOT, 'build'), os.path.join(ROOT, 'work', 'jp')


def translations():
    tr = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'text', 'batch', 'b*.json'))):
        if os.environ.get('TR_ONLY') and not re.fullmatch(os.environ['TR_ONLY'], os.path.basename(f)[:3]):
            continue                                  # debugging aid: build with some batches only
        ef = os.path.join(ROOT, 'text', 'en', os.path.basename(f))
        if not os.path.exists(ef):
            continue
        en = json.load(open(ef))
        for b in json.load(open(f)):
            t = en.get(str(b['n']))
            if isinstance(t, str) and t.strip() and not lint.check_one(b, t):
                tr[b['jp']] = t
    fix = os.path.join(ROOT, 'text', 'fixes.json')   # hand overrides: {jp: en}
    if os.path.exists(fix):
        tr.update(json.load(open(fix)))
    return tr


def render(en):
    """<c> lines are centred in the 40-column box."""
    out = []
    for ln in en.split('\n'):
        if ln.startswith('<c>'):
            ln = ln[3:].strip()
            ln = ' ' * ((40 - lint.cols(ln)) // 2) + ln
        out.append(ln)
    return '\n'.join(out)


# number tables (monster stats per level, item kinds) that sit inside the 32 KB their units' name tables can reach
BLOBS = {'SSCR03': [(0x7ad9, 1000), (0x7ec1, 1000), (0x82a9, 1000)], 'SSCR04': [(0x6f12, 304)]}


def replacements(uid, unit, sites, tr, untranslated):
    """{pos: English} for one unit; Japanese sites without a translation are added to the list."""
    repl = {}
    skip = uid in os.environ.get('TR_SKIP', '').split(',')          # debugging aid: leave these units untranslated
    rd = lint.readings(uid, unit, sites)
    text_at = {s[0]: s[3] for s in sites}
    for pos, kind, pre, text, n in sites:
        if pos in rd:
            text = text_at[rd[pos]]                 # an item's kana reading (sort key) gets the item's name,
        if text in tr and lint.wanted(uid, kind) and not skip and uid + ':' + kind not in os.environ.get('TR_SKIP', ''):
            repl[pos] = render(tr[text])
            if pos in rd:                           # cut so name + reading keep their size: no room to grow
                n0 = next(s[4] for s in sites if s[0] == rd[pos])
                repl[pos] = repl[pos][:max(1, n0 + n - len(scr.enc(repl[pos])) - 2)].rstrip() or repl[pos][:1]
        elif scr.has_jp(text) and lint.wanted(uid, kind) and (len(scr.JP.findall(text)) >= 2 or kind != 'code'):
            untranslated.append((uid, pos, text))
    return repl


def rebuild_container(name, data, exe, tr, stats, test=False):
    us = scr.units(name, data, exe)
    new_units = []
    for uid, s, e in us:
        unit = data[s:e]
        if uid.startswith('SSCRstub'):
            new_units.append(unit); continue
        sites = scr.scan(unit)
        log = []
        repl = replacements(uid, unit, sites, tr, stats['untranslated'])
        if test and name == 'DATASCR':
            # lengthen a few already-English strings so they must take the island path
            k = 0
            for pos, kind, pre, text, n in sites:
                if kind == 'code' and pos not in repl and not scr.has_jp(text) and len(text) > 12 and k < 40:
                    repl[pos] = text + ' ' * 4; k += 1
        nu = scr.rebuild(unit, sites, repl, log, BLOBS.get(uid, ()) if repl else ())
        for pos, mx, t in log:
            stats['raw_overflow'].append((uid, pos, mx, t))
        stats['moved'] += len(nu) - len(unit)
        new_units.append(nu)
    if name == 'SSCR':
        out = bytearray(data[:0x2e0])
        offs = {}
        for (uid, s, e), nu in zip(us, new_units):
            offs[s] = len(out)
            out += nu + b'\x00' * (-len(nu) % 16)
        for o in range(0, 0x2e0, 8):
            i, off = struct.unpack_from('<iI', out, o)
            struct.pack_into('<I', out, o + 4, offs[off])
        return bytes(out), exe
    out, exe = bytearray(), bytearray(exe)
    for k, nu in enumerate(new_units):
        typ = exe[scr.DATASCR_INDEX + k * 8 + 7]
        struct.pack_into('<II', exe, scr.DATASCR_INDEX + k * 8, len(out), len(nu) | typ << 24)
        out += nu + b'\x00' * (-len(nu) % 0x800)
    return bytes(out), bytes(exe)


def put_file(g, name, data, lba=None, cap=None):
    """Write a file's sectors (at its own extent, or at lba) and update its directory record."""
    olba, osize, rec = g.files[name]
    lba = olba if lba is None else lba
    cap = (osize + 2047) // 2048 if cap is None else cap
    assert (len(data) + 2047) // 2048 <= cap, '%s: %d bytes does not fit %d sectors' % (name, len(data), cap)
    g.write_at(lba, data)
    sec, o = divmod(rec, 2048)
    d = bytearray(g.sectors(sec, 1))
    d[o + 2:o + 10] = struct.pack('<I', lba) + struct.pack('>I', lba)
    d[o + 10:o + 18] = struct.pack('<I', len(data)) + struct.pack('>I', len(data))
    g.write_at(sec, d)
    g.files[name] = (lba, len(data), rec)


def point(g, name, lba, size):
    """Repoint a directory record at another extent."""
    rec = g.files[name][2]
    sec, o = divmod(rec, 2048)
    d = bytearray(g.sectors(sec, 1))
    d[o + 2:o + 10] = struct.pack('<I', lba) + struct.pack('>I', lba)
    d[o + 10:o + 18] = struct.pack('<I', size) + struct.pack('>I', size)
    g.write_at(sec, d)
    g.files[name] = (lba, size, rec)


def main():
    test = '--test' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(SRC):
        dst = os.path.join(OUT, f)
        if os.path.exists(dst):
            os.remove(dst)
        subprocess.run(['cp', '-c', os.path.join(SRC, f), dst], check=True)   # APFS clone: instant
    g = Gdi(os.path.join(OUT, 'disc.gdi'))
    exe = g.read('1NOSDC.BIN')
    tr = translations()
    stats = {'untranslated': [], 'raw_overflow': [], 'moved': 0}
    sscr, exe = rebuild_container('SSCR', g.read('SSCR.BIN'), exe, tr, stats)
    dscr, exe = rebuild_container('DATASCR', g.read('DATASCR.BIN'), exe, tr, stats, test)
    extra = os.path.join(ROOT, 'tools', 'patch_exe.py')
    if os.path.exists(extra):
        import patch_exe
        exe = patch_exe.apply(exe)
    # extents: the grown script files take the place of the two largest Dream Passport browser fonts (its online
    # service is gone); those two directory entries are pointed at the 20-point font so the files still open
    spare = {n: g.files['DPFONT/' + n] for n in ('S20RM04P.DAT', 'S24RM04P.DAT', 'S26RM04P.DAT')}
    ss, ds = g.files['SSCR.BIN'][1], g.files['DATASCR.BIN'][1]
    for name, data, font in (('SSCR.BIN', sscr, 'S26RM04P.DAT'), ('DATASCR.BIN', dscr, 'S24RM04P.DAT')):
        lba, size, rec = spare[font]
        put_file(g, name, data, lba=lba, cap=(size + 2047) // 2048)
        point(g, 'DPFONT/' + font, spare['S20RM04P.DAT'][0], spare['S20RM04P.DAT'][1])
    put_file(g, '1NOSDC.BIN', exe)
    import gfx_build
    gfx_build.apply(g, put_file)
    json.dump(stats, open(os.path.join(ROOT, 'work', 'build_stats.json'), 'w'), ensure_ascii=False, indent=1)
    print('translations %d | untranslated sites %d | raw overflow %d | bytes moved to tails %d' % (
        len(tr), len(stats['untranslated']), len(stats['raw_overflow']), stats['moved']))
    print('SSCR %d -> %d   DATASCR %d -> %d' % (ss, len(sscr), ds, len(dscr)))


if __name__ == '__main__':
    main()
