"""Render colour-matched before and after images. Pass `wide` to redo only the coast overview."""
from sat import crop
import numpy as np,json
from scipy.ndimage import distance_transform_edt as edt,binary_dilation,gaussian_filter
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as T
W,S,E,N=-67.06,10.575,-66.81,10.63
PRE=['B120001100513B10','B160001100FF4510','B130001101BE2A00'];POST=['B140001100B5C710','B140001100B5CA10','B140001100B5C810']
box=(W,S,E,N)
def curve(sid):
  a=crop(sid,box,2000,448).astype(float);m=a.sum(2)>0;p=a[m]
  lo=np.percentile(p,.7,axis=0);u=p[(p[:,0]>p[:,2]*.82)&(p.min(1)<235)];hi=np.percentile(u,99.6,axis=0);return lo,hi
POSTW=['B1600011017A8610']+POST;C=dict(zip(PRE+POSTW,T(6).map(curve,PRE+POSTW)))
def tone(a,sid):
  lo,hi=C[sid];m=binary_dilation(a.sum(2)<24,iterations=3);x=np.clip((a-lo)/(hi-lo),0,1.15);x=np.clip(x,0,1.1)**.8*.94;x=np.clip(x,0,1)
  g=x.mean(2,keepdims=True);x=np.clip(g+(x-g)*1.12,0,1);x=np.array([10,34,38])/255+x*(1-np.array([10,34,38])/255);o=(x*255).astype('uint8');o=np.maximum(o,1);o[m]=0;return o
def mos(ids,b,w,h):
  o=np.zeros((h,w,3),'uint8')
  for i in ids:
    a=tone(crop(i,b,w,h).astype(float),i);m=a.sum(2)>0;k=np.clip(edt(np.pad(m,1))[1:-1,1:-1]/(w/45),0,1);k=np.where(o.sum(2)>0,k,1.)*m;k=k[...,None];o=(a*k+o*(1-k)).astype('uint8')
  return o
def save(a,n,q):
  m=a.sum(2)==0
  a=a.copy();a[m]=(10,34,38);Image.fromarray(a).save(f'site/img/{n}.jpg',quality=q,optimize=True,progressive=True);return round(float(m.mean()),3)
SEA=np.array([10,34,38])
from scipy.ndimage import distance_transform_edt as edt
def feather(a,n,q,r):
  f=a.astype(float);sea=np.clip((f[...,2]-f[...,0]-8)/30,0,1)*np.clip((130-f.mean(2))/50,0,1);sea=gaussian_filter(sea,6)[...,None]*.62;a=f*(1-sea)+np.array([12,46,54])*sea*(a.sum(2)>0)[...,None]
  m=np.pad(a.sum(2)>0,1);d=edt(m)[1:-1,1:-1];k=np.clip(d/r,0,1)[...,None];k=k*k*(3-2*k)
  Image.fromarray((a*k+SEA*(1-k)).astype('uint8')).save(f'site/img/{n}.jpg',quality=q,optimize=True,progressive=True)
if __name__=='__main__':
  k=5;dx=(E-W)/k;jobs=[]
  for i in range(k):
    for t,ids in(('pre',PRE),('post',POST)):
      if (t,i)!=('pre',3):jobs.append((ids,(W+i*dx,S,W+(i+1)*dx,N),2400,2688,f'{t}{i}',80))
  for s in json.load(open('pipeline/sites.json')):
    b=(s['c'][0]-.0036,s['c'][1]-.0027,s['c'][0]+.0036,s['c'][1]+.0027)
    for t in('pre','post'):
      if s[t]:jobs.append(([s[t]],b,2000,1526,f"{s['id']}-{t}",82))
  import sys
  if 'wide' not in sys.argv:list(T(4).map(lambda j:save(mos(*j[:4]),j[4],j[5]),jobs))
  list(T(2).map(lambda x:feather(mos(x[1],(-67.17,10.47,-66.70,10.74),4000,2337),x[0]+'-wide',80,230),(('pre',PRE),('post',POSTW))))
  for s in json.load(open('pipeline/sites.json')):
    Image.open(f"site/img/{s['id']}-post.jpg").crop((600,440,1400,1040)).resize((216,162),Image.LANCZOS).save(f"site/img/t-{s['id']}.jpg",quality=80)
