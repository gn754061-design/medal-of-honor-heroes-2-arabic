import struct, glob, os

fonts_dir = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/fonts'
mfn_path = os.path.join(fonts_dir, 'futurastd_13.mfn')

with open(mfn_path, 'rb') as f:
    d = f.read()

print(f'=== {os.path.basename(mfn_path)} ({len(d)} bytes) ===')
magic = d[0:4]
fsize, ver, nglyphs = struct.unpack_from('<IHH', d, 4)
unk_c, unk_e, unk_10, unk_12 = struct.unpack_from('<HHHH', d, 0x0C)
glyph_off, kern_off, shp_off = struct.unpack_from('<III', d, 0x14)
print(f'magic={magic} fsize={fsize:#x} ver={ver:#x} nglyphs={nglyphs}')
print(f'0x0C..0x13: {unk_c} {unk_e} {unk_10:#x} {unk_12:#x}')
print(f'glyph_off={glyph_off:#x} kern_off={kern_off:#x} shp_off={shp_off:#x}')
print(f'glyph_table_size={kern_off - glyph_off} ({(kern_off - glyph_off)/nglyphs} bytes/glyph)')

print('\n--- First 15 glyph entries (16 bytes each) ---')
codes = []
for i in range(nglyphs):
    off = glyph_off + i * 16
    vals = struct.unpack_from('<HHHHBBBBBBBb', d, off)
    # Wait: let's inspect raw bytes & u16/u8 interpretations
    code, u_x, u_y, unk_6 = struct.unpack_from('<HHHH', d, off)
    b8 = list(d[off+8:off+16])
    codes.append(code)
    if i < 20 or (0x41 <= code <= 0x45) or (0x61 <= code <= 0x65) or code >= 0xC0:
        if i < 20 or code in (0x41, 0x42, 0x61, 0x62, 0xC0, 0xFF):
            ch = chr(code) if 32 <= code < 127 else f'U+{code:04X}'
            print(f'  [{i:3d}] code={code:#06x} ({ch:6s}) x={u_x:3d} y={u_y:3d} unk6={unk_6:#06x} b8..15={b8} raw={d[off:off+16].hex()}')

print(f'\nCode range: min={min(codes):#x} max={max(codes):#x}')
print('All codes:', [f'{c:#x}' for c in codes])

print(f'\n--- Bytes around shp_off ({shp_off:#x}) ---')
for off in range(shp_off - 0x20, min(len(d), shp_off + 0x80), 16):
    chunk = d[off:off+16]
    hex_s = ' '.join(f'{b:02x}' for b in chunk)
    asc_s = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
    print(f'  {off:04x}: {hex_s:<48} {asc_s}')

# Check all 14 fonts in fonts/ vs fonts/backend/
print('\n=== All MFN fonts summary ===')
for p in sorted(glob.glob(os.path.join(fonts_dir, '*.mfn'))):
    name = os.path.basename(p)
    bp = os.path.join(fonts_dir, 'backend', name)
    with open(p, 'rb') as f: d1 = f.read()
    same = False
    if os.path.exists(bp):
        with open(bp, 'rb') as f: d2 = f.read()
        same = (d1 == d2)
    _, ver, ng = struct.unpack_from('<IHH', d1, 4)
    go, ko, so = struct.unpack_from('<III', d1, 0x14)
    print(f'  {name:24s} size={len(d1):6d} nglyphs={ng:3d} go={go:#x} ko={ko:#x} so={so:#x} tex_bytes={len(d1)-so:5d} backend_same={same}')
