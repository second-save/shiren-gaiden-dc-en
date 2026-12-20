"""SH-4 disassembly of the game executable: dis.py FILE_OFFSET [COUNT]   (load address 0x8c010000)"""
import struct, sys
from capstone import Cs, CS_ARCH_SH, CS_MODE_SH4, CS_MODE_LITTLE_ENDIAN
BASE = 0x8c010000
exe = open(sys.argv[3] if len(sys.argv) > 3 else 'work/jp/1NOSDC.BIN', 'rb').read()
off, cnt = int(sys.argv[1], 16), int(sys.argv[2]) if len(sys.argv) > 2 else 40
md = Cs(CS_ARCH_SH, CS_MODE_SH4 | CS_MODE_LITTLE_ENDIAN)
for k in range(cnt):
    o = off + 2 * k
    w = exe[o:o + 2]
    ins = next(md.disasm(w, BASE + o), None)
    txt = '%s %s' % (ins.mnemonic, ins.op_str) if ins else '.word'
    note = ''
    if ins and ins.mnemonic in ('mov.l', 'mov.w', 'mova') and 'pc' in ins.op_str:
        d = (struct.unpack('<H', w)[0] & 0xff)
        if ins.mnemonic == 'mov.w':
            a = o + 4 + d * 2; note = '  ; =%#x' % struct.unpack_from('<H', exe, a)[0]
        else:
            a = (o & ~3) + 4 + d * 4; note = '  ; =%#x' % struct.unpack_from('<I', exe, a)[0]
    print('%06x  %s  %-28s%s' % (o, w.hex(), txt, note))
