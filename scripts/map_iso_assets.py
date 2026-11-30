import struct, glob, os, mmap

iso_path = 'D:/moh/Medal of Honor - Heroes 2 (USA).iso'
fonts_dir = 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/fonts'

files_to_find = [
    ('eng_us.loc', 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/locale/eng_us.loc'),
    ('netcore/ENG_US.loc', 'D:/game_build/recon/extracted/PSP_GAME/USRDIR/netcore/locale/ENG_US.loc'),
]
for p in sorted(glob.glob(os.path.join(fonts_dir, '*.mfn'))):
    files_to_find.append(('fonts/' + os.path.basename(p), p))

with open(iso_path, 'rb') as f:
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    for label, p in files_to_find:
        with open(p, 'rb') as ff:
            data = ff.read()
        # Find ALL occurrences in ISO (since fonts/ and fonts/backend/ are identical!)
        offs = []
        pos = 0
        while True:
            idx = mm.find(data[:256], pos)
            if idx < 0: break
            if mm[idx:idx+len(data)] == data:
                offs.append(idx)
            pos = idx + 2048
        extra = ''
        if label.endswith('.mfn'):
            _, ver, ng = struct.unpack_from('<IHH', data, 4)
            go, ko, so = struct.unpack_from('<III', data, 0x14)
            stype = data[so]
            w, h = struct.unpack_from('<HH', data, so+4)
            extra = f' | ng={ng} stype={stype:#x} {w}x{h} ko={ko:#x} so={so:#x}'
        print(f'{label:28s} size={len(data):6d} iso_offs={[hex(o) for o in offs]}{extra}')
    mm.close()
