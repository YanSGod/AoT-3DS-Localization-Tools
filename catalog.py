"""Versioned UTF-8 index exchange. The distribution has no built-in indexes."""
import argparse, hashlib, json, os, re, shutil, tempfile
from pathlib import Path
from functools import lru_cache

HERE=Path(__file__).resolve().parent
STORE=HERE/'indexes'
PRODUCT_CODES={'BG2J':'CHAIN','AKPJ':'MNZ','AEVJ':'JFS'}
GAMES=tuple(PRODUCT_CODES.values())

def game_key(code):
    return PRODUCT_CODES.get(code.upper().removeprefix('CTR-P-'),code)

def need(ok,reason='Invalid index / 索引格式错误'):
    if not ok:raise ValueError(reason)

def safe(path):
    need(isinstance(path,str) and re.fullmatch(r'[A-Za-z0-9_./-]+(?:#[0-9]+)*',path))
    for part in path.split('#')[0].split('/'):
        need(part and not part.endswith('.') and not re.fullmatch(r'(?i:con|prn|aux|nul|com\d|lpt\d)(\..*)?',part))

def validate(doc):
    need(doc.get('format')=='aot-index' and doc.get('schema')==1)
    need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,47}',doc['version']))
    need(set(doc['games'])==set(GAMES))
    need(set(doc)<=set('format schema version games movies slots texts'.split()))
    def sha(value):need(isinstance(value,str) and re.fullmatch('[a-f0-9]{64}',value))
    for game in GAMES:
        x=doc['games'][game]
        need(set(x)<=set('scripts tables fixed textures table_hashes base_hashes'.split()))
        for table in x['tables']:
            safe(table);sha(x['table_hashes'][table])
        for table,value in x.get('base_hashes',{}).items():safe(table);sha(value)
        for name,value in doc['movies'][game].items():safe(name);sha(value)
        for digest,locs,offsets in x['scripts']:
            need(re.fullmatch('[0-9a-f]{16}',digest) and locs)
            need(all(1<=len(loc)<=3 and all(type(i)==int and 0<=i<1000000 for i in loc) for loc in locs))
            need(all(type(i)==int and i>=0 for i in offsets) and len(set(offsets))==len(offsets))
        for path,off,n,enc,kind,digest in x['fixed']:
            safe(path);sha(digest)
            need(type(n)==type(off)==int and off>=0 and 0<=n<=1048576)
            need(enc in ['cp932','utf-16-le','utf8','utf-8'] and kind in ['program','album','dlc','system','story','credits','extra'])
        for path,slot,off,w,h,fmt,digest,priority,*tail in x['textures']:
            safe(path)
            need(all(type(n)==int for n in [slot,off,w,h,fmt,priority,*tail]))
            need(0<=slot<65536 and 0<w<=4096 and 0<h<=4096 and fmt in [0,1,4,5,7,8,11,12,13])
            if game=='JFS':need(off==-1 and not tail and re.fullmatch('[a-f0-9]{32}',digest))
            else:need(off>=0 and len(tail)==2 and min(tail)>=0);sha(digest)
    need(len(set(doc['slots']))==len(doc['slots']) and all(type(cp)==int and 0x3400<=cp<=0x9fff for cp in doc['slots']))
    for game,rows in doc.get('texts',{}).items():
        need(game in GAMES and isinstance(rows,list) and len(rows)<=150000)
        ids=set()
        for r in rows:
            need(set(r)=={'id','src','kind'} and all(isinstance(v,str) for v in r.values()))
            need(r['id'] not in ids and r['kind'] in ['program','album','dlc','system','story','credits','events','fragments','extra','texture'])
            ids.add(r['id'])
    return doc

def load(file):
    need(file.stat().st_size<=96*1024**2,'Index is too large')
    return validate(json.loads(file.read_text('utf-8-sig')))

