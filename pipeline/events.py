"""Before and after pictures for the 2026 events, from Vantor Open Data (CC BY-NC 4.0). Run from the repository root."""
import io,json,math,os,sys,numpy as np,rasterio
from concurrent.futures import ThreadPoolExecutor as T
from rasterio.windows import Window
from PIL import Image
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='30',CURL_CA_BUNDLE=os.environ.get('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt')
OUT='site/img/events'
# box: west, south, east, north. gamma below 1 brightens. spots: centre, width in degrees.
EV={
 'nepal':{'src':'Nepal-Flooding-Aug-2026','pre':'B160001100CDB210','post':'B030001100EF5510','box':(85.112,27.888,85.1745,27.9665),'px':1100,'gamma':(.8,.8),
  'spots':{'bazaar':(85.1475,27.9225,.0075),'weir':(85.1705,27.9622,.0075),'solar':(85.138,27.8925,.0075)}},
 'colombia':{'src':'Colombia-Earthquake-Aug-2026','pre':'B0300011007CD410','post':'B110001101025510','box':(-75.712,4.795,-75.672,4.826),'gamma':(.8,.85),'haze':True,'px':1520,
  'spots':{'park':(-75.6888,4.8138,.0026),'viaduct':(-75.6888,4.8112,.0026),'south':(-75.6862,4.8088,.0026)}},
 'bordeaux':{'src':'Bordeaux-France-Wildfire-July-2026','pre':'B13000110028C410','post':'B160001101B07110','box':(-1.1185,44.838,-1.045,44.898),'px':1080,'gamma':(.8,.8),
  'spots':{'west':(-1.1025,44.8575,.006),'north':(-1.0875,44.8875,.006),'road':(-1.108,44.85,.006)}},
 'madagascar':{'src':'Typhoon-Gezani-Feb-2026','pre':'B150001101A36400','post':'B140001100103610','box':(49.365,-18.178,49.4125,-18.132),'px':1280,'gamma':(.85,.65),
  'spots':{'canal':(49.395,-18.165,.005),'inland':(49.38,-18.16,.005),'stadium':(49.385,-18.145,.005)}},
 'spokane':{'src':'Spokane-Washington-Wildfire-Aug-2026','pre':'B040001100002710','post':'B050001100414A10','box':(-117.548,47.686,-117.455,47.739),'px':1300,'gamma':(.8,.8),
  'spots':{'north':(-117.4935,47.7225,.005),'pines':(-117.4935,47.7165,.005),'east':(-117.4785,47.7225,.005)}}}
def crop(ev,sid,box,W,H):
  out=np.zeros((H,W,3),'uint8')
  with rasterio.open(f'/vsicurl/https://vantor-opendata.s3.amazonaws.com/events/{ev}/{sid}.tif') as d:
    t=d.transform;c0,c1=(box[0]-t.c)/t.a,(box[2]-t.c)/t.a;r0,r1=(box[3]-t.f)/t.e,(box[1]-t.f)/t.e
    a0,a1,b0,b1=max(c0,0),min(c1,d.width),max(r0,0),min(r1,d.height)
    if a1<=a0 or b1<=b0:return out
    x0,x1=round((a0-c0)/(c1-c0)*W),round((a1-c0)/(c1-c0)*W);y0,y1=round((b0-r0)/(r1-r0)*H),round((b1-r0)/(r1-r0)*H)
    out[y0:y1,x0:x1]=np.moveaxis(d.read([1,2,3],window=Window(a0,b0,a1-a0,b1-b0),out_shape=(3,y1-y0,x1-x0),resampling=rasterio.enums.Resampling.average),0,2)
  return out
def curve(a):
  p=a[a.sum(2)>0].astype(float);lo=np.percentile(p,.5,0);u=p[p.min(1)<225];return lo,np.percentile(u,99.3,0)
def tone(a,c,g):
  lo,hi=c;x=np.clip((a-lo)/(hi-lo),0,1)**g;m=x.mean(2,keepdims=True);x=np.clip(m+(x-m)*1.08,0,1)*.96
  o=(np.array([10,34,38])*(1-x)*.55+x*255).clip(0,255).astype('uint8');o[a.sum(2)==0]=(10,34,38);return o
def save(a,f,cap=480000):
  im=Image.fromarray(a)
  while True:
    for q in range(86,68,-4):
      b=io.BytesIO();im.save(b,'JPEG',quality=q,optimize=True,progressive=True)
      if b.tell()<cap:open(f,'wb').write(b.getvalue());return im.size,q,b.tell()//1024
    im=im.resize((round(im.width*.92),round(im.height*.92)),Image.LANCZOS)
def corners(b):return [[b[0],b[3]],[b[2],b[3]],[b[2],b[1]],[b[0],b[1]]]
def size(b,W):return W,round(W*(b[3]-b[1])/((b[2]-b[0])*math.cos(math.radians((b[1]+b[3])/2))))
def spot(x,y,w):h=w*.75*math.cos(math.radians(y));return tuple(round(v,6) for v in (x-w/2,y-h/2,x+w/2,y+h/2))
def one(j):
  i,k=j;e=EV[i];g=e['gamma'][k=='post'];wide=crop(e['src'],e[k],e['box'],*size(e['box'],e['px']));c=curve(wide);r=[save(tone(wide,c,g),f'{OUT}/{i}-{k}.jpg')]
  for n,(x,y,w) in e['spots'].items():
    b=spot(x,y,w);a=crop(e['src'],e[k],b,*size(b,1200));r.append(save(tone(a,curve(a) if k=='pre' and e.get('haze') else c,g),f'{OUT}/{i}-{n}-{k}.jpg',300000))
  return i,k,r,f'{(wide.sum(2)==0).mean():.3f} empty'
if __name__=='__main__':
  os.makedirs(OUT,exist_ok=True)
  for r in T(4).map(one,[(i,k) for i in EV if len(sys.argv)<2 or i in sys.argv[1:] for k in('pre','post')]):print(*r)
