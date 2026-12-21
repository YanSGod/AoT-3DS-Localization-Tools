"""Discover native containers without a supplied index."""
import re, struct, hashlib
from extract import u32, part

def sha(b):
    return hashlib.sha256(b).hexdigest()

def script(b):
    offsets=[]
    i=0
    while i<len(b):
        op=b[i]
        if op>32:return None
        if op==4:
            size=int.from_bytes(b[i+1:i+3],'little')
            end=i+3+size
            if end>len(b):return None
            if size and not b[end-1]:
                try:s=b[i+3:end-1].decode('cp932')
                except UnicodeError:s=''
                if re.search('[ぁ-ヿ一-鿿]',s):offsets.append((i,s))
            i=end
        else:i+={2:5,5:5,6:3,7:3,27:4,28:4,29:4,30:5}.get(op,1)
    if i==len(b) and offsets:
        return [i for i,s in offsets if not s.startswith(('イベント・','テスト'))]

def archive(b,x,seen,loc=()):
    if b.startswith(b'CDAR') and len(loc)<3:
        count=u32(b,8)
        if count*16+16>len(b):raise ValueError('Invalid CDAR')
        for i in range(count):archive(part(b,i),x,seen,loc+(i,))
    elif b.startswith(b'GT1G'):
        key='DATA.BIN'+''.join('#'+str(i) for i in loc)
        base,count=struct.unpack_from('<II',b,12)
        end=len(b)
        for slot in reversed(range(count)):
            at=base+u32(b,base+4*slot)
            fmt={71:12,72:13,9:0}[b[at+1]]
            w,h=1<<(b[at+2]%16),1<<(b[at+2]>>4)
            start=end-w*h*{12:1,13:2,0:8}[fmt]//2
            if start<0:raise ValueError(key)
            x['textures'].append([key,slot,-1,w,h,fmt,hashlib.md5(b[start:end]).hexdigest(),0])
            end=start
    elif loc:
        offsets=script(b)
        if offsets is not None:
            digest=sha(b)[:16]
            seen.setdefault(digest,[digest,[],offsets])[1].append(list(loc))

def images(b,base):
    if b[base:base+4]==b'CTPK':
        for slot in range(struct.unpack_from('<H',b,base+6)[0]):
            size,off,f,w,h=struct.unpack_from('<IIIHH',b,base+36+slot*32)
            yield slot,base+u32(b,base+8)+off,w,h,f,size
    else:
        count=u32(b,base+28)
        if not count:return
        formats={26:12,27:13,10:4,8:0,7:1}
        for pos in range(base+48,min(len(b)-35,base+304+64*u32(b,base+20)),4):
            tag,f,w,h=struct.unpack_from('<4I',b,pos)
            if tag==5 and f in formats and all(8<=v<=1024 and not v&(v-1) for v in (w,h)):break
        else:return
        off=base+((pos-base+36*count+127)&~127)
        for slot in range(count):
            _,f,w,h,_,size=struct.unpack_from('<6I',b,pos+slot*36)
            yield slot,off,w,h,formats[f],size
            off+=size

def discover(game,roots,x,movies):
    files={}
    for root in roots:
        for file in root.rglob('*'):
            if file.is_file():files.setdefault(file.relative_to(root).as_posix(),file)
    for key,file in sorted(files.items()):
        with file.open('rb') as stream:
            head=stream.read(4)
            if head==b'L2\xaa\xab':
                stream.seek(0)
                digest=hashlib.sha256()
                for chunk in iter(lambda:stream.read(1048576),b''):digest.update(chunk)
                movies[key]=digest.hexdigest()
                continue
            if game=='JFS' and key!='DATA.BIN':continue
            b=head+stream.read()
        if game=='JFS':
            seen={}
            archive(b,x,seen)
            x['scripts']=list(seen.values())
            continue
        if len(b)<76:continue
        start=0 if key=='D/84' else u32(b,16)&0xffffff
        if start+76<=len(b) and u32(b,start)==100 and u32(b,start+72)==76+4*u32(b,start+4):
            x['tables'].append(key)
            x['table_hashes'][key]=sha(b)
        for m in re.finditer(b'CTPK|RHG\0',b):
            for slot,off,w,h,f,size in images(b,m.start()):
                if off+size>len(b):raise ValueError(key)
                x['textures'].append([key,slot,off,w,h,f,sha(b[off:off+size]),0,size,m.start()])
    if not (x['scripts'] or x['tables']):raise ValueError('No supported text found / 未找到对应游戏的文本，请检查 RomFS 目录')
