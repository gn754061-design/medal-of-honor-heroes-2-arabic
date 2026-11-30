import os, sys, shutil, struct, glob, mmap
import arabic_reshaper
from bidi.algorithm import get_display

sys.path.insert(0, 'D:/moh_ar/scripts')
from test_loc_roundtrip import parse_loc, build_loc

BASE_ISO = 'D:/moh/Medal of Honor - Heroes 2 (USA).iso'
OUT_ISO = 'D:/moh_ar/moh_heroes2_canary.iso'
ORIG_LOC = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/locale/eng_us.loc'
PATCHED_FONTS_DIR = 'D:/moh_ar/fonts_patched'

# Exact verified ISO offsets from map_iso_assets.py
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

reshaper = arabic_reshaper.ArabicReshaper(configuration={
    'delete_harakat': True,
    'support_ligatures': True,
})

def shape_ar(text):
    lines = text.split('\n')
    out_lines = []
    for line in lines:
        if any('\u0600' <= c <= '\u06FF' for c in line):
            reshaped = reshaper.reshape(line)
            # Use base_dir='R' for Arabic lines
            visual = get_display(reshaped, base_dir='R')
            out_lines.append(visual)
        else:
            out_lines.append(line)
    return '\n'.join(out_lines)

# Canary dictionary of common early/title/menu strings
CANARY_MAP = {
    'Campaign': 'الحملة',
    'CAMPAIGN': 'الحملة',
    'Multiplayer': 'اللعب الجماعي',
    'MULTIPLAYER': 'اللعب الجماعي',
    'Skirmish': 'المناوشة',
    'SKIRMISH': 'المناوشة',
    'Options': 'الإعدادات',
    'OPTIONS': 'الإعدادات',
    'Profiles': 'الملفات الشخصية',
    'PROFILES': 'الملفات الشخصية',
    'Profile': 'الملف الشخصي',
    'Continue': 'متابعة',
    'CONTINUE': 'متابعة',
    'Yes': 'نعم',
    'YES': 'نعم',
    'No': 'لا',
    'NO': 'لا',
    'Back': 'رجوع',
    'BACK': 'رجوع',
    'Select': 'اختيار',
    'SELECT': 'اختيار',
    'Start Campaign': 'بدء الحملة',
    'SELECT CAMPAIGN': 'اختر الحملة',
    'Create a new profile.': 'إنشاء ملف شخصي جديد.',
    'Play the Campaign mode for the full story experience!': 'العب طور الحملة لتجربة القصة الكاملة!',
    'Automatically save your progress and stats. Recommended On.': 'حفظ التقدم والإحصائيات تلقائياً. يُنصح بتفعيله.',
    'Loading...': 'جاري التحميل...',
    'LOADING...': 'جاري التحميل...',
    'Press START': 'اضغط START',
    'PRESS START': 'اضغط START',
    'Press Start Button': 'اضغط زر START',
    'PRESS START BUTTON': 'اضغط زر START',
    'Credits': 'فريق العمل',
    'CREDITS': 'فريق العمل',
    'Extras': 'إضافات',
    'EXTRAS': 'إضافات',
    'Controls': 'التحكم',
    'Audio': 'الصوت',
    'Video': 'الفيديو',
}

with open(ORIG_LOC, 'rb') as f:
    orig_loc_bytes = f.read()

parsed = parse_loc(orig_loc_bytes)
new_strings = []
replaced = 0
for s in parsed['strings']:
    if s in CANARY_MAP:
        new_strings.append(shape_ar(CANARY_MAP[s]))
        replaced += 1
    else:
        # Uppercase untranslated strings in canary so they remain readable with our kept A-Z
        new_strings.append(s)

new_loc_bytes = build_loc(parsed, new_strings)
print(f'Canary strings replaced: {replaced}')
print(f'Original LOC size: {len(orig_loc_bytes)}, New LOC size: {len(new_loc_bytes)}')
assert len(new_loc_bytes) <= len(orig_loc_bytes), f'LOC grew too large: {len(new_loc_bytes)} > {len(orig_loc_bytes)}'
# Pad with zeros to exact original size
new_loc_padded = new_loc_bytes + b'\x00' * (len(orig_loc_bytes) - len(new_loc_bytes))

print(f'Copying base ISO -> {OUT_ISO}...')
shutil.copy2(BASE_ISO, OUT_ISO)

with open(OUT_ISO, 'r+b') as f:
    mm = mmap.mmap(f.fileno(), 0)
    # Verify original LOC magic at exact offset
    assert mm[LOC_ISO_OFF:LOC_ISO_OFF+4] == b'LOCH', 'LOC offset mismatch!'
    mm[LOC_ISO_OFF:LOC_ISO_OFF+len(new_loc_padded)] = new_loc_padded
    print(f'Patched eng_us.loc at {LOC_ISO_OFF:#x}')
    
    # Patch all 13 fonts at both ISO offsets
    for fname, offs in FONT_ISO_OFFS.items():
        fpath = os.path.join(PATCHED_FONTS_DIR, fname)
        with open(fpath, 'rb') as ff:
            fdata = ff.read()
        for off in offs:
            assert mm[off:off+4] == b'FntM', f'Font {fname} offset {off:#x} mismatch!'
            mm[off:off+len(fdata)] = fdata
        print(f'Patched {fname:24s} ({len(fdata)} bytes) at {[hex(o) for o in offs]}')
    mm.flush()
    mm.close()

print('Canary ISO ready:', OUT_ISO)
