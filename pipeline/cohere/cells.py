import json,random,os,sys,numpy as np
sys.path.insert(0,'.')
from sat import crop
from img import tone
from PIL import Image,ImageDraw
from shapely.geometry import shape,Point
from concurrent.futures import ThreadPoolExecutor as T
import math
PRE=['B160001100FF4510','B130001101BE2A00','B120001100513B10'];POST=['B140001100B5C810','B140001100B5CA10','B140001100B5C710']
S=json.load(open('sites.json'));F=json.load(open('raw/val.geojson'))['features'];C=[];seen=set()
for f in F:
  p=f['properties']
  if p['area'] not in('catia_la_mar','la_guaira','caraballeda'):continue
  g=shape(f['geometry']);c=g.centroid
  if not(-67.06<c.x<-66.81 and 10.575<c.y<10.63):continue
  m2=g.area*111320*110600*math.cos(math.radians(10.6));k=(round(c.x,5),round(c.y,5))
  if m2<1200 or k in seen:continue
  seen.add(k);h=g.geoms[0] if g.geom_type=='MultiPolygon' else g
  C.append({'id':f"{p['project_id']}-{p['task_id']}",'c':[c.x,c.y],'ring':[list(q) for q in h.exterior.coords],'share':p['damaged_share'],'n':p['total_validators'],'ok':p['verdict']=='accepted','area':p['area'],'m2':round(m2),
   'site':next((s['id'] for s in S if abs(c.x-s['c'][0])<=.0036 and abs(c.y-s['c'][1])<=.0027),None)})
print(len(C),sorted({c['m2']//100 for c in C})[:12],sum(c['ok'] for c in C))
os.makedirs('chips',exist_ok=True);R=.00058
def chip(c):
  x,y=c['c'];b=(x-R,y-R*.98,x+R,y+R*.98)
  for t,ids in(('pre',PRE),('post',POST)):
    fn=f"chips/{c['id']}-{t}.jpg"
    for i in ids:
      a=crop(i,b,512,512)
      if (a.sum(2)<24).mean()<.02:
        im=Image.fromarray(tone(a.astype(float),i));d=ImageDraw.Draw(im)
        d.line([((q[0]-b[0])/(2*R)*512,(b[3]-q[1])/(b[3]-b[1])*512) for q in c['ring']],fill=(255,0,200),width=2);im.save(fn,quality=90);c[t]=fn;break
  return c
random.seed(7);pos=[c for c in C if c['share']>=.65 and c['n']>=5];neg=[c for c in C if c['share']<=.1 and c['n']>=5];random.shuffle(pos);random.shuffle(neg);print('strong',len(pos),len(neg))
E1=[c for c in T(8).map(chip,pos[:260]+neg[:260]) if 'pre' in c and 'post' in c]
P=[c for c in E1 if c['share']>=.5];N=[c for c in E1 if c['share']<.5];k=min(len(P),len(N),160);print('both images',len(P),len(N))
ev=[{**c,'split':'dev' if i<30 else 'test'} for L in(P[:k],N[:k]) for i,c in enumerate(L)]
json.dump(ev,open('eval.json','w'))
ST=list(T(8).map(chip,[c for c in C if c['site']]));json.dump([c for c in ST if 'post' in c],open('sitecells.json','w'));print('site cells',len(ST),sum('pre' in c for c in ST))
