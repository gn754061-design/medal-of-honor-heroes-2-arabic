import struct, os
from PIL import Image

mfn_path = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/fonts/futurastd_13.mfn'
with open(mfn_path, 'rb') as f:
    d = f.read()

fsize, ver, nglyphs = struct.unpack_from('<IHH', d, 4)
glyph_off, kern_off, shp_off = struct.unpack_from('<III', d, 0x14)

# Inspect shape block header and tail (palette)
shp_type = d[shp_off]
shp_next = int.from_bytes(d[shp_off+1:shp_off+4], 'little')
w, h = struct.unpack_from('<HH', d, shp_off+4)
print(f'shp_off={shp_off:#x} type={shp_type:#x} next={shp_next:#x} w={w} h={h}')
pal_off = shp_off + shp_next
print(f'pal_off={pal_off:#x}, remaining={len(d) - pal_off} bytes')
for off in range(pal_off, len(d), 16):
    chunk = d[off:off+16]
    print(f'  {off:04x}: ' + ' '.join(f'{b:02x}' for b in chunk))

# Data starts at shp_off + 0x10 or shp_off + 0x30?
# Look at 0xDD0: 5c 01 00 00 | b0 2c 00 00 | 30 00 00 00 | 80 2c 00 00
# 0x30 = header size? Wait: 0xDF0 + 0x30 = 0xE20, and 0x2C80 = 256*89/2!
# 0xE20 + 0x2C80 = 0x3AA0 == pal_off!!
tex_start = shp_off + 0x30
tex_data = d[tex_start:tex_start + (w * h // 2)]
print(f'tex_start={tex_start:#x}, tex_len={len(tex_data)}, expected={w*h//2}')

# Test both linear 4bpp and PSP swizzled 4bpp (16 bytes wide x 8 rows blocks)
def unswizzle_psp(data, row_bytes, height):
    out = bytearray(len(data))
    row_blocks = row_bytes // 16
    h_blocks = height // 8
    idx = 0
    for by in range(h_blocks):
        for bx in range(row_blocks):
            for y in range(8):
                dst_off = (by * 8 + y) * row_bytes + bx * 16
                if dst_off + 16 <= len(out) and idx + 16 <= len(data):
                    out[dst_off:dst_off+16] = data[idx:idx+16]
                idx += 16
    return bytes(out)

# Render linear
img_lin = Image.new('L', (w, h))
px_lin = img_lin.load()
for y in range(h):
    for x in range(0, w, 2):
        b = tex_data[(y * w + x) // 2]
        px_lin[x, y] = (b & 0x0F) * 17
        px_lin[x+1, y] = ((b >> 4) & 0x0F) * 17
img_lin.save('D:/moh_ar/futurastd_13_linear.png')

# Render PSP swizzled (height padded to multiple of 8? h=89 -> 96? wait 256*89/2 = 11392 exact, not padded to 96!)
# Let's still test unswizzle on full 8-row blocks
unsw = unswizzle_psp(tex_data, w // 2, h)
img_sw = Image.new('L', (w, h))
px_sw = img_sw.load()
for y in range(h):
    for x in range(0, w, 2):
        b = unsw[(y * w + x) // 2]
        px_sw[x, y] = (b & 0x0F) * 17
        px_sw[x+1, y] = ((b >> 4) & 0x0F) * 17
img_sw.save('D:/moh_ar/futurastd_13_swizzled.png')
print('Saved linear and swizzled PNGs!')
