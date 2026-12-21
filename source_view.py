"""Read-only lookups into verified source files."""
import hashlib, re, json, tempfile, os, struct
from pathlib import Path
from extract import part
import catalog
import project_tools as ops

def locations(row,profile):
    key=row['id']
    if row.get('image'):return [key.rsplit('@',1)[0]]
    if row['kind'] in ('story','events','fragments') and ':' not in key:
        token=key.split('_')[0]
        return ['DATA.BIN'+''.join('#'+str(n) for n in loc) for loc in next(v[1] for v in profile['scripts'] if v[0]==token)]
    return [key.rsplit(':',1)[0]]

def resolve(roots,key):
    catalog.safe(key)
    raw,*nums=key.split('#')
    if raw.startswith('aoc_') and nums:
        for root in roots:
            hits=list((root/raw[:-4]).glob(f'{int(nums[0]):04}_*.bin'))
            if len(hits)==1:return hits[0],[]
    for root in roots:
        file=root/raw
        if file.is_file() and file.resolve().is_relative_to(root.resolve()):
            return file,list(map(int,nums))
    raise FileNotFoundError(key)

def excerpt(roots,row,key,profile):
    file,nums=resolve(roots,key)
    off=row['offset']
    if nums:
        data=file.read_bytes()
        for n in nums:data=part(data,n)
    else:data=None
    story=row['kind'] in ('story','events','fragments') and ':' not in row['id']
    enc='utf-16-le'
    if story:
        data=data if data is not None else file.read_bytes()
        if hashlib.sha256(data).hexdigest()[:16]!=row['id'].split('_')[0] or data[off]!=4:raise ValueError('Script mismatch / 脚本不匹配')
        enc='cp932'
        off+=3
    else:
        enc=next((r[3] for r in profile['fixed'] if r[0]==key and r[1]==off),enc)
    start=max(0,off//16*16-64)
    n=len(row['src'].encode(enc))
    size=max(n+128,256)
    if data is None:
        with file.open('rb') as f:
            f.seek(start);raw=f.read(size)
    else:raw=data[start:start+size]
    if raw[off-start:off-start+n].decode(enc)!=row['src']:raise ValueError('Source mismatch / 原文不匹配')
    return file,start,raw,off,n,enc

def cues(s):
    entries=[]
    for block in re.split(r'\r?\n\s*\r?\n',s.strip()):
        lines=block.strip().splitlines()
        if lines and lines[0].isdigit():lines=lines[1:]
        if len(lines)<2:raise ValueError('Invalid SRT / 字幕格式无效')
        entries.append([lines[0],'\n'.join(lines[1:])])
    return entries

def seconds(line):
    m=re.match(r'^(\d{1,3}):([0-5]\d):([0-5]\d)[,.](\d{3})\s+-->',line)
    if not m:raise ValueError('No timestamp / 此条没有时间码')
    h,mn,s,ms=map(int,m.groups())
    return h*3600+mn*60+s+ms/1000

def player(folder,game,key,stamp,external=None):
    digest=catalog.active()['movies'][game][key]
    if external:
        digest=hashlib.sha256((digest+hashlib.sha256(external.read_bytes()).hexdigest()).encode()).hexdigest()
    dest=folder/'previews'
    dest.mkdir(exist_ok=True)
    clip=dest/(digest+'.mp4')
    if not clip.exists():
        with tempfile.TemporaryDirectory(dir=dest) as td:
            raw=Path(td)/'source.avi'
            ops.movie(folder,key,'export',raw)
            out=Path(td)/'clip.mp4'
            audio=['-i',external,'-map','0:v:0','-map','1:a:0'] if external else []
            ops.call(ops.tool('ffmpeg'),'-v','error','-i',raw,*audio,'-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',out)
            out.rename(clip)
    # File associations can drop URL fragments. Keep seek time in a local player.
    page=dest/(digest+'-'+str(round(stamp*1000))+'.html')
    page.write_text('<!doctype html><meta charset="utf-8"><title>AoT 3DS | '+format(stamp,'.3f')+' s</title>'
        '<style>body{margin:0;display:grid;place-items:center;background:#121212;height:100vh}video{width:min(100%,1200px);max-height:96vh}</style>'
        '<video controls playsinline preload="auto" src="'+clip.name+'"></video>'
        '<script>const v=document.querySelector("video");function seek(){v.currentTime='+format(stamp,'.3f')+'}'
        'if(v.readyState)seek();else v.addEventListener("loadedmetadata",seek,{once:true})</script>',encoding='utf8')
    return page.as_uri()

def read_srt(file):
    if file.stat().st_size>8*1024**2:raise ValueError('SRT too large')
    raw=file.read_bytes()
    if raw.startswith((b'\xff\xfe',b'\xfe\xff')):text=raw.decode('utf16')
    else:text=raw.decode('utf-8-sig')
    items=cues(text)
    for t,_ in items:seconds(t)
    return items

def sidecars(game,keys,folders):
    """Only exact sidecars. Never guess by order or a partial name."""
    tracks={}
    folders=list(dict.fromkeys(folders))
    for key in keys:
        catalog.safe(key)
        name=Path(key)
        files=[name.with_suffix('.srt'),Path(key+'.srt')]
        seen=set()
        for root in folders:
            for rel in files:
                file=root/rel
                if not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(root.resolve()):continue
                try:items=read_srt(file)
                except (OSError,UnicodeError,ValueError):continue
                token=hashlib.sha256(json.dumps(items).encode()).digest()
                if token in seen:continue
                seen.add(token)
                tracks.setdefault(game+'/'+key,[]).append(dict(kind='user',name=root.name+'/'+rel.as_posix(),cues=items))
    return tracks
