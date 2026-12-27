import catalog, dlc
"""Write localization changes to a new RomFS directory. Never edit the input."""
from pathlib import Path
from collections import defaultdict
import hashlib, json, struct, zlib, re, shutil, tempfile, subprocess
from extract import HERE, part, u32

TITLES={'CHAIN':'0004000000134500','MNZ':'00040000001AA200','JFS':'00040000001AE100'}
def require(ok, message):
    if not ok:
        raise ValueError(message)

def movie_layout(data):
    """First sync packet of the trilogy's video-first MOFLEX streams."""
    require(data[:2]==b'L2' and data[14:16]==b'\x03\x0d' and len(data)>=31,
            'Invalid MOFLEX / 无法识别影片头')
    pos=29
    tracks=[]
    while True:
        require(pos+2<=len(data),'Truncated MOFLEX header')
        kind,size=data[pos:pos+2]
        pos+=2
        if kind==size==0:break
        require(kind in (2,4) and size==(6 if kind==2 else 2) and pos+size<=len(data),
                'Unsupported MOFLEX stream descriptor')
        if kind==2:tracks.append(data[pos:pos+size])
        pos+=size
    # Ignore optional seek tables, but retain stream number, codec, rate and channels.
    return data[14:29],tracks

def check_movie(original,replacement):
    video,audio=movie_layout(original)
    new_video,new_audio=movie_layout(replacement)
    require(video==new_video,'Movie layout changed / 视频布局不符')
    require(audio==new_audio,'Audio format changed. Rebuild subtitles from the original movie. '
            '/ 音频格式不符，请移走旧暂存片，用原片重新压制字幕。')

def carchive(b, edits):
    n=u32(b,8)
    require(b[:4]==b'CDAR' and set(edits)<=set(range(n)), 'Unknown archive')
    out=bytearray(b[:16+n*16])
    for i in range(n):
        entry=16+4*n+12*i
        pos,size,stored=struct.unpack_from('<III',b,entry)
        raw=b[pos:pos+stored]
        if i in edits:
            data=edits[i]
            size=len(data)
            compressed=zlib.compress(data,6)
            raw=compressed if len(compressed)<size else data
        out.extend(bytes(-len(out)%16))
        struct.pack_into('<III',out,entry,len(out),size,len(raw))
        out.extend(raw)
    out.extend(bytes(-len(out)%16))
    for i,new in edits.items():
        require(part(out,i)==new,'Archive readback failed')
    return bytes(out)

def script(b, edits):
    sizes={2:5,5:5,6:3,7:3,27:4,28:4,29:4,30:5}
    chunks=[];mapping={};pos=0;end=0;found=set()
    while pos<len(b):
        op=b[pos]
        require(op<=32,'Unknown script opcode')
        step=3+int.from_bytes(b[pos+1:pos+3],'little') if op==4 else sizes.get(op,1)
        require(pos+step<=len(b),'Invalid script')
        chunk=b[pos:pos+step]
        if pos in edits:
            src,dst=edits[pos]
            require(op==4 and chunk[3:-1].decode('cp932')==src,'Stale script row')
            value=dst.encode('cp932')+b'\0'
            require(value[:-1].decode('cp932')==dst,'CP932 conversion would change text')
            chunk=b'\x04'+struct.pack('<H',len(value))+value
            found.add(pos)
        mapping[pos]=end
        chunks.append((pos,op,chunk))
        pos+=step
        end+=len(chunk)
    mapping[pos]=end
    require(found==set(edits),'Unknown script offset')
    result=bytearray()
    for pos,op,chunk in chunks:
        if op in (27,28,29):
            target=pos+int.from_bytes(chunk[1:],'little',signed=True)
            chunk=chunk[:1]+(mapping[target]-mapping[pos]).to_bytes(3,'little',signed=True)
        result.extend(chunk)
    return bytes(result)

def table(b, changes, credits=False):
    start=0 if credits else u32(b,16)&0xffffff
    stop=len(b) if credits else u32(b,20)&0xffffff
    n=u32(b,start+4)+1
    require(u32(b,start)==100 and 0<n<=65535 and set(changes)<=set(range(16,16+n)),'Bad table')
    new=bytearray(b[start:start+72+4*n])
    for i in range(16,n+16):
        a=start+u32(b,start+8+i*4)
        z=start+u32(b,start+12+i*4) if i<n+15 else stop
        src=b[a:z].decode('utf-16-le').split('\0')[0]
        expected,value=changes.get(i,(src,src))
        require(src==expected,'Stale source at '+str(i))
        struct.pack_into('<I',new,8+i*4,len(new))
        new.extend((value+'\0').encode('utf-16-le'))
    new.extend(bytes(-len(new)%16))
    if credits:return bytes(new)
    data=bytearray(b[:start])+new+b[stop:]
    for p in range(20,36,4):
        raw=u32(b,p)
        off=raw&0xffffff
        if off<stop or off>len(b):continue
        updated=off+len(new)-(stop-start)
        require(0<=updated<0x1000000,'System file overflow')
        struct.pack_into('<I',data,p,(raw&0xff000000)|updated)
    return bytes(data)

