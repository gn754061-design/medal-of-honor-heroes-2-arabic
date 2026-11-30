import sys, json, re
sys.path.insert(0, 'D:/moh_ar/scripts')
from test_loc_roundtrip import parse_loc

with open('D:/game_build/recon/extracted/PSP_GAME/USRDIR/locale/eng_us.loc', 'rb') as f:
    raw = f.read()

p = parse_loc(raw)
strings = p['strings']
non_empty = [(i, s) for i, s in enumerate(strings) if s != '']

# Find all control-code / placeholder patterns
ctrl_patterns = set()
for i, s in non_empty:
    for m in re.findall(r'\[?[\$%][A-Za-z0-9_.]+\]?|\{[A-Za-z0-9_]+\}|<[^>]+>', s):
        ctrl_patterns.add(m)

print(f'Total entries: {len(strings)}, Non-empty: {len(non_empty)}')
print(f'Original total UTF-16LE text bytes (excluding header/table): {len(raw) - (0x14 + p["offsets"][0])}')
print('Control/placeholder patterns found:', sorted(ctrl_patterns)[:60])

# Save structured dump
dump = [{'id': i, 'en': s} for i, s in enumerate(strings)]
with open('D:/moh_ar/eng_us_dump.json', 'w', encoding='utf-8') as f:
    json.dump(dump, f, ensure_ascii=False, indent=2)
print('Saved D:/moh_ar/eng_us_dump.json')
