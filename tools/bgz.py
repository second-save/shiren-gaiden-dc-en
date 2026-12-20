"""DATABG.BIN entry compression ("34" + u32 plain size + stream).
Stream: flag bits are taken LSB-first from control bytes, each reloaded as soon as its last bit is used
(the first one sits right after the size). Read a byte b: below 0x80 it is a literal and costs no flag.
Otherwise one flag: 0 = literal, 1 = copy, then a second flag: 0 = short copy (b, y: 12-bit negative offset,
low nibble = length-3), 1 = long copy (b, y = 16-bit negative offset, z = length-4)."""
import struct, sys


def unpack(d):
    assert d[0] == 0x34, hex(d[0])
    n = struct.unpack_from('<I', d, 1)[0]
    pos = 6; ctrl = d[5]; left = 8
    out = bytearray()

    def bit():
        nonlocal ctrl, left, pos
        b = ctrl & 1; ctrl >>= 1; left -= 1
        if not left: ctrl = d[pos]; pos += 1; left = 8
        return b
    while len(out) < n:
        x = d[pos]; pos += 1
        if x < 0x80 or not bit(): out.append(x); continue
        if bit():
            off = 0x10000 - (x << 8 | d[pos]); ln = d[pos + 2 - 1] + 4; pos += 2
        else:
            y = d[pos]; pos += 1
            off = 0x1000 - (x << 4 | y >> 4); ln = (y & 15) + 3
        for _ in range(ln): out.append(out[-off])
    assert len(out) == n, (len(out), n)
    return bytes(out)


def pack(p):
    """Greedy matcher: correct output matters here, not the best ratio."""
    out = bytearray(b'\x34' + struct.pack('<I', len(p)) + b'\0')
    cpos = 5; bits = []          # index of the control byte being filled, flags given so far

    def flag(b):
        nonlocal cpos
        bits.append(b)
        if len(bits) == 8:
            out[cpos] = sum(v << k for k, v in enumerate(bits)); bits.clear()
            cpos = len(out); out.append(0)
    table = {}; i = 0; n = len(p)

    def find(i):
        best = 0; boff = 0
        if i + 3 <= n:
            for j in reversed(table.get(p[i:i + 3], ())[-200:]):
                off = i - j
                if off > 0x8000: break
                k = 3
                while k < 259 and i + k < n and p[j + k] == p[i + k]: k += 1
                if k > best and (k >= 4 or off <= 0x800): best, boff = k, off
                if k == 259: break
        return best, boff

    def index(a, b):
        for k in range(a, b):
            if k + 3 <= n: table.setdefault(p[k:k + 3], []).append(k)
    nxt = None
    while i < n:
        best, boff = nxt or find(i); nxt = None
        if 3 <= best < 259:                 # a longer copy one byte later beats this one
            index(i, i + 1); nxt = find(i + 1)
            if nxt[0] > best + 1: best = 0
        if best >= 4 and (boff > 0x800 or best > 18):
            v = 0x10000 - boff
            out.append(v >> 8); flag(1); flag(1); out += bytes((v & 255, best - 4))
        elif best >= 3:
            best = min(best, 18); v = 0x1000 - boff
            out.append(v >> 4); flag(1); flag(0); out.append((v & 15) << 4 | best - 3)
        else:
            best = 1; out.append(p[i])
            if p[i] >= 0x80: flag(0)
        index(i + (nxt is not None), i + best)
        if best != 1: nxt = None
        i += best
    out[cpos] = sum(v << k for k, v in enumerate(bits))
    return bytes(out)


if __name__ == '__main__':
    sys.path.insert(0, 'tools')
    import arc
    exe = open('work/jp/1NOSDC.BIN', 'rb').read()
    f = open('work/jp/DATABG.BIN', 'rb'); tot = [0, 0]
    for i, t, off, sz in arc.entries(exe):
        if arc.fname(t) != 'DATABG.BIN': continue
        f.seek(off); c = f.read(sz); p = unpack(c); q = pack(p)
        assert unpack(q) == p, i
        tot[0] += sz; tot[1] += len(q)
    print('all entries roundtrip; original %d bytes, repacked %d' % tuple(tot))