def save(doc,file):
    validate(doc)
    with file.open('x',encoding='utf8') as out:
        json.dump(doc,out,ensure_ascii=False,separators=(',',':'))

def current():
    marker=STORE/'active'
    if not marker.is_file():return ''
    token=marker.read_text('ascii')
    need(re.fullmatch('[0-9a-f]{64}',token))
    return token

@lru_cache(2)
def cached(token):
    file=STORE/(token+'.aotindex')
    need(hashlib.sha256(file.read_bytes()).hexdigest()==token,'Stored index has changed')
    return load(file)

def empty():
    return dict(format='aot-index',schema=1,version='auto',slots=[],movies={g:{} for g in GAMES},
                games={g:dict(tables=[],scripts=[],textures=[],fixed=[],table_hashes={}) for g in GAMES})

def active():
    return cached(current()) if current() else empty()

def prepare(game,roots,direct=False):
    import scan
    doc=active()
    x=doc['games'][game]
    if not direct and doc['version']!='auto' and (x['scripts'] or x['tables']):return
    fresh=empty()
    scan.discover(game,roots,fresh['games'][game],fresh['movies'][game])
    if doc['version']=='auto':
        for g in GAMES:
            if g!=game:
                for k in ('games','movies'):fresh[k][g]=doc[k][g]
    with tempfile.TemporaryDirectory() as td:
        file=Path(td)/'scan'
        save(fresh,file)
        install(file)

def restore(folder):
    token=json.loads((folder/'project.json').read_bytes()).get('index')
    if token and token!=current():
        need(re.fullmatch('[0-9a-f]{64}',token))
        cached(token)
        install(STORE/(token+'.aotindex'))


def install(file):
    doc=load(file)
    STORE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STORE) as td:
        tmp=Path(td)/'candidate'
        save(doc,tmp)
        token=hashlib.sha256(tmp.read_bytes()).hexdigest()
        target=STORE/(token+'.aotindex')
        if not target.exists():tmp.rename(target)
        cached(token)
        marker=Path(td)/'active'
        marker.write_text(token,encoding='ascii')
        marker.replace(STORE/'active')
    return token

def export(file,folder=None):
    doc=dict(active())
    doc.pop('texts',None)
    if folder:
        texts={}
        for game in GAMES:
            js=folder/(game+'.js')
            if not js.exists():continue
            rows=json.loads(js.read_text('ascii').split('=',1)[1].strip().removesuffix(';'))
            texts[game]=[{k:r[k] for k in ['id','src','kind']} for r in rows if r.get('src')]
        need(texts,'No extracted library / 没有可导出的原文库')
        doc['texts']=texts
    save(doc,file)

def movie_js(out):
    (out/'movie-index.js').write_text('window.movieMap='+json.dumps(active()['movies'],ensure_ascii=True)+';',encoding='ascii')

def open_texts(file,out):
    doc=load(file)
    need(doc.get('texts'),'Index only / 此文件不含原文')
    out.mkdir(parents=True,exist_ok=False)
    for name in ['studio.html','studio.js','batch.js','match.js','media.js','check.js','index.html','site-menus.png','cover.png','rules.js']:
        if (HERE/name).exists():shutil.copyfile(HERE/name,out/name)
    (out/'movie-index.js').write_text('window.movieMap='+json.dumps(doc['movies'])+';',encoding='ascii')
    for g,rows in doc['texts'].items():
        (out/(g+'.js')).write_text('window.library.'+g+'='+json.dumps(rows,ensure_ascii=True)+';',encoding='ascii')
    return out/'studio.html'

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['install','export','check','open'])
    ap.add_argument('file',type=Path)
    ap.add_argument('--folder',type=Path)
    args=ap.parse_args()
    if args.action=='install':print(install(args.file))
    elif args.action=='export':export(args.file,args.folder)
    elif args.action=='open':print(open_texts(args.file,args.folder))
    else:print(load(args.file)['version'])
