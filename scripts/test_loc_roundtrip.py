import struct, hashlib, os, glob

def parse_loc(data):
    assert data[0:4] == b'LOCH'
    hdr_size, unk1, count_lang, locl_off = struct.unpack_from('<IIII', data, 4)
    assert data[locl_off:locl_off+4] == b'LOCL'
    locl_size, locl_unk, num_str = struct.unpack_from('<III', data, locl_off+4)
    offsets = list(struct.unpack_from(f'<{num_str}I', data, locl_off+16))
    strings = []
    for o in offsets:
        abs_o = locl_off + o
        end = abs_o
        while end + 1 < len(data) and (data[end] != 0 or data[end+1] != 0):
            end += 2
        strings.append(data[abs_o:end].decode('utf-16le'))
    return {
        'hdr_size': hdr_size, 'unk1': unk1, 'count_lang': count_lang, 'locl_off': locl_off,
        'locl_size': locl_size, 'locl_unk': locl_unk, 'num_str': num_str,
        'offsets': offsets, 'strings': strings,
        'tail_start': locl_off + offsets[-1] + (len(strings[-1]) + 1) * 2
    }

def build_loc(parsed, new_strings):
    assert len(new_strings) == parsed['num_str']
    locl_off = parsed['locl_off']
    # Header of LOCL: 16 bytes + num_str * 4 bytes
    table_end = 16 + parsed['num_str'] * 4
    # Check if original had padding between table_end and first offset
    first_off = parsed['offsets'][0]
    pad_before = b'\x00' * (first_off - table_end)
    
    # Deduplicate? Let's check if original deduplicates strings!
    buf = bytearray()
    new_offsets = []
    # Check if original offsets are strictly increasing or share offsets
    for s in new_strings:
        new_offsets.append(first_off + len(buf))
        if s == '':
            buf.extend(b'\x00\x00')
        else:
            buf.extend(s.encode('utf-16le') + b'\x00\x00\x00\x00')
    
    # Pad to 4-byte alignment (or original tail)
    while (first_off + len(buf)) % 4 != 0:
        buf.extend(b'\x00')
    
    locl_body = bytearray()
    locl_size = first_off + len(buf)
    locl_body.extend(b'LOCL')
    locl_body.extend(struct.pack('<III', locl_size, parsed['locl_unk'], parsed['num_str']))
    for o in new_offsets:
        locl_body.extend(struct.pack('<I', o))
    locl_body.extend(pad_before)
    locl_body.extend(buf)
    
    out = bytearray()
    out.extend(b'LOCH')
    out.extend(struct.pack('<IIII', parsed['hdr_size'], parsed['unk1'], parsed['count_lang'], locl_off))
    out.extend(locl_body)
    return bytes(out)

for p in [
    'D:/game_build/recon/extracted/PSP_GAME/USRDIR/locale/eng_us.loc',
    'D:/game_build/recon/extracted/PSP_GAME/USRDIR/netcore/locale/ENG_US.loc',
]:
    with open(p, 'rb') as f:
        orig = f.read()
    parsed = parse_loc(orig)
    rebuilt = build_loc(parsed, parsed['strings'])
    non_empty = sum(1 for s in parsed['strings'] if s.strip())
    unique_offs = len(set(parsed['offsets']))
    print(f"{os.path.basename(p)}: total={parsed['num_str']} non_empty={non_empty} unique_offs={unique_offs}")
    print(f"  orig_len={len(orig)} rebuilt_len={len(rebuilt)} tail_bytes={len(orig)-parsed['tail_start']}")
    print(f"  BYTE-IDENTICAL ROUNDTRIP: {orig == rebuilt}")
    if orig != rebuilt:
        # find first diff
        for i in range(min(len(orig), len(rebuilt))):
            if orig[i] != rebuilt[i]:
                print(f"  first diff at {i:#x}: orig={orig[i:i+16].hex()} rebuilt={rebuilt[i:i+16].hex()}")
                break
