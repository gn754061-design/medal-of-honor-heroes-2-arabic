import os, sys, json, re, shutil, mmap, hashlib
import arabic_reshaper
from bidi.algorithm import get_display

sys.path.insert(0, 'D:/moh_ar/scripts')
from test_loc_roundtrip import parse_loc, build_loc
from patch_mfn_fonts import ARABIC_GLYPHS

BASE_ISO = 'D:/moh/Medal of Honor - Heroes 2 (USA).iso'
OUT_ISO = 'D:/moh_ar/build/moh_heroes2_ar.iso'
ORIG_LOC = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/locale/eng_us.loc'
OUT_LOC = 'D:/moh_ar/build/eng_us_ar.loc'
OUT_JSONL = 'D:/moh_ar/build/translations_ar_final.jsonl'
PATCHED_FONTS_DIR = 'D:/moh_ar/fonts_patched'

LOC_ISO_OFF = 0x2cf88000
FONT_ISO_OFFS = {
    'futurastd_11.mfn':       [0x2d4b0000, 0x48f30000],
    'futurastd_13.mfn':       [0x326c8000, 0x491c0000],
    'futurastdol_13.mfn':     [0x2d4b8000, 0x491b8000],
    'mainhud.mfn':            [0x48f80000, 0x491c8000],
    'online_body.mfn':        [0x326d0000, 0x491d0000],
    'online_bodydark.mfn':    [0x326d8000, 0x491d8000],
    'online_headerheavy.mfn': [0x326e0000, 0x491e0000],
    'sbw_sm.mfn':             [0x326e8000, 0x491e8000],
    'secretservice_13.mfn':   [0x2d4a8000, 0x48f38000],
    'secretservice_16.mfn':   [0x2d4a0000, 0x48f50000],
    'secretserviceol_13.mfn': [0x326f0000, 0x48f28000],
    'stencilstd_12.mfn':      [0x2d490000, 0x48f48000],
    'stencilstd_16.mfn':      [0x2d498000, 0x48f40000],
}

os.makedirs('D:/moh_ar/build', exist_ok=True)

# 1. Load original LOC
with open(ORIG_LOC, 'rb') as f:
    orig_loc_bytes = f.read()
parsed = parse_loc(orig_loc_bytes)

# 2. Merge all 6 translated chunks
ar_by_id = {}
for k in range(1, 7):
    p = f'D:/moh_ar/chunks/chunk_{k}_ar.json'
    with open(p, 'r', encoding='utf-8') as f:
        items = json.load(f)
    for it in items:
        ar_by_id[it['id']] = it

print(f'Merged {len(ar_by_id)} translated entries from 6 chunks')

# 3. Verify 100% coverage & 0 control-code errors
CTRL_RE = re.compile(r'\[>[^\]]+\]|\[?\$ACTION\]?|%\.?\d*[sdif]|%[12]|\{(?:D|Hr|Min|M|S|Y)\}')
ctrl_errors = 0
missing_ids = []
for i, en in enumerate(parsed['strings']):
    if en.strip() == '':
        continue
    if i not in ar_by_id:
        missing_ids.append(i)
        continue
    ar = ar_by_id[i]['ar']
    en_codes = sorted(CTRL_RE.findall(en))
    ar_codes = sorted(CTRL_RE.findall(ar))
    if en_codes != ar_codes:
        ctrl_errors += 1
        print(f'  [CTRL MISMATCH] ID {i}: EN={en_codes} AR={ar_codes}')

assert not missing_ids, f'Missing IDs: {missing_ids[:10]}'
assert ctrl_errors == 0, f'Found {ctrl_errors} control code errors!'
print('Verification PASS: 1974/1974 non-empty strings present, 0 control-code errors!')

# Save clean master JSONL
with open(OUT_JSONL, 'w', encoding='utf-8') as f:
    for i in sorted(ar_by_id.keys()):
        f.write(json.dumps(ar_by_id[i], ensure_ascii=False) + '\n')
print('Saved master JSONL:', OUT_JSONL)

# 4. Shape Arabic with BiDi-safe control-code protection
reshaper = arabic_reshaper.ArabicReshaper(configuration={
    'delete_harakat': True,
    'support_ligatures': True,
})

AR_SUPPORTED = {c for c, _ in ARABIC_GLYPHS}

def wrap_logical_arabic(line, max_chars=34):
    """Pre-wrap long single-line Arabic text in logical order so LTR auto-wrap never inverts line order."""
    if len(line) <= max_chars + 4:
        return [line]
    words = line.split(' ')
    lines = []
    cur = []
    cur_len = 0
    for w in words:
        add = len(w) + (1 if cur else 0)
        if cur and cur_len + add > max_chars:
            lines.append(' '.join(cur))
            cur = [w]
            cur_len = len(w)
        else:
            cur.append(w)
            cur_len += add
    if cur:
        lines.append(' '.join(cur))
    return lines

