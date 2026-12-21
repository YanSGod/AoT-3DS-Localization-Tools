"""Decode tiled 3DS image data to a Pillow image."""
import numpy as np
from PIL import Image

def decode(raw, w, h, fmt, flip=False):
    if fmt in (12,13):
        blocks = np.frombuffer(raw, '<u8').reshape(-1,fmt-11)
        word = blocks[:,-1]
        rgb = np.stack([(word >> n) & 255 for n in (56,48,40)],1).astype(int)
        differential = ((word >> 33) & 1).astype(bool)[:,None]
        a = rgb >> 3
        b = a + (rgb+4)%8-4
        base = np.stack([np.where(differential,t*8+t//4,s*17)
                         for t,s in ((a,rgb>>4),(b,rgb%16))],1)
        x = np.arange(16)%4
        y = np.arange(16)//4
        shift = 4*x+y
        data = word.astype('int64')[:,None]
        side = (np.where((data>>32)&1,y,x)>=2).astype(int)
        table = np.where(side,data>>34,data>>37)&7
        mods = np.array([[2,8],[5,17],[9,29],[13,42],[18,60],[24,80],[33,106],[47,183]])
        delta = mods[table,(data>>shift)&1]*(1-2*((data>>(shift+16))&1))
        pixels = np.empty((len(word),16,4),'uint8')
        pixels[:,:,:3] = (base[np.arange(len(word))[:,None],side]+delta[:,:,None]).clip(0,255)
        pixels[:,:,3] = 255 if fmt==12 else ((blocks[:,0,None].astype('int64')>>(4*shift))&15)*17
        array = pixels.reshape(h//8,w//8,2,2,4,4,4).transpose(0,2,4,1,3,5,6).reshape(h,w,4)
    else:
        if fmt in (0,1):
            px = np.frombuffer(raw,'u1').reshape(-1,4-fmt)[:,::-1]
        elif fmt in (4,5):
            v = np.frombuffer(raw,'<u2')
            px = np.stack([v>>8]*3+[v&255] if fmt==5 else [((v>>i)&15)*17 for i in (12,8,4,0)],1)
        else:
            v = np.frombuffer(raw,'u1')
            if fmt==11:
                v = np.stack([v&15,v>>4],1).reshape(-1)*17
            if fmt==8:
                px = np.stack([(v>>4)*17]*3+[(v&15)*17],1)
            elif fmt in (7,11):
                px = np.stack([np.full_like(v,255)]*3+[v],1)
            else:
                raise ValueError(fmt)
        array = px.astype('uint8').reshape(h//8,w//8,2,2,2,2,2,2,-1).transpose(0,2,4,6,1,3,5,7,8).reshape(h,w,-1)
    return Image.fromarray(array[::-1] if flip else array)
