import catalog, dlc
"""Read original files from unpacked Japanese game directories. No writes to input."""
from pathlib import Path
from functools import lru_cache
import argparse, hashlib, json, mmap, struct, zlib, re

HERE = Path(__file__).resolve().parent
def u32(data, off):
    return struct.unpack_from('<I', data, off)[0]

def part(b, i):
    n = u32(b, 8)
    if b[:4] != b'CDAR' or not 0 <= i < n:
        raise ValueError('Unexpected archive layout')
    pos, size, stored = struct.unpack_from('<III', b, 16 + n*4 + i*12)
    raw = b[pos:pos+stored]
    if size != stored:
        raw = zlib.decompress(raw)
    if len(raw) != size:
        raise ValueError('Incomplete archive member')
    return raw

def run(game, roots, out, pictures=False,direct=False):
    catalog.prepare(game,roots,direct)
    out.mkdir(parents=True,exist_ok=True)
    catalog.movie_js(out)
    index = catalog.active()['games'][game]
    rows, skipped, seen = [], set(), set()
    dest = out/game
    dest.mkdir(parents=True, exist_ok=True)
    @lru_cache(8)
    def read(key):
        if '#' in key:
            parent, num = key.rsplit('#', 1)
            if parent.startswith('aoc_'):
                for root in roots:
                    matches = list((root/parent[:-4]).glob(f'{int(num):04}_*.bin'))
                    if len(matches) == 1:
                        return matches[0].read_bytes()
            return part(read(parent), int(num))
        for root in roots:
            p = root/key
            if p.is_file():
                with p.open('rb') as f:
                    return mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        if key==dlc.MENU or re.fullmatch(r'aoc_\d{3}\.bin',key):
            return dlc.find(roots,key).read_bytes()
        raise FileNotFoundError(key)

    def add(kind, key, value, **extra):
        if key in seen:
            return
        seen.add(key)
        rows.append(dict(id=key, kind=kind, src=value, **extra))

    for path in index['tables']:
        b = read(path)
        if hashlib.sha256(b).hexdigest() not in (index['table_hashes'][path],index.get('base_hashes',{}).get(path)):
            raise ValueError('Wrong table revision: '+path)
        start = 0 if path == 'D/84' else u32(b, 16) & 0xffffff
        n = u32(b, start+4)+1
        if u32(b, start) != 100 or n > 65535 or u32(b,start+72) != 72+4*n:
            raise ValueError(path)
        for i in range(n):
            off = start+u32(b,start+72+4*i)
            end = off
            while end+2 <= len(b) and b[end:end+2] != b'\0\0':
                end += 2
            if end+2 > len(b):
                raise ValueError(path)
            add('credits' if start == 0 else 'system', path+':'+str(i+16),
                b[off:end].decode('utf-16-le'), offset=off)

    for digest, locations, offsets in index['scripts']:
        for loc in locations:
            b = read('DATA.BIN'+''.join('#'+str(i) for i in loc))
            if hashlib.sha256(b).hexdigest()[:16] != digest:
                raise ValueError('Script version mismatch: '+digest)
        for off in offsets:
            size = int.from_bytes(b[off+1:off+3],'little')
            if b[off] != 4 or size < 1 or b[off+2+size] != 0:
                raise ValueError(digest)
            add('story', digest+'_'+str(off), b[off+3:off+2+size].decode('cp932'), offset=off)

        registered = set(offsets)
        for m in re.finditer(b'\x04', b):
            off = m.start()
            size = int.from_bytes(b[off+1:off+3],'little')
            if off in registered or not 2 <= size <= 4096 or off+size+3 > len(b) or b[off+2+size]:
                continue
            try:
                value = b[off+3:off+2+size].decode('cp932')
            except UnicodeError:
                continue
            if not value.strip() or any(ord(c)<32 and c not in '\r\n\t\x1b' for c in value):
                continue
            kind = 'events' if value.startswith('イベント・') else 'fragments'
            add(kind, digest+'_'+str(off), value, offset=off)

    for path, off, length, enc, kind, digest in index['fixed']:
        try:
            raw = read(path)[off:off+length]
        except FileNotFoundError:
            skipped.add(path.split('#')[0])
            continue
        if hashlib.sha256(raw).hexdigest() != digest:
            skipped.add(path+':'+str(off))
            continue
        add(kind, path+':'+str(off), raw.decode(enc), offset=off)

    if pictures:
        from pixels import decode
        (dest/'art').mkdir(exist_ok=True)
        for path, slot, off, w, h, fmt, digest, priority, *tail in index['textures']:
            b = read(path)
            if off == -1:
                off = len(b)
                for i in range(u32(b,16)-1,slot-1,-1):
                    head = u32(b,12)
                    pos = head+u32(b,head+4*i)
                    wh = b[pos+2]
                    size = (1 << ((wh&15)+(wh>>4))) * {71:1,72:2,9:8}[b[pos+1]]//2
                    off -= size
                raw = b[off:off+size]
                actual = hashlib.md5(raw).hexdigest()
            else:
                raw = b[off:off+tail[0]]
                actual = hashlib.sha256(raw).hexdigest()
            if actual != digest:
                raise ValueError('Texture version mismatch: '+path+' '+str(slot))
            name = 'art/'+digest+'-'+str(w)+'x'+str(h)+'-'+str(fmt)+'.png'
            if not (dest/name).exists():
                decode(raw,w,h,fmt,game=='JFS').save(dest/name,compress_level=2)
            add('texture', path+'@'+str(tail[-1] if tail else 0)+':'+str(slot),
                '', image=game+'/'+name, priority=priority)
    js = 'window.library.'+game+'='+json.dumps(rows, ensure_ascii=True,separators=(',',':'))+';\n'
    (out/(game+'.js')).write_text(js, encoding='ascii')
    print(game, len(rows), 'records. Missing or mismatched fields/files:',len(skipped),sorted(skipped)[:8])
    (dest/'skipped.json').write_text(json.dumps(sorted(skipped),indent=2),encoding='utf8')
    read.cache_clear()
    return rows

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('game', choices=['BG2J','AKPJ','AEVJ','CHAIN','MNZ','JFS'])
    p.add_argument('roots', nargs='+', type=Path)
    p.add_argument('--pictures', action='store_true')
    p.add_argument('--scan',action='store_true')
    args = p.parse_args()
    args.game = {'BG2J':'CHAIN','AKPJ':'MNZ','AEVJ':'JFS'}.get(args.game, args.game)
    run(args.game, args.roots, HERE, args.pictures, args.scan)