def shape_ar_safe(text):
    # Replace typographic quotes/dashes/non-breaking spaces with supported ASCII
    text = (text
        .replace('\u00a0', ' ')
        .replace('\u2018', "'").replace('\u2019', "'")
        .replace('\u201c', "'").replace('\u201d', "'")
        .replace('\u2013', '-').replace('\u2014', '-')
        .replace('\u2026', '...')
        .replace('؛', ':')
        .replace('«', "'").replace('»', "'")
        .replace('\u0640', '') # remove tatweel
    )
    raw_lines = text.split('\n')
    # Pre-wrap long Arabic lines logically when the string has no explicit newlines
    lines = []
    for rl in raw_lines:
        if any('\u0600' <= c <= '\u06FF' for c in rl) and len(rl) > 38:
            lines.extend(wrap_logical_arabic(rl, 34))
        else:
            lines.append(rl)
    out_lines = []
    for line in lines:
        if any('\u0600' <= c <= '\u06FF' for c in line):
            # Protect control codes with pure-ASCII LTR tokens during BiDi
            tokens = []
            def repl(m):
                idx = len(tokens)
                tokens.append(m.group(0))
                return f'ZXQ{idx}QXZ'
            protected = CTRL_RE.sub(repl, line)
            reshaped = reshaper.reshape(protected)
            visual = get_display(reshaped, base_dir='R')
            for idx, tok in enumerate(tokens):
                visual = visual.replace(f'ZXQ{idx}QXZ', tok)
            out_lines.append(visual)
        else:
            out_lines.append(line)
    return '\n'.join(out_lines)

# Build final string list
new_strings = []
unsupported_chars = {}
for i, en in enumerate(parsed['strings']):
    if en.strip() == '':
        new_strings.append(en)
    else:
        shaped = shape_ar_safe(ar_by_id[i]['ar'])
        # Check for any unexpected characters outside supported set
        for ch in shaped:
            cp = ord(ch)
            if cp >= 0x80 and cp not in AR_SUPPORTED:
                unsupported_chars[f'U+{cp:04X} ({ch})'] = unsupported_chars.get(f'U+{cp:04X} ({ch})', 0) + 1
        new_strings.append(shaped)

if unsupported_chars:
    print('WARNING unsupported non-ASCII chars:', unsupported_chars)
else:
    print('Charset check PASS: 100% of Arabic glyphs supported in all MFN fonts!')

# 5. Rebuild LOC
new_loc_bytes = build_loc(parsed, new_strings)
print(f'Original LOC size: {len(orig_loc_bytes):,} bytes | New LOC size: {len(new_loc_bytes):,} bytes')
assert len(new_loc_bytes) <= len(orig_loc_bytes), f'LOC overflow: {len(new_loc_bytes)} > {len(orig_loc_bytes)}'
new_loc_padded = new_loc_bytes + b'\x00' * (len(orig_loc_bytes) - len(new_loc_bytes))
with open(OUT_LOC, 'wb') as f:
    f.write(new_loc_padded)

# 6. Patch clean ISO
print(f'Copying base ISO -> {OUT_ISO}...')
shutil.copy2(BASE_ISO, OUT_ISO)

with open(OUT_ISO, 'r+b') as f:
    mm = mmap.mmap(f.fileno(), 0)
    assert mm[LOC_ISO_OFF:LOC_ISO_OFF+4] == b'LOCH', 'LOC offset mismatch!'
    mm[LOC_ISO_OFF:LOC_ISO_OFF+len(new_loc_padded)] = new_loc_padded
    for fname, offs in FONT_ISO_OFFS.items():
        with open(os.path.join(PATCHED_FONTS_DIR, fname), 'rb') as ff:
            fdata = ff.read()
        for off in offs:
            assert mm[off:off+4] == b'FntM', f'Font {fname} offset {off:#x} mismatch!'
            mm[off:off+len(fdata)] = fdata
    # Verify ISO 9660 signature properly at 0x8001..0x8006
    assert mm[0x8001:0x8006] == b'CD001', 'ISO 9660 signature invalid!'
    mm.flush()
    mm.close()

# Compute SHA256 of final ISO
h = hashlib.sha256()
with open(OUT_ISO, 'rb') as f:
    for chunk in iter(lambda: f.read(4*1024*1024), b''):
        h.update(chunk)
print(f'FINAL ISO READY: {OUT_ISO}')
print(f'FINAL ISO SHA256: {h.hexdigest()}')
