import json, os

with open('D:/moh_ar/eng_us_dump.json', 'r', encoding='utf-8') as f:
    rows = json.load(f)

non_empty = [r for r in rows if r['en'].strip() != '']
print(f'Total rows: {len(rows)}, non-empty: {len(non_empty)}')

os.makedirs('D:/moh_ar/chunks', exist_ok=True)
N = 6
size = (len(non_empty) + N - 1) // N
for idx in range(N):
    chunk = non_empty[idx*size:(idx+1)*size]
    out_p = f'D:/moh_ar/chunks/chunk_{idx+1}.json'
    with open(out_p, 'w', encoding='utf-8') as f:
        json.dump(chunk, f, ensure_ascii=False, indent=2)
    print(f'  chunk_{idx+1}.json: {len(chunk)} strings (ids {chunk[0]["id"]}..{chunk[-1]["id"]})')
