"""Optional Han glyph expansion. Supply a compatible font on your own machine."""
import json, os, struct
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
from extract import HERE, u32, part

def glyph(c,size,face):
    im=Image.new('L',(size*4,size*4))
    ImageDraw.Draw(im).text((size*2,size*2),c,font=face,anchor='mm',fill=255,stroke_width=1)
    if not im.getbbox():raise ValueError('Font has no glyph for '+c)
    return im.resize((size,size),Image.Resampling.LANCZOS).tobytes()

def font(size):
    return ImageFont.truetype(os.environ.get('AOT_FONT','simsun.ttc'),4*size)

def expand(b,game,chars):
    offsets=[128]+[u32(b,i)&0xffffff for i in range(4,36,4)]
    blocks=[b[a:z] for a,z in zip(offsets,offsets[1:])]
    if offsets[-1]!=len(b):raise ValueError('System section mismatch')
    for idx,size in enumerate([10,11,12,16 if game=='CHAIN' else 14]):
        data=blocks[idx]
        count=struct.unpack_from('<H',data,2)[0]
        items={}
        for pos in range(36,36+10*count,10):
            cp,a,w,h,x,o=struct.unpack_from('<HBBBBI',data,pos)
            items[cp]=(a,w,h,x,o&255,data[o>>8:(o>>8)+w*h])
        missing=chars-set(items)
        if not missing:continue
        face=font(size)
        for cp in missing:
            items[cp]=(size,size,size,0,2 if idx else 1,glyph(chr(cp),size,face))
        keys=sorted(items,key=lambda cp:(cp%16,cp))
        body=bytearray(data[:2]+struct.pack('<17H',len(keys),*[sum(k%16==i for k in keys) for i in range(16)])+bytes(10*len(keys)))
        for i,cp in enumerate(keys):
            a,w,h,x,y,pixels=items[cp]
            struct.pack_into('<HBBBBI',body,36+10*i,cp,a,w,h,x,len(body)*256+y)
            body.extend(pixels)
        body.extend(bytes(-len(body)%16))
        blocks[idx]=body
    result=bytearray(b[:128])
    for i,block in enumerate(blocks):
        result.extend(block)
        if len(result)>=0x1000000:raise ValueError('System file too large')
        struct.pack_into('<I',result,4+i*4,len(result)|(u32(b,4+i*4)&0xff000000))
    return bytes(result)

def escape_fonts(locate,groups):
    wanted={c for changes in groups.values() for _,t in changes.values() for c in t}
    def native(c):
        try:
            raw=c.encode('cp932')
            return len(raw)==2 and (136<=raw[0]<=159 or 224<=raw[0]<=234)
        except UnicodeError:return False
    missing=sorted(c for c in wanted if '\u3400'<=c<='\u9fff' and not native(c))
    if not missing:return {},{}
    pool=[chr(cp) for cp in json.loads((HERE/'slots.json').read_bytes()) if chr(cp) not in wanted]
    if len(missing)>len(pool):raise ValueError('Insufficient free font slots')
    mapping=dict(zip(missing,pool))
    archive=locate('DATA.BIN').read_bytes()
    atlas=bytearray(part(archive,1198))
    if len(atlas)!=2097236 or part(part(archive,1466),72)!=atlas:raise ValueError('Font atlas mismatch')
    fw=bytearray(locate('ucs2jis.bin').read_bytes())
    rv=bytearray(locate('jis2ucs.bin').read_bytes())
    face=font(16)
    for char,alias in mapping.items():
        h,l=alias.encode('cp932')
        cell=(h-(131 if h<160 else 195))*192+l-64
        page,cell=divmod(cell,4096)
        code=struct.unpack_from('<H',fw,ord(alias)*2)[0]
        if not code or struct.unpack_from('<H',rv,code*2)[0]!=ord(alias):raise ValueError('Unexpected encoding map')
        struct.pack_into('<H',fw,ord(char)*2,code)
        struct.pack_into('<H',rv,code*2,ord(char))
        for k,v in enumerate(glyph(char,16,face)):
            x=cell%64*16+k%16;y=1023-cell//64*16-k//16
            p=(64,1048660)[page]+(y//8*128+x//8)*64+(y%8//4*2+x%8//4)*16+(x%4*4+y%4)//2
            shift=4*(y%2)
            atlas[p]=(atlas[p]&~(15<<shift))|(round(v/17)<<shift)
    return mapping,{'DATA.BIN#1198':atlas,'DATA.BIN#1466#72':atlas,'ucs2jis.bin':fw,'jis2ucs.bin':rv}
