"""Fetch place names from OpenFreeMap vector tiles (OpenStreetMap data)."""
import math,json,urllib.request as u,mapbox_vector_tile as M
from concurrent.futures import ThreadPoolExecutor as T
B=(-67.06,10.575,-66.81,10.63);Z=14
tp=json.load(u.urlopen(u.Request('https://tiles.openfreemap.org/planet',headers={'User-Agent':'Mozilla/5.0'})))['tiles'][0]
def tx(lo,la):n=2**Z;return (lo+180)/360*n,(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
x0,y1=tx(B[0],B[1]);x1,y0=tx(B[2],B[3])
def g(k):
  x,y=k;b=u.urlopen(u.Request(tp.format(z=Z,x=x,y=y),headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
  import gzip
  if b[:2]==b'\x1f\x8b':b=gzip.decompress(b)
  def tr(px,py,e=4096):
    n=2**Z;X=(x+px/e)/n;Y=(y+py/e)/n;return [round(X*360-180,6),round(math.degrees(math.atan(math.sinh(math.pi*(1-2*Y)))),6)]
  o=[]
  d=M.decode(b,default_options={'y_coord_down':True})
  def c(v):return tr(*v) if not isinstance(v[0],(list,tuple)) else [c(w) for w in v]
  for l in('place','poi','transportation','transportation_name','aerodrome_label','water_name','water'):
    for f in d.get(l,{}).get('features',[]):o.append({'l':l,'p':f['properties'],'g':{'type':f['geometry']['type'],'coordinates':c(f['geometry']['coordinates'])}})
  return o
ks=[(x,y) for x in range(int(x0),int(x1)+1) for y in range(int(y0),int(y1)+1)];print(len(ks))
A=sum(T(6).map(g,ks),[]);json.dump(A,open('raw/osm.json','w'))
