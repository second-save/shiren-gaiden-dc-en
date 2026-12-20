"""Sofdec (.SFD = MPEG-1 program stream, 2048-byte packs) video patching without remuxing.

Only the GOPs whose frames change are re-encoded, each to exactly the byte size of the GOP it replaces
(zero stuffing), so every pack keeps its place and the audio interleave/buffering is untouched.
Re-encoded GOPs keep the original's two B pictures between anchors: the game's player drops B pictures to keep up, and
a stretch with none (v0.9) played in slow motion. The video PES timestamps inside them are rewritten.

  patch(src, dst, edit)   edit(n, frame HxWx3 uint8 array) -> new array, or None when frame n is unchanged
"""
import re, subprocess
import numpy as np

W, H, TICK = 480, 336, 3000   # 30 fps in 90 kHz units


def video_slots(d):
    """[(payload_off, payload_len, ts_off, ts_len)] of every video PES packet (MPEG-1 packet header)."""
    out, i = [], 0
    while i < len(d) - 6:
        if d[i:i + 3] != b'\0\0\1':
            i += 1; continue
        sid = d[i + 3]
        if sid == 0xba:
            i += 12; continue
        if sid < 0xbb:
            i += 1; continue
        ln = int.from_bytes(d[i + 4:i + 6], 'big')
        if sid == 0xe0:
            p = i + 6
            while d[p] == 0xff:
                p += 1
            if d[p] & 0xc0 == 0x40:
                p += 2
            tl = 5 if d[p] & 0xf0 == 0x20 else 10 if d[p] & 0xf0 == 0x30 else 1
            out.append((p + tl, i + 6 + ln - p - tl, p, tl))
        i += 6 + ln
    return out


def gops(es):
    """[(byte_start, byte_end, first_display_index, n_pictures)] and the picture list [(pos, display_index)]."""
    marks = [(m.start(), es[m.start() + 3]) for m in re.finditer(rb'\x00\x00\x01[\x00\xb3\xb8]', es)]
    starts, pics, cur = [], [], None
    for k, (pos, code) in enumerate(marks):
        if code == 0xb3 or (code == 0xb8 and not (k and marks[k - 1][1] == 0xb3)):
            cur = [pos, 0, len(pics)]                 # start, n pictures, pictures coded before this GOP
            starts.append(cur)
        elif code == 0:
            # every earlier GOP displays first (an open GOP's leading Bs follow the previous GOP's last P)
            pics.append((pos, cur[2] + (es[pos + 4] << 2 | es[pos + 5] >> 6)))
            cur[1] += 1
    out = []
    for k, (pos, n, cum) in enumerate(starts):
        out.append((pos, starts[k + 1][0] if k + 1 < len(starts) else len(es), cum, n))
    return out, pics


def frames(path):
    # passthrough: one output frame per coded picture, whatever the timestamps say
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.wait()


def matrices(hdr):
    """(intra, non_intra) quantiser matrices loaded by a sequence header (None = default), in bitstream order."""
    bits = ''.join(format(x, '08b') for x in hdr[11:11 + 130])
    pos, out = 6, []
    for _ in range(2):
        if bits[pos] == '1':
            out.append([int(bits[pos + 1 + 8 * k:pos + 9 + 8 * k], 2) for k in range(64)])
            pos += 513
        else:
            out.append(None)
            pos += 1
    return out


def encode(raw, q, mats):
    extra = []
    for opt, m in zip(('-intra_matrix', '-inter_matrix'), mats):
        if m:
            extra += [opt, ','.join(map(str, m))]
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '30', '-i', '-',
                        '-c:v', 'mpeg1video', '-q:v', str(q), '-g', '300', '-bf', '2', '-b_strategy', '0', '-sc_threshold', '1000000000'] + extra + ['-f', 'mpeg1video', '-'],
                       input=raw, stdout=subprocess.PIPE, check=True).stdout
    return r[:-4] if r.endswith(b'\0\0\1\xb7') else r


def fit(raw, budget, seq):
    # the stream has one sequence header: later GOPs keep whatever matrices the last header loaded, so ours must load the same
    mats = matrices(seq)
    lo, hi, best = 2, 31, None
    while lo <= hi:                                   # smallest quantiser that fits
        q = (lo + hi) // 2
        e = encode(raw, q, mats)
        if len(e) <= budget:
            best, hi = e, q - 1
        else:
            lo = q + 1
    assert best is not None, 'GOP does not fit %d bytes even at q=31' % budget
    best = bytearray(best)
    assert best[:4] == b'\0\0\1\xb3'
    best[4:11] = seq[4:11]                            # same size/aspect/rate/bitrate fields as the original header
    best[11] = seq[11] & 0xfc | best[11] & 3
    got = matrices(best)
    assert all(g == m for g, m in zip(got, mats) if m) and all(m or not g or len(set(g)) == 1 for g, m in zip(got, mats)), 'matrices differ'
    return bytes(best) + bytes(budget - len(best))


