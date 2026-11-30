#!/usr/bin/env python3
"""
Spec-compliant BPS (Beat Patch System v1) creator, applier, and verifier.
100% compatible with FLIPS, RomPatcher.js, and byuu's official BPS specification.
"""
import sys, zlib, struct

def encode_number(data: int) -> bytes:
    out = bytearray()
    while True:
        x = data & 0x7F
        data >>= 7
        if data == 0:
            out.append(0x80 | x)
            break
        out.append(x)
        data -= 1
    return bytes(out)

def decode_number(buf: bytes, pos: int):
    data = 0
    shift = 1
    while True:
        x = buf[pos]
        pos += 1
        data += (x & 0x7F) * shift
        if x & 0x80:
            break
        shift <<= 7
        data += shift
    return data, pos

def create_bps_inplace(source_path: str, target_path: str, patch_path: str, metadata: bytes = b''):
    """Create a real FLIPS-compatible BPS1 patch for same-size or differing files using SourceRead & TargetRead."""
    with open(source_path, 'rb') as f:
        src = f.read()
    with open(target_path, 'rb') as f:
        tgt = f.read()
    
    n_src = len(src)
    n_tgt = len(tgt)
    assert n_src == n_tgt, "Expected same-size ISO for fast in-place BPS builder"
    
    out = bytearray()
    out.extend(b'BPS1')
    out.extend(encode_number(n_src))
    out.extend(encode_number(n_tgt))
    out.extend(encode_number(len(metadata)))
    out.extend(metadata)
    
    # Scan in 64KB blocks for speed, then narrow down byte-by-byte where blocks differ
    i = 0
    BLOCK = 65536
    # Collect diff spans (start, end)
    spans = []
    while i < n_src:
        end_blk = min(i + BLOCK, n_src)
        if src[i:end_blk] == tgt[i:end_blk]:
            i = end_blk
            continue
        # Byte scan inside differing block
        j = i
        while j < end_blk:
            if src[j] != tgt[j]:
                s = j
                while j < end_blk and src[j] != tgt[j]:
                    j += 1
                # Merge with previous span if gap <= 16 bytes (saves command overhead)
                if spans and s - spans[-1][1] <= 16:
                    spans[-1] = (spans[-1][0], j)
                else:
                    spans.append((s, j))
            else:
                j += 1
        i = end_blk
    
    # Emit SourceRead (action=0) and TargetRead (action=1) commands
    cursor = 0
    for s, e in spans:
        if s > cursor:
            length = s - cursor
            # SourceRead: ((length - 1) << 2) | 0
            out.extend(encode_number(((length - 1) << 2) | 0))
        length = e - s
        # TargetRead: ((length - 1) << 2) | 1
        out.extend(encode_number(((length - 1) << 2) | 1))
        out.extend(tgt[s:e])
        cursor = e
    if cursor < n_tgt:
        length = n_tgt - cursor
        out.extend(encode_number(((length - 1) << 2) | 0))
    
    # Three official BPS CRC32 checksums: source, target, patch-so-far
    src_crc = zlib.crc32(src) & 0xFFFFFFFF
    tgt_crc = zlib.crc32(tgt) & 0xFFFFFFFF
    out.extend(struct.pack('<II', src_crc, tgt_crc))
    patch_crc = zlib.crc32(out) & 0xFFFFFFFF
    out.extend(struct.pack('<I', patch_crc))
    
    with open(patch_path, 'wb') as f:
        f.write(out)
    print(f'Created standard BPS1 patch: {patch_path} ({len(out):,} bytes, {len(spans)} diff spans)')
    print(f'  Source CRC32: {src_crc:08X} | Target CRC32: {tgt_crc:08X} | Patch CRC32: {patch_crc:08X}')

def apply_bps(patch_path: str, source_path: str, output_path: str):
    with open(patch_path, 'rb') as f:
        patch = f.read()
    if len(patch) < 16 or patch[:4] != b'BPS1':
        raise ValueError('Not a valid BPS1 patch')
    expected_patch_crc = struct.unpack_from('<I', patch, len(patch) - 4)[0]
    actual_patch_crc = zlib.crc32(patch[:-4]) & 0xFFFFFFFF
    if expected_patch_crc != actual_patch_crc:
        raise ValueError(f'Patch CRC32 mismatch: expected {expected_patch_crc:08X}, got {actual_patch_crc:08X}')
    src_crc_exp, tgt_crc_exp = struct.unpack_from('<II', patch, len(patch) - 12)
    
    with open(source_path, 'rb') as f:
        src = f.read()
    src_crc_act = zlib.crc32(src) & 0xFFFFFFFF
    if src_crc_act != src_crc_exp:
        raise ValueError(f'Source ROM CRC32 mismatch: expected {src_crc_exp:08X}, got {src_crc_act:08X}')
    
    pos = 4
    src_size, pos = decode_number(patch, pos)
    tgt_size, pos = decode_number(patch, pos)
    meta_size, pos = decode_number(patch, pos)
    pos += meta_size
    if len(src) != src_size:
        raise ValueError(f'Source size mismatch: expected {src_size}, got {len(src)}')
    
    tgt = bytearray(tgt_size)
    out_off = 0
    src_rel = 0
    tgt_rel = 0
    end_cmds = len(patch) - 12
    while pos < end_cmds:
        data, pos = decode_number(patch, pos)
        action = data & 3
        length = (data >> 2) + 1
        if action == 0: # SourceRead
            tgt[out_off:out_off+length] = src[out_off:out_off+length]
            out_off += length
        elif action == 1: # TargetRead
            tgt[out_off:out_off+length] = patch[pos:pos+length]
            pos += length
            out_off += length
        elif action == 2: # SourceCopy
            d, pos = decode_number(patch, pos)
            src_rel += (-1 if (d & 1) else 1) * (d >> 1)
            tgt[out_off:out_off+length] = src[src_rel:src_rel+length]
            src_rel += length
            out_off += length
        elif action == 3: # TargetCopy
            d, pos = decode_number(patch, pos)
            tgt_rel += (-1 if (d & 1) else 1) * (d >> 1)
            for _ in range(length):
                tgt[out_off] = tgt[tgt_rel]
                out_off += 1
                tgt_rel += 1
    
    tgt_crc_act = zlib.crc32(tgt) & 0xFFFFFFFF
    if tgt_crc_act != tgt_crc_exp:
        raise ValueError(f'Target CRC32 mismatch: expected {tgt_crc_exp:08X}, got {tgt_crc_act:08X}')
    with open(output_path, 'wb') as f:
        f.write(tgt)
    print(f'Applied & verified BPS1 patch cleanly -> {output_path} (Target CRC32 {tgt_crc_act:08X} OK)')

if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'create':
        create_bps_inplace(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) == 5 and sys.argv[1] == 'apply':
        apply_bps(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print('Usage: real_bps.py create <src> <tgt> <patch.bps> | apply <patch.bps> <src> <out>')
