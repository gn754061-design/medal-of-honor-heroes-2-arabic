import struct, glob, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Exact 127 Arabic contextual presentation forms + Arabic punctuation
# Categorized into RIGHT-JOINING (final, medial -> xadvance = w) vs NON-RIGHT-JOINING (isolated, initial -> xadvance = w + 1)
ARABIC_GLYPHS = [
    # Arabic punctuation (non-joining)
    (0x060C, False), # ،
    (0x061F, False), # ؟
    # Hamza isolated
    (0xFE80, False), # ﺀ
    # Alef Madda, Alef Hamza Above, Waw Hamza, Alef Hamza Below, Alef (isolated, final)
    (0xFE81, False), (0xFE82, True),   # آ
    (0xFE83, False), (0xFE84, True),   # أ
    (0xFE85, False), (0xFE86, True),   # ؤ
    (0xFE87, False), (0xFE88, True),   # إ
    (0xFE8D, False), (0xFE8E, True),   # ا
    # Yeh Hamza (4 forms)
    (0xFE89, False), (0xFE8A, True), (0xFE8B, False), (0xFE8C, True), # ئ
    # Beh, Teh Marbuta, Teh, Theh
    (0xFE8F, False), (0xFE90, True), (0xFE91, False), (0xFE92, True), # ب
    (0xFE93, False), (0xFE94, True),                                   # ة
    (0xFE95, False), (0xFE96, True), (0xFE97, False), (0xFE98, True), # ت
    (0xFE99, False), (0xFE9A, True), (0xFE9B, False), (0xFE9C, True), # ث
    # Jeem, Hah, Khah
    (0xFE9D, False), (0xFE9E, True), (0xFE9F, False), (0xFEA0, True), # ج
    (0xFEA1, False), (0xFEA2, True), (0xFEA3, False), (0xFEA4, True), # ح
    (0xFEA5, False), (0xFEA6, True), (0xFEA7, False), (0xFEA8, True), # خ
    # Dal, Thal, Reh, Zain (2 forms each)
    (0xFEA9, False), (0xFEAA, True), # د
    (0xFEAB, False), (0xFEAC, True), # ذ
    (0xFEAD, False), (0xFEAE, True), # ر
    (0xFEAF, False), (0xFEB0, True), # ز
    # Seen, Sheen, Sad, Dad, Tah, Zah, Ain, Ghain, Feh, Qaf, Kaf, Lam, Meem, Noon, Heh
    (0xFEB1, False), (0xFEB2, True), (0xFEB3, False), (0xFEB4, True), # س
    (0xFEB5, False), (0xFEB6, True), (0xFEB7, False), (0xFEB8, True), # ش
    (0xFEB9, False), (0xFEBA, True), (0xFEBB, False), (0xFEBC, True), # ص
    (0xFEBD, False), (0xFEBE, True), (0xFEBF, False), (0xFEC0, True), # ض
    (0xFEC1, False), (0xFEC2, True), (0xFEC3, False), (0xFEC4, True), # ط
    (0xFEC5, False), (0xFEC6, True), (0xFEC7, False), (0xFEC8, True), # ظ
    (0xFEC9, False), (0xFECA, True), (0xFECB, False), (0xFECC, True), # ع
    (0xFECD, False), (0xFECE, True), (0xFECF, False), (0xFED0, True), # غ
    (0xFED1, False), (0xFED2, True), (0xFED3, False), (0xFED4, True), # ف
    (0xFED5, False), (0xFED6, True), (0xFED7, False), (0xFED8, True), # ق
    (0xFED9, False), (0xFEDA, True), (0xFEDB, False), (0xFEDC, True), # ك
    (0xFEDD, False), (0xFEDE, True), (0xFEDF, False), (0xFEE0, True), # ل
    (0xFEE1, False), (0xFEE2, True), (0xFEE3, False), (0xFEE4, True), # م
    (0xFEE5, False), (0xFEE6, True), (0xFEE7, False), (0xFEE8, True), # ن
    (0xFEE9, False), (0xFEEA, True), (0xFEEB, False), (0xFEEC, True), # ه
    # Waw, Alef Maksura, Yeh
    (0xFEED, False), (0xFEEE, True),                                   # و
    (0xFEEF, False), (0xFEF0, True),                                   # ى
    (0xFEF1, False), (0xFEF2, True), (0xFEF3, False), (0xFEF4, True), # ي
    # Lam-Alef ligatures (isolated + final)
    (0xFEF5, False), (0xFEF6, True), # لآ
    (0xFEF7, False), (0xFEF8, True), # لأ
    (0xFEF9, False), (0xFEFA, True), # لإ
    (0xFEFB, False), (0xFEFC, True), # لا
]

assert len(ARABIC_GLYPHS) == 127

