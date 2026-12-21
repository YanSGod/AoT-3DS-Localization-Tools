"""Optional local OCR. Pass the two ONNX model paths as arguments."""
from pathlib import Path
import argparse, json, hashlib
import onnxruntime as ort, numpy as np, cv2
q=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('detector',type=Path)
p.add_argument('recognizer',type=Path)
args=p.parse_args()
opt=ort.SessionOptions()
opt.intra_op_num_threads=2
opt.inter_op_num_threads=1
rec=ort.InferenceSession(str(args.recognizer),opt,providers=['CPUExecutionProvider'])
det=ort.InferenceSession(str(args.detector),opt,providers=['CPUExecutionProvider'])

chars=['']+rec.get_modelmeta().custom_metadata_map['character'].splitlines()+[' ']
cv2.setNumThreads(1)
def recognize(a):
 h,w=a.shape[:2]
 width=max(32,min(768,round(48*w/h)))
 x=cv2.resize(a,(width,48)).astype('float32')/127.5-1
 x=np.pad(x,((0,0),(0,(-width)%8),(0,0)))
 p=rec.run(None,{rec.get_inputs()[0].name:x.transpose(2,0,1)[None]})[0][0]
 ids=p.argmax(1)
 pick=[i for i,k in enumerate(ids) if k and (not i or k!=ids[i-1])]
 if not pick:return '',0
 return ''.join(chars[ids[i]] for i in pick).strip(),float(np.mean([p[i,ids[i]] for i in pick]))
def scan(f):
 a=cv2.imdecode(np.fromfile(f,np.uint8),-1)
 if a.shape[2]==4:
  alpha=a[:,:,3:]/255.
  a=(a[:,:,:3]*alpha+80*(1-alpha)).astype('uint8')
 h,w=a.shape[:2]
 if h<8 or w<12:return ''
 if w>=h*1.6 and h<=64:
  t,s=recognize(a)
  if s>.86 and len(t)>=2 and re.search('[ぁ-ヿ一-鿿]',t):return t
 scale=min(384/max(h,w),max(1,128/min(w,h)))
 H,W=[max(32,round(i*scale/32)*32) for i in (h,w)]
 x=cv2.resize(a,(W,H)).astype('float32')
 x=(x/255-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)
 y=det.run(None,{det.get_inputs()[0].name:x.transpose(2,0,1)[None]})[0][0,0]
 n,l,stats,c=cv2.connectedComponentsWithStats((y>.32).astype('uint8'))
 out=[]
 for i,(x0,y0,b,k,area) in enumerate(stats[1:],1):
  if area<18 or b<5 or k<3 or y[l==i].mean()<.49:continue
  m=max(2,k*.45)
  roi=a[max(0,int((y0-m)*h/H)):int((y0+k+m)*h/H)+1,max(0,int((x0-m)*w/W)):int((x0+b+m)*w/W)+1]
  if min(roi.shape[:2])<3:continue
  t,s=recognize(roi)
  if s>.78 and re.search('[ぁ-ヿ一-鿿]',t):out.append(t)
 return '\n'.join(out)
import re
items=[]
for g in ['CHAIN','MNZ','JFS']:
 if not (q/(g+'.js')).exists():continue
 for r in json.loads((q/(g+'.js')).read_text().split('=',1)[1].strip()[:-1]):
  if r.get('image'):items.append((r['priority'],g+'/'+r['id'],r['image']))
if not items:raise SystemExit('Extract textures with --pictures first')
cache={};out={}
for i,(_,key,path) in enumerate(sorted(items,reverse=True)):
 if path not in cache:cache[path]=scan(q/path)
 if cache[path]:out[key]=cache[path]
 if i%500==0:print(i,len(out),flush=True)
(q/'ocr.js').write_text('window.ocr='+json.dumps(out,ensure_ascii=True)+';\n',encoding='ascii')
print(len(cache),len(out))
