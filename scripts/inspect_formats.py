import struct, os, glob

orig_loc = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/locale/eng_us.loc'
net_loc = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/netcore/locale/ENG_US.loc'

def inspect_loc(path):
    with open(path, 'rb') as f:
        data = f.read()
    print(f'=== {os.path.basename(path)} ({len(data)} bytes) ===')
    for off in range(0, 128, 16):
        chunk = data[off:off+16]
        hex_s = ' '.join(f'{b:02x}' for b in chunk)
        asc_s = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        print(f'  {off:04x}: {hex_s:<48} {asc_s}')
    # Parse LOCH / LOCL
    magic = data[0:4]
    hdr_size, unk1, count_lang, locl_off = struct.unpack_from('<IIII', data, 4)
    print(f'  LOCH: magic={magic} hdr_size={hdr_size:#x} unk1={unk1} count_lang={count_lang} locl_off={locl_off:#x}')
    locl_magic = data[locl_off:locl_off+4]
    locl_size, locl_unk, num_str = struct.unpack_from('<III', data, locl_off+4)
    print(f'  LOCL at {locl_off:#x}: magic={locl_magic} size={locl_size:#x} ({locl_size}) unk={locl_unk} num_str={num_str}')
    # Print first 10 offsets
    offsets = struct.unpack_from(f'<{min(10, num_str)}I', data, locl_off+16)
    print('  First 10 offsets:', [hex(x) for x in offsets])
    for i, o in enumerate(offsets[:5]):
        abs_o = locl_off + o
        # read utf-16le null-terminated
        end = abs_o
        while end + 1 < len(data) and (data[end] != 0 or data[end+1] != 0):
            end += 2
        s = data[abs_o:end].decode('utf-16le', errors='replace')
        print(f'    str[{i}] @{abs_o:#x} (rel {o:#x}): {repr(s[:60])}')

inspect_loc(orig_loc)
inspect_loc(net_loc)

print('\n=== MFN Font Headers ===')
for mfn in sorted(glob.glob('D:/game_build/recon/extracted/PSP_GAME/USRDIR/fonts/*.mfn'))[:5]:
    with open(mfn, 'rb') as f:
        d = f.read()
    print(f'\n--- {os.path.basename(mfn)} ({len(d)} bytes) ---')
    for off in range(0, 96, 16):
        chunk = d[off:off+16]
        hex_s = ' '.join(f'{b:02x}' for b in chunk)
        asc_s = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        print(f'  {off:04x}: {hex_s:<48} {asc_s}')