def texture(b, spec, file, flip):
    from PIL import Image
    from pixels import decode
    from encode import encode
    path,slot,off,w,h,fmt,digest,priority,*tail=spec
    if flip:
        off=len(b)
        for i in range(u32(b,16)-1,slot-1,-1):
            head=u32(b,12)
            pos=head+u32(b,head+4*i)
            wh=b[pos+2]
            length=(1<<((wh&15)+(wh>>4)))*{71:1,72:2,9:8}[b[pos+1]]//2
            off-=length
    else:length=tail[0]
    raw=b[off:off+length]
    require(hashlib.new('md5' if flip else 'sha256',raw).hexdigest()==digest,'Wrong image version')
    old=decode(raw,w,h,fmt,False).convert('RGBA')
    with Image.open(file) as im:
        require(im.size==(w,h),f'Expected {w} x {h}')
        new=im.convert('RGBA')
    if flip:new=new.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if new.tobytes()==old.tobytes():return b
    result=encode(new,old,fmt,raw)
    require(len(result)==length,'Texture length changed')
    test=decode(result,w,h,fmt,False)
    require(test.size==new.size and result!=raw,'No representable pixel change')
    return b[:off]+result+b[off+length:]

def build(game, roots, output, draft=None, assets=None):
    require(not output.exists(),'Select a new output folder')
    index=catalog.active()['games'][game]
    def locate(name):
        for root in roots:
            if (root/name).is_file():return root/name
        raise FileNotFoundError(name)
    scripts={k:(ls,set(offsets)) for k,ls,offsets in index['scripts']}
    dlc_specs=dlc.fields(index) if game=='JFS' else {}
    dlc_rows={}
    groups=defaultdict(dict)
    work=defaultdict(dict)
    seen=set()
    rows=json.loads(draft.read_text('utf-8-sig')) if draft else []
    for row in rows:
        if row.get('game')!=game or not row.get('dst','').strip():continue
        key=row['id'];src=row['src'];dst=row['dst']
        require(key not in seen and '\0' not in dst,'Duplicate or invalid text')
        seen.add(key)
        from symbols import PATTERN as pattern
        require(re.findall(pattern,src)==re.findall(pattern,dst),'Control code mismatch '+key)
        if key in dlc_specs:
            dlc_rows[key]=(src,dst)
            continue
        if '@' in key:continue
        if '_' in key and key.split('_')[0] in scripts:
            digest,off=key.split('_')
            require(int(off) in scripts[digest][1],'Unindexed script fragment')
            groups[digest][int(off)]=(src,dst)
        else:
            path,off=key.rsplit(':',1)
            require(path in index['tables'],'Unsupported write target: '+key)
            work[path][int(off)]=(src,dst)
    chars={ord(c) for items in work.values() for _,dst in items.values() for c in dst if '\u3400'<=c<='\u9fff'}
    if chars:work[index['tables'][0]]
    dlc_files={}
    if dlc_rows:
        sources,extra,menu=dlc.prepare(roots,dlc_specs,dlc_rows,part)
    if groups or dlc_rows:
        from fonts import escape_fonts
        mp,fonts=escape_fonts(locate,{**groups,**extra} if dlc_rows else groups)
        if dlc_rows:
            dlc_files=dlc.render(sources,extra,menu,mp,script,carchive,part)
        for path,b in fonts.items():work[path]['font']=b
        for edits in groups.values():
            for pos,(src,dst) in edits.items():
                edits[pos]=(src,''.join(mp.get(c,c) for c in dst))
    for digest,changes in groups.items():
        for loc in scripts[digest][0]:
            path='DATA.BIN'+''.join('#'+str(i) for i in loc)
            work[path]['script']=(digest,changes)
    movies=catalog.active()['movies'][game]
    if assets:
        for spec in index['textures']:
            path,slot,off,w,h,fmt,digest,priority,*tail=spec
            name=path+'@'+str(tail[-1] if tail else 0)+':'+str(slot)
            png=assets/(hashlib.sha256(name.encode()).hexdigest()+'.png')
            if png.is_file():work[path][name]=(spec,png)
        for name,digest in movies.items():
            replacement=assets/(hashlib.sha256(name.encode()).hexdigest()+'.moflex')
            if replacement.exists():
                require(hashlib.sha256(locate(name).read_bytes()).hexdigest()==digest,'Movie mismatch')
                work[name]['movie']=replacement
    require(work or dlc_files,'No supported edits for this game. Image rows need a replacement PNG.')
    def apply(path,b):
        if path in index['tables']:
            require(hashlib.sha256(b).hexdigest() in (index['table_hashes'][path],index.get('base_hashes',{}).get(path)),'Wrong table revision')
            new=table(b,work[path],path=='D/84')
            if chars and path!='D/84':
                from fonts import expand
                new=expand(new,game,chars)
            return new
        if 'font' in work[path]:
            require(len(work[path])==1,'Conflicting font edits')
            return bytes(work[path]['font'])
        if 'script' in work[path]:
            digest,changes=work[path]['script']
            require(hashlib.sha256(b).hexdigest()[:16]==digest,'Wrong script')
            return script(b,changes)
        if 'movie' in work[path]:
            movie=work[path]['movie'].read_bytes()
            check_movie(b,movie)
            return movie
        for key,(spec,png) in work[path].items():
            b=texture(b,spec,png,game=='JFS')
        return b
    members=defaultdict(set)
    for path in work:
        while '#' in path:
            path,i=path.rsplit('#',1)
            members[path].add(int(i))
    def nested(path,b):
        if path in members:
            return carchive(b,{i:nested(path+'#'+str(i),part(b,i)) for i in members[path]})
        return apply(path,b)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        dest=Path(td)/'result'
        for path in sorted({k.split('#')[0] for k in work}):
            raw=locate(path).read_bytes()
            result=nested(path,raw)
            target=dest/TITLES[game]/'romfs'/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(result)
            require(target.read_bytes()==result,'Output differs')
        for name,data in dlc_files.items():
            target=dest/dlc.TITLE/'romfs'/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
            require(target.read_bytes()==data,'DLC output differs')
        dest.rename(output)
    if dlc_files:return output
    return output/TITLES[game]/'romfs'
