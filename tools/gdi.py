"""GD-ROM (GDI, 2352-byte mode-1 tracks) high-density area: list / extract / patch files in place.

usage: gdi.py list DISC.gdi | extract DISC.gdi OUTDIR
Library: Gdi(path).files -> {name: (lba, size)}, read(name), write_at(lba, data) (regenerates EDC/ECC).
"""
import os, struct, sys

SEC = 2352


def _edc_table():
    t = []
    for i in range(256):
        e = i
        for _ in range(8):
            e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
        t.append(e)
    return t


EDC = _edc_table()
ECC_F = [(i << 1) ^ (0x11D if i & 0x80 else 0) for i in range(256)]
ECC_B = [0] * 256
for _i in range(256):
    ECC_B[_i ^ ECC_F[_i]] = _i


def _ecc_block(sector, major, minor, mult, inc, dest):
    size = major * minor
    for maj in range(major):
        idx = (maj >> 1) * mult + (maj & 1)
        a = b = 0
        for _ in range(minor):
            t = sector[12 + idx]
            idx += inc
            if idx >= size:
                idx -= size
            a ^= t
            b ^= t
            a = ECC_F[a]
        a = ECC_B[ECC_F[a] ^ b]
        sector[dest + maj] = a
        sector[dest + maj + major] = a ^ b


def mode1_sector(lba, data):
    """Build a full 2352-byte mode-1 sector for absolute LBA (150 pregap added here)."""
    s = bytearray(SEC)
    s[0:12] = b"\x00" + b"\xff" * 10 + b"\x00"
    m, r = divmod(lba + 150, 75 * 60)
    sec, fr = divmod(r, 75)
    bcd = lambda v: (v // 10) << 4 | v % 10
    s[12:16] = bytes([bcd(m), bcd(sec), bcd(fr), 1])
    s[16:16 + 2048] = data
    e = 0
    for b in s[0:2064]:
        e = (e >> 8) ^ EDC[(e ^ b) & 0xFF]
    s[2064:2068] = struct.pack("<I", e)
    _ecc_block(s, 86, 24, 2, 86, 0x81C)
    _ecc_block(s, 52, 43, 86, 88, 0x81C + 172)
    return bytes(s)


class Gdi:
    def __init__(self, path):
        self.dir = os.path.dirname(os.path.abspath(path))
        self.tracks = []  # (lba, filename, nsectors)
        for line in open(path).read().split("\n")[1:]:
            p = line.split()
            if len(p) >= 6 and p[2] == "4" and int(p[1]) >= 45000:
                fn = os.path.join(self.dir, p[4])
                self.tracks.append((int(p[1]), fn, os.path.getsize(fn) // SEC))
        self.files = {}
        pvd = self.sectors(45016, 1)
        assert pvd[1:6] == b"CD001", "no PVD"
        lba, size = struct.unpack_from("<I4xI", pvd, 156 + 2)
        self._walk(lba, size, "")

    def _track(self, lba):
        for start, fn, n in self.tracks:
            if start <= lba < start + n:
                return start, fn
        raise ValueError("lba %d outside data tracks" % lba)

    def sectors(self, lba, n):
        out = bytearray()
        start, fn = self._track(lba)
        with open(fn, "rb") as f:
            f.seek((lba - start) * SEC)
            raw = f.read(n * SEC)
        for i in range(n):
            out += raw[i * SEC + 16:i * SEC + 16 + 2048]
        return bytes(out)

    def _walk(self, lba, size, prefix):
        d = self.sectors(lba, (size + 2047) // 2048)
        o = 0
        while o < size:
            n = d[o]
            if n == 0:
                o = (o // 2048 + 1) * 2048
                continue
            flba, fsize = struct.unpack_from("<I4xI", d, o + 2)
            flags = d[o + 25]
            name = d[o + 33:o + 33 + d[o + 32]]
            if name not in (b"\x00", b"\x01"):
                name = name.decode("ascii").split(";")[0]
                if flags & 2:
                    self._walk(flba, fsize, prefix + name + "/")
                else:
                    self.files[prefix + name] = (flba, fsize, lba * 2048 + o)
            o += n

    def read(self, name):
        lba, size, _ = self.files[name]
        return self.sectors(lba, (size + 2047) // 2048)[:size]

    def write_at(self, lba, data):
        """Overwrite whole sectors starting at lba (data padded to 2048)."""
        data = bytes(data) + b"\x00" * (-len(data) % 2048)
        start, fn = self._track(lba)
        with open(fn, "r+b") as f:
            f.seek((lba - start) * SEC)
            f.write(b"".join(mode1_sector(lba + i, data[i * 2048:(i + 1) * 2048]) for i in range(len(data) // 2048)))


if __name__ == "__main__":
    g = Gdi(sys.argv[2])
    if sys.argv[1] == "list":
        for n, (lba, size, _) in sorted(g.files.items(), key=lambda x: x[1]):
            print("%7d %10d %s" % (lba, size, n))
    else:
        for n in g.files:
            p = os.path.join(sys.argv[3], n)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            try:
                open(p, "wb").write(g.read(n))
            except ValueError as e:       # directory entries that point into the audio tracks
                print("skipped", n, e)
        # self-check: regenerated sector must equal the original raw sector
        start, fn, _ = g.tracks[0]
        raw = open(fn, "rb").read(SEC * 17)[SEC * 16:]
        assert mode1_sector(start + 16, raw[16:2064]) == raw, "EDC/ECC self-check failed"
        print("extracted", len(g.files), "files; EDC/ECC self-check ok")
