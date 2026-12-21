import numpy as np
x=np.arange(16)%4
y=np.arange(16)//4
j=x*4+y
mod=np.array([[a,b,-a,-b] for a,b in [(2,8),(5,17),(9,29),(13,42),(18,60),(24,80),(33,106),(47,183)]])
def etc(p):
 # p is a batch of 4x4 blocks. Optimize the two partitions independently.
 rgb=p[:,:,:3].astype('float32');a=p[:,:,3:4].astype('float32')/255
 best=np.full(len(p),1e20);bits=np.zeros(len(p),'uint64')
 for flip in [0,1]:
  err=np.zeros(len(p));word=np.full(len(p),flip<<32,'uint64')
  for side in [0,1]:
   ids=np.where(((y if flip else x)>=2)==side)[0]
   weight=a[:,ids];c=rgb[:,ids]
   base=np.clip(np.rint((weight*c).sum(1)/np.maximum(weight.sum(1),.01)/17),0,15).astype('uint64')
   word|=base[:,0]<<(60-4*side)|base[:,1]<<(52-4*side)|base[:,2]<<(44-4*side)
   delta=np.clip(base[:,None,None,:].astype('float32')*17+mod.astype('float32')[None,:,:,None],0,255)
   diff=(delta[:,:,:,None,:]-c[:,None,None,:,:])
   cost=(diff*diff).sum(-1)
   tab=(cost.min(2)*weight[:,None,:,0]).sum(-1)
   t=tab.argmin(1);idx=cost[np.arange(len(c)),t].argmin(1)
   err+=tab.min(1);word|=t.astype('uint64')<<(37-3*side)
   word|=(((idx&1)<<j[ids])|((idx>>1)<<(j[ids]+16))).sum(1).astype('uint64')
  good=err<best;bits[good]=word[good];best[good]=err[good]
 return bits
def encode(q,base,f,d):
 w,h=q.size
 if f in [12,13]:
  def blocks(im):return np.asarray(im).reshape(h//8,2,4,w//8,2,4,4).transpose(0,3,1,4,2,5,6).reshape(-1,16,4)
  p=blocks(q);prev=blocks(base);sel=np.where((p!=prev).any((1,2)))[0]
  bb=np.frombuffer(d,'<u8').copy().reshape(-1,f-11)
  for z in range(0,len(sel),512):
   ind=sel[z:z+512];b=p[ind]
   bb[ind,-1]=etc(b)
   if f==13:bb[ind,0]=((((b[:,:,3].astype('uint64')+8)//17)<<(4*j).astype('uint64'))).sum(1)
  return bb.tobytes()
 p=np.asarray(q).reshape(h//8,2,2,2,w//8,2,2,2,4).transpose(0,4,1,5,2,6,3,7,8).reshape(-1,4)
 if f==1:return p[:,2::-1].tobytes()
 if f==7:return p[:,3].tobytes()
 if f==8:return ((p[:,0]&240)|(p[:,3]>>4)).tobytes()
 if f==11:return ((p[::2,3]>>4)|(p[1::2,3]&240)).tobytes()
 if f==0:return p[:,::-1].tobytes()
 if f==5:return p[:,[3,0]].tobytes()
 if f==4:return (((p.astype('uint16')+8)//17<<np.array([12,8,4,0],'uint16')).sum(1)).astype('<u2').tobytes()
 raise ValueError(f)
