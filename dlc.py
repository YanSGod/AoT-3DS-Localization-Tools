"""JFS Japanese DLC. The index points to payloads, not VM opcode boundaries."""
import hashlib
import re
import struct
import zlib


TITLE = '0004008C001AE100'
MENU = 'ContentInfoArchive_JPN_ja.bin'
MEMBERS = (3, 2, 15, 1, 0, 0, 1, 4)
CALLS = {('aoc_003.bin#15', n+3) for n in (5951,7944,8009,9090,9155,9196)}
CALLS |= {('aoc_006.bin#0', n+3) for n in (110,398,686)}

def fields(index):
    return {f'{p}:{n}': row for row in index['fixed'] for p,n,_,_,kind,_ in [row] if kind=='dlc'}

def writable(row):
    path,off = row[:2]
    if path == MENU:
        i,pos = divmod(off-208,200)
        return 0 <= i < 8 and pos in (0,64)
    return (path,off) not in CALLS and off>=3 and any(
        path.startswith(f'aoc_{i:03}.bin#') and path.split('#')[1].isdigit()
        for i in range(1,9)) and path.count('#')==1

def find(roots, name):
    for folder in roots:
        path=folder/name
        if path.is_file():
            return path
        matches=list(folder.glob('ext_c.*/romfs/'+name))
        if len(matches)>1:
            raise ValueError('Ambiguous DLC input '+name)
        if matches:
            return matches[0]
    raise FileNotFoundError('Select original Japanese DLC directory / 缺少日版 DLC '+name)

def expanded(roots,name):
    for folder in roots:
        files=sorted((folder/name[:-4]).glob('*.bin'))
        if not files:
            continue
        count=len(files)
        result=bytearray(16+16*count)
        struct.pack_into('<4sII4s',result,0,b'CDAR',4,count,b'DBzy')
        for i,f in enumerate(files):
            if not re.fullmatch(f'{i:04}_[a-fA-F0-9]{{8}}',f.stem):
                raise ValueError('Invalid expanded DLC member '+f.name)
            raw=f.read_bytes()
            struct.pack_into('<I',result,16+i*4,int(f.stem[5:],16))
            compressed=zlib.compress(raw,6)
            data=compressed if len(compressed)<len(raw) else raw
            struct.pack_into('<III',result,16+4*count+i*12,len(result),len(raw),len(data))
            result.extend(data)
            result.extend(bytes(-len(result)%16))
        return bytes(result)
    raise FileNotFoundError(name)

def prepare(roots, specs, edits, part):
    # A story title and its menu entry must change together.
    for i,member in enumerate(MEMBERS):
        keys=(f'{MENU}:{208+i*200}', f'aoc_{i+1:03}.bin#{member}:3')
        values={edits[key] for key in keys if key in edits}
        if values:
            if len(values)!=1:
                raise ValueError('Conflicting DLC titles / 标题译文冲突 '+str(i+1))
            for key in keys:
                edits[key]=next(iter(values))
    sources={}
    scripts={}
    menu=None
    for key,(src,dst) in edits.items():
        if key not in specs or not writable(specs[key]):
            raise ValueError('Read-only DLC field / 只读字段 '+key)
        path,off,length,enc,_,digest=specs[key]
        name,_,member=path.partition('#')
        if name not in sources:
            try:
                sources[name]=find(roots,name).read_bytes()
            except FileNotFoundError:
                if name==MENU:raise
                sources[name]=expanded(roots,name)
        raw=sources[name]
        if member:raw=part(raw,int(member))
        value=raw[off:off+length]
        if hashlib.sha256(value).hexdigest()!=digest or value.decode(enc)!=src:
            raise ValueError('DLC source mismatch '+key)
        if name==MENU:
            if menu is None:menu=bytearray(raw)
            size=64 if (off-208)%200==0 else 128
            data=dst.encode('utf8')
            if len(menu)!=4208 or len(data)>=size or raw[off:off+size].split(bytes(1))[0]!=value:
                raise ValueError(f'DLC menu needs < {size} UTF-8 bytes: {key}')
            menu[off:off+size]=data.ljust(size,bytes(1))
        else:
            if raw[off-3]!=4 or int.from_bytes(raw[off-2:off],'little')!=length+1 or raw[off+length]!=0:
                raise ValueError('Invalid DLC command '+key)
            scripts.setdefault(path,{})[off-3]=(src,dst)
    return sources,scripts,menu

def render(sources,scripts,menu,mapping,script,carchive,part):
    result={}
    if menu is not None:result[MENU]=bytes(menu)
    updates={}
    for path,rows in scripts.items():
        name,index=path.split('#')
        n=int(index)
        edits={off:(src,''.join(mapping.get(c,c) for c in dst)) for off,(src,dst) in rows.items()}
        updates.setdefault(name,{})[n]=script(part(sources[name],n),edits)
    for name,changes in updates.items():
        raw=sources[name]
        out=carchive(raw,changes)
        for n in range(int.from_bytes(raw[8:12],'little')):
            if part(out,n)!=changes.get(n,part(raw,n)):
                raise ValueError('DLC readback failed '+name)
        result[name]=out
    return result
