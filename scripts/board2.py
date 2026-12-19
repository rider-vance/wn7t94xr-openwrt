#!/usr/bin/env python3
"""ath1xk の board-2.bin を読む・作る。
  一覧: board2.py list <board-2.bin>
  作成: board2.py make <out> <magic(ATH12K)> <name>=<bdf>[,<regdb>] [...]
        （regdb を付けると、同じ名前の REGDB IE（id 1）も入れる）
"""
import struct, sys

def pad4(b): return b + b'\0' * (-len(b) % 4)

def parse(path):
    d = open(path, 'rb').read()
    magic_end = d.index(b'\0') + 1
    magic = d[:magic_end - 1].decode()
    off = magic_end + (-magic_end % 4)
    out = []
    while off + 8 <= len(d):
        ie_id, ie_len = struct.unpack('<II', d[off:off + 8]); off += 8
        body = d[off:off + ie_len]; off += ie_len + (-ie_len % 4)
        if ie_id != 0:
            out.append((ie_id, None, len(body))); continue
        o = 0; names = []; size = 0
        while o + 8 <= len(body):
            sid, slen = struct.unpack('<II', body[o:o + 8]); o += 8
            s = body[o:o + slen]; o += slen + (-slen % 4)
            if sid == 0: names.append(s.decode(errors='replace'))
            elif sid == 1: size = len(s)
        out.append((0, names, size))
    return magic, out

if sys.argv[1] == 'list':
    m, ies = parse(sys.argv[2])
    print('magic', m)
    for ie_id, names, size in ies:
        print(ie_id, size, names)
elif sys.argv[1] == 'make':
    out, magic = sys.argv[2], sys.argv[3]
    blob = pad4(f'QCA-{magic}-BOARD'.encode() + b'\0')
    for spec in sys.argv[4:]:
        name, paths = spec.rsplit('=', 1)
        for ie_id, path in enumerate(paths.split(',')):
            data = open(path, 'rb').read()
            sub = struct.pack('<II', 0, len(name)) + pad4(name.encode())
            sub += struct.pack('<II', 1, len(data)) + pad4(data)
            blob += struct.pack('<II', ie_id, len(sub)) + sub
    open(out, 'wb').write(blob)
    print('wrote', out, len(blob))