# Priority-ordered ASCII chars to keep (highest priority first)
KEEP_ASCII_PRIORITY = (
    [0x20]
    + list(range(0x30, 0x3A)) # 0-9
    + list(range(0x41, 0x5B)) # A-Z
    + [ord(c) for c in ['.', ':', '-', '/', '%', '!', '?', '(', ')', ',', "'", '[', ']', '+', '&', '"', ';', '_', '*', '#', '$', '=', '<', '>', '@']]
)

# Rare Arabic forms we can drop ONLY for mainhud.mfn (165 glyphs) if needed
MAINHUD_DROP = {0xFEF6, 0xFEF5, 0xFE86, 0xFE8A, 0xFE8C, 0xFE82} # 6 rare forms

def decode_4bpp(data, w, h):
    grid = [[0]*w for _ in range(h)]
    for y in range(h):
        row = grid[y]
        base = (y * w) // 2
        for x in range(0, w, 2):
            b = data[base + (x >> 1)]
            row[x] = b & 0x0F
            row[x+1] = (b >> 4) & 0x0F
    return grid

def encode_4bpp(grid, w, h):
    out = bytearray((w * h) // 2)
    for y in range(h):
        row = grid[y]
        base = (y * w) // 2
        for x in range(0, w, 2):
            out[base + (x >> 1)] = (row[x] & 0x0F) | ((row[x+1] & 0x0F) << 4)
    return bytes(out)

def analyze_palette(pal_bytes):
    # 16 RGBA entries
    entries = []
    for i in range(16):
        r, g, b, a = pal_bytes[i*4:i*4+4]
        lum = (r*299 + g*587 + b*114) // 1000
        entries.append((i, r, g, b, a, lum))
    # Transparent index: lowest alpha
    bg_idx = min(entries, key=lambda e: e[4])[0]
    # Check if outlined/two-tone (has dark opaque entries AND bright opaque entries)
    dark_entries = [e for e in entries if e[0] != bg_idx and e[5] < 100 and e[4] > 0]
    bright_entries = [e for e in entries if e[0] != bg_idx and e[5] >= 120 and e[4] > 0]
    is_dark_text = (len(dark_entries) >= 3 and len(bright_entries) < 3) # e.g. dark-only font
    if 'bodydark' in getattr(analyze_palette, '_fname', ''):
        ramp = sorted([e for e in entries if e[0] != bg_idx], key=lambda e: e[4])
        return bg_idx, False, [bg_idx] + [e[0] for e in ramp], None
    if is_dark_text:
        # Dark text on transparent/light halo: sort by alpha
        ramp = sorted([e for e in entries if e[0] != bg_idx], key=lambda e: e[4])
        return bg_idx, False, [bg_idx] + [e[0] for e in ramp], None
    if len(dark_entries) >= 3 and len(bright_entries) >= 3:
        # Outlined font (e.g. futurastdol_13, secretserviceol_13, mainhud, online_body)
        outline_ramp = sorted(dark_entries, key=lambda e: e[4])
        fill_ramp = sorted(bright_entries, key=lambda e: e[5] * 256 + e[4])
        return bg_idx, True, [e[0] for e in fill_ramp], [e[0] for e in outline_ramp]
    else:
        # Standard white alpha ramp
        ramp = sorted([e for e in entries if e[0] != bg_idx], key=lambda e: e[4])
        return bg_idx, False, [bg_idx] + [e[0] for e in ramp], None

def render_arabic_glyph(code, font, bg_idx, is_outlined, fill_ramp, outline_ramp, max_h):
    ch = chr(code)
    # Render on a generous canvas with fixed baseline
    canvas_w, canvas_h = 32, 32
    base_y = 6
    img = Image.new('L', (canvas_w, canvas_h), 0)
    draw = ImageDraw.Draw(img)
    draw.text((6, base_y), ch, font=font, fill=255)
    
    # Find tight bounding box
    bbox = img.getbbox()
    if not bbox:
        return 1, 1, [[bg_idx]], 0, 0
    
    x0, y0, x1, y1 = bbox
    if is_outlined:
        # Add 1px outline via MaxFilter(3)
        ol_img = img.filter(ImageFilter.MaxFilter(3))
        obbox = ol_img.getbbox()
        x0, y0, x1, y1 = obbox
    
    # Crop
    gw = x1 - x0
    gh = y1 - y0
    # Clamp height if slightly exceeding max_h
    if gh > max_h:
        # Trim from top/bottom symmetrically
        excess = gh - max_h
        y0 += excess // 2
        y1 = y0 + max_h
        gh = max_h
    
    px = img.load()
    ol_px = ol_img.load() if is_outlined else None
    grid = [[bg_idx]*gw for _ in range(gh)]
    for yy in range(gh):
        for xx in range(gw):
            fg = px[x0 + xx, y0 + yy]
            if is_outlined:
                ol = ol_px[x0 + xx, y0 + yy]
                if fg >= 90:
                    idx_f = min(len(fill_ramp)-1, (fg - 90) * len(fill_ramp) // 166)
                    grid[yy][xx] = fill_ramp[idx_f]
                elif ol >= 40:
                    idx_o = min(len(outline_ramp)-1, (ol - 40) * len(outline_ramp) // 216)
                    grid[yy][xx] = outline_ramp[idx_o]
                else:
                    grid[yy][xx] = bg_idx
            else:
                if fg < 16:
                    grid[yy][xx] = bg_idx
                else:
                    idx_f = min(len(fill_ramp)-1, fg * len(fill_ramp) // 256)
                    grid[yy][xx] = fill_ramp[max(1, idx_f)]
    
    # yoffset relative to fixed base_y so ALL glyphs share the exact same horizontal baseline!
    yoff = y0 - base_y
    return gw, gh, grid, 0, yoff

def pack_glyphs(glyph_items, atlas_w, atlas_h, bg_idx):
    # Shelf packing sorted by height descending for tight fit
    ordered = sorted(glyph_items, key=lambda g: (-g['gh'], -g['gw']))
    atlas = [[bg_idx]*atlas_w for _ in range(atlas_h)]
    cx, cy, shelf_h = 1, 1, 0
    for g in ordered:
        gw, gh = g['gw'], g['gh']
        if gw == 0 or gh == 0:
            g['u'], g['v'] = 0, 0
            continue
        if cx + gw + 1 > atlas_w:
            cx = 1
            cy += shelf_h + 1
            shelf_h = 0
        if cy + gh + 1 > atlas_h:
            return None # Does not fit!
        g['u'] = cx
        g['v'] = cy
        # Blit pixels
        pix = g['pixels']
        for yy in range(gh):
            atlas[cy + yy][cx:cx + gw] = pix[yy]
        cx += gw + 1
        if gh > shelf_h:
            shelf_h = gh
    return atlas

def patch_mfn(in_path, out_path, preview_path=None):
    with open(in_path, 'rb') as f:
        d = bytearray(f.read())
    name = os.path.basename(in_path)
    fsize, ver, nglyphs = struct.unpack_from('<IHH', d, 4)
    go, ko, so = struct.unpack_from('<III', d, 0x14)
    shp_next = int.from_bytes(d[so+1:so+4], 'little')
    atlas_w, atlas_h = struct.unpack_from('<HH', d, so+4)
    tex_start = so + 0x10
    tex_len = (atlas_w * atlas_h) // 2
    pal_off = so + shp_next + 0x10
    analyze_palette._fname = name.lower()
    bg_idx, is_outlined, fill_ramp, outline_ramp = analyze_palette(d[pal_off:pal_off+64])
    orig_grid = decode_4bpp(d[tex_start:tex_start+tex_len], atlas_w, atlas_h)
    
    # Parse existing glyphs
    orig_glyphs = {}
    for i in range(nglyphs):
        off = go + i * 16
        code, gw, gh, u, v, b8, xoff, yoff, b11, b12, b13, xadv, b15 = struct.unpack_from('<HBBHHBbbBBBBb', d, off)
        pix = [orig_grid[v + yy][u:u + gw] for yy in range(gh)] if (gw > 0 and gh > 0) else []
        orig_glyphs[code] = {
            'code': code, 'gw': gw, 'gh': gh, 'u': u, 'v': v,
            'b8': b8, 'xoff': xoff, 'yoff': yoff, 'xadv': xadv, 'pixels': pix
        }
    
    # Measure native 'A' height & yoff to size Arabic proportionally
    a_g = orig_glyphs.get(0x41)
    cap_h = a_g['gh'] if a_g else 10
    a_yoff = a_g['yoff'] if a_g else 0
    
    # Choose Arabic glyph list
    ar_list = [x for x in ARABIC_GLYPHS if not (nglyphs < 175 and x[0] in MAINHUD_DROP)]
    num_keep = nglyphs - len(ar_list)
    kept_codes = []
    for c in KEEP_ASCII_PRIORITY:
        if c in orig_glyphs and len(kept_codes) < num_keep:
            kept_codes.append(c)
    # Fill any leftover slots with other orig glyphs if needed
    for c in sorted(orig_glyphs.keys()):
        if c not in kept_codes and len(kept_codes) < num_keep:
            kept_codes.append(c)
    
    # Choose TTF font (bold for headers/outlined/stencil/heavy, regular for small/body)
    use_bold = any(k in name.lower() for k in ['ol_', 'heavy', 'stencil', '16', 'hud', 'sbw'])
    ttf_path = 'C:/Windows/Fonts/tahomabd.ttf' if use_bold else 'C:/Windows/Fonts/tahoma.ttf'
    
    # Try descending font sizes until everything packs cleanly into the exact atlas_w x atlas_h!
    start_pt = max(9, cap_h + (1 if not is_outlined else 0))
    packed_atlas = None
    final_items = None
    used_pt = start_pt
    for pt in range(start_pt, 6, -1):
        ttf = ImageFont.truetype(ttf_path, pt)
        # Measure Arabic baseline reference using 'ا' (0xFE8D) so it aligns with 'A'
        _, alef_h, _, _, alef_yoff = render_arabic_glyph(0xFE8D, ttf, bg_idx, is_outlined, fill_ramp, outline_ramp, pt + 6)
        # Align alef top/bottom to 'A' baseline: A bottom is a_yoff + cap_h; alef bottom is alef_yoff + alef_h
        y_shift = (a_yoff + cap_h) - (alef_yoff + alef_h)
        
        items = [dict(orig_glyphs[c]) for c in kept_codes]
        for code, is_right_joining in ar_list:
            gw, gh, pix, xoff, yoff = render_arabic_glyph(code, ttf, bg_idx, is_outlined, fill_ramp, outline_ramp, pt + 6)
            # Seamless cursive VWF advance width (Zero-Expansion Rooyin/Arabic standard):
            # In LTR renderer displaying visual RTL:
            # Right-joining (FINAL, MEDIAL) connects to glyph on its right -> xadv = gw (or gw-1 if outlined)
            # Non-right-joining (ISOLATED, INITIAL) has 1px gap -> xadv = gw + 1 (or gw if outlined)
            if is_outlined:
                xadv = max(1, gw - 2) if is_right_joining else max(1, gw - 1)
            else:
                xadv = max(1, gw - 1) if is_right_joining else gw + 1
            final_yoff = max(-128, min(127, yoff + y_shift))
            items.append({
                'code': code, 'gw': gw, 'gh': gh, 'u': 0, 'v': 0,
                'b8': 0, 'xoff': 0, 'yoff': final_yoff, 'xadv': min(255, xadv), 'pixels': pix
            })
        
        atlas = pack_glyphs(items, atlas_w, atlas_h, bg_idx)
        if atlas is not None:
            packed_atlas = atlas
            final_items = items
            used_pt = pt
            break
    
    if packed_atlas is None:
        raise RuntimeError(f'Failed to pack {name} ({atlas_w}x{atlas_h})!')
    
    # Sort glyph table ascending by Unicode codepoint (required for binary search!)
    final_items.sort(key=lambda g: g['code'])
    assert len(final_items) == nglyphs
    
    # Write sorted glyph table
    for i, g in enumerate(final_items):
        off = go + i * 16
        struct.pack_into('<HBBHHBbbBBBBb', d, off,
            g['code'], g['gw'], g['gh'], g['u'], g['v'],
            g['b8'], g['xoff'], g['yoff'], 0, 0, 0, g['xadv'], 0)
    
    # Zero out kerning count so old Latin kerning never shifts Arabic
    if ko > 0:
        struct.pack_into('<I', d, ko, 0)
    
    # Write encoded 4bpp texture back in place
    enc = encode_4bpp(packed_atlas, atlas_w, atlas_h)
    assert len(enc) == tex_len
    d[tex_start:tex_start+tex_len] = enc
    
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'wb') as f:
        f.write(d)
    
    if preview_path:
        # Render RGBA preview using the real palette!
        im = Image.new('RGBA', (atlas_w, atlas_h), (20, 20, 30, 255))
        p_im = im.load()
        pal = [tuple(d[pal_off+i*4:pal_off+i*4+4]) for i in range(16)]
        for y in range(atlas_h):
            for x in range(atlas_w):
                r, g_c, b, a = pal[packed_atlas[y][x]]
                # Composite over dark bg
                alpha = a / 255.0
                p_im[x, y] = (int(r*alpha + 20*(1-alpha)), int(g_c*alpha + 20*(1-alpha)), int(b*alpha + 30*(1-alpha)), 255)
        im.save(preview_path)
    
    print(f'Patched {name:24s} ({atlas_w}x{atlas_h}) | ng={nglyphs} (kept={len(kept_codes)}, ar={len(ar_list)}) | pt={used_pt} | outlined={is_outlined}')

if __name__ == '__main__':
    in_dir = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/fonts'
    out_dir = 'D:/moh_ar/fonts_patched'
    for p in sorted(glob.glob(os.path.join(in_dir, '*.mfn'))):
        name = os.path.basename(p)
        if name == 'auxgraph.mfn':
            continue
        prev = f'D:/moh_ar/preview_{name}.png' if name in ('futurastd_13.mfn', 'futurastdol_13.mfn', 'stencilstd_16.mfn', 'mainhud.mfn') else None
        patch_mfn(p, os.path.join(out_dir, name), prev)