def stamp(v, tag):
    return bytes([tag << 4 | (v >> 30 & 7) << 1 | 1, v >> 22 & 0xff, (v >> 15 & 0x7f) << 1 | 1, v >> 7 & 0xff, (v & 0x7f) << 1 | 1])


def read_stamp(b):
    return (b[0] >> 1 & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def patch(src, dst, edit):
    d = bytearray(open(src, 'rb').read())
    slots = video_slots(d)
    es = bytearray(b''.join(d[o:o + n] for o, n, _, _ in slots))
    gl, pics = gops(bytes(es))
    seq = bytes(es[:160])
    assert seq[:4] == b'\0\0\1\xb3'
    # timestamp convention check on the original: PTS of a packet = first picture starting in it
    first = next(s for s in slots if s[3] > 1)
    pts0 = read_stamp(d[first[2]:first[2] + 5]) - pics[0][1] * TICK
    import bisect
    ppos = [p for p, _ in pics]
    def first_pic(a, b):
        k = bisect.bisect_left(ppos, a)
        return pics[k][1] if k < len(pics) and ppos[k] < b else None
    a = ok = tot = 0
    bounds = []
    for o, n, to, tl in slots:
        bounds.append(a)
        if tl > 1:
            disp = first_pic(a, a + n)
            tot += 1
            ok += disp is not None and read_stamp(d[to:to + 5]) == pts0 + disp * TICK
        a += n
    print('timestamp convention holds for %d/%d stamped packets' % (ok, tot))
    assert ok > tot * 0.98
    # re-encode the dirty GOPs
    dirty, buf, gi, n = [], [], 0, 0
    src_frames = frames(src)
    for gi, (ga, gb, first_disp, cnt) in enumerate(gl):
        chunk, changed = [], False
        for k in range(cnt):
            fr = next(src_frames, None)
            if fr is None:
                break
            new = edit(first_disp + k, fr)
            changed |= new is not None
            chunk.append(fr if new is None else new)
        if changed and len(chunk) == cnt:
            es[ga:gb] = fit(b''.join(c.tobytes() for c in chunk), gb - ga, seq)
            dirty.append((ga, gb, first_disp, bisect.bisect_left(ppos, ga), cnt))
            if len(dirty) % 20 == 0:
                print('  re-encoded %d GOPs (frame %d)' % (len(dirty), first_disp), flush=True)
    # new picture positions inside dirty GOPs, then write payloads + timestamps back
    newpics = {}                                      # position -> (display index, decode index)
    for ga, gb, first_disp, coded, cnt in dirty:
        hits = [ga + m.start() for m in re.finditer(rb'\x00\x00\x01\x00', bytes(es[ga:gb]))]
        refs = [es[q + 4] << 2 | es[q + 5] >> 6 for q in hits]
        kinds = [es[q + 5] >> 3 & 7 for q in hits]    # 1 I, 2 P, 3 B
        assert sorted(refs) == list(range(cnt)) and kinds.count(1) == 1 and kinds.count(3) >= (cnt - 2) // 3, (first_disp, kinds)
        for k, (q, r) in enumerate(zip(hits, refs)):
            newpics[q] = first_disp + r, coded + k
    npos = sorted(newpics)
    dstart = [g[0] for g in dirty]
    for (o, n, to, tl), a in zip(slots, bounds):
        d[o:o + n] = es[a:a + n]
        k = bisect.bisect_right(dstart, a + n - 1) - 1
        if tl > 1 and k >= 0 and (dirty[k][1] > a):          # packet overlaps a re-encoded GOP
            j = bisect.bisect_left(npos, a)
            if j < len(npos) and npos[j] < a + n:
                pts, dts = (pts0 + x * TICK for x in newpics[npos[j]])
                d[to:to + tl] = stamp(pts, 2) if tl == 5 else stamp(pts, 3) + stamp(dts, 1)      # as the original does
            elif first_pic(a, a + n) is None or dirty[k][0] <= a:
                # no picture starts here any more; stuffing must come before the STD buffer field
                std = bytes(d[to - 2:to]) if d[to - 2] & 0xc0 == 0x40 else b''
                d[to - len(std):to + tl] = b'\xff' * (tl - 1) + std + b'\x0f'
    open(dst, 'wb').write(d)
    print('re-encoded %d of %d GOPs -> %s' % (len(dirty), len(gl), dst))
