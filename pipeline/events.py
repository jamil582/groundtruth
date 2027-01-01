"""Before and after pictures for the events. 2026: Vantor Open Data. 2021-2025: Maxar Open Data (both CC BY-NC 4.0) and Copernicus Sentinel-2. Run from the repository root."""
import io,json,math,os,sys,numpy as np,rasterio
from concurrent.futures import ThreadPoolExecutor as T
from rasterio.windows import Window,from_bounds
from rasterio.transform import from_bounds as grid
from rasterio.warp import transform_bounds,reproject,Resampling
from PIL import Image
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='30',CURL_CA_BUNDLE=os.environ.get('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt')
OUT='site/img/events'
# box: west, south, east, north. gamma below 1 brightens. spots: centre, width in degrees.
EV={
 'derna':{'maxar':'Libya-Floods-Sept-2023','tiles':['34/120200213130','34/120200213131','34/120200213132','34/120200213133'],'pre':'2023-07-01/105005005ADE7C00','post':'2023-09-13/10500100363D0900','box':(22.612,32.7415,22.662,32.7785),'px':1350,'gamma':(0.8,0.8),
  'spots':{'mouth': (22.6485,32.7665,0.0075),'centre': (22.64,32.762,0.0075),'valley': (22.635,32.757,0.0075)}},
 'valencia':{'maxar':'Floods-Spain-Oct24','tiles':['30/120020121231','30/120020121233','30/120020121320','30/120020121322','30/120020121323'],'pre':'2024-10-26/105001003E84F500','post':'2024-10-31/10300101074E6F00','box':(-0.445,39.404,-0.39,39.446),'px':1300,'gamma':(0.8,0.8),
  'spots':{'bridge': (-0.4155,39.4265,0.007),'railway': (-0.4185,39.4325,0.007),'fields': (-0.4035,39.414,0.007)}},
 'losangeles':{'maxar':'WildFires-LosAngeles-Jan-2025','tiles':['11/031311103030','11/031311103031','11/031311103032','11/031311103033','11/031311103120','11/031311103122'],'pre':'2025-01-01/10400100A17E8600','post':'2025-01-14/10400100A07CE400','box':(-118.143,34.163,-118.085,34.207),'px':1300,'gamma':(0.8,0.8),
  'spots':{'north': (-118.131,34.197,0.006),'west': (-118.138,34.19,0.006),'east': (-118.115,34.186,0.006)}},
 'antakya':{'maxar':'Kahramanmaras-turkey-earthquake-23','tiles':['37/031133023302','37/031133023303','37/031133023320','37/031133023321'],'pre':'2022-12-22/10300100DF6BFE00','post':'2023-02-11/10300100E18CB600','box':(36.1395,36.201,36.1675,36.222),'px':1300,'gamma':(0.8,0.8),
  'spots':{'oldtown': (36.1575,36.2045,0.0045),'towers': (36.1545,36.2085,0.0045),'north': (36.156,36.214,0.0045)}},
 'jamaica':{'maxar':'Hurricane-Melissa-Oct-2025','tiles':['18/033113202223','18/033113202232','18/033113220001'],'pre':'2022-10-13/104001007D5F5100','post':'2025-11-03/103001011ED56500','box':(-77.9655,18.066,-77.93,18.1),'px':1300,'gamma':(0.8,0.8),
  'spots':{'hill': (-77.9615,18.0955,0.005),'coast': (-77.9625,18.082,0.005),'estate': (-77.962,18.079,0.005)}},
 'tonga':{'maxar':'tonga-volcano21','tiles':['01/300222100202','01/300222100203','01/300222100212','01/300222100220','01/300222100221','01/300222100222','01/300222100223','01/300222100230','01/300222100232'],'pre':'2021-03-27/10300100BC131900','post':'2022-01-17/10300100CC09BB00','box':(-175.425,-20.57,-175.355,-20.52),'px':1300,'gamma':(0.8,0.8),
  'spots':{'west': (-175.404,-20.55,0.018),'east': (-175.382,-20.537,0.018)}},
 'lapalma':{'s2':'28RBS','pre':'S2B_28RBS_20210826_1_L2A','post':'S2B_28RBS_20220103_0_L2A','box':(-17.945,28.575,-17.83,28.65),'px':1120,'gamma':(.8,.8),'spotpx':800,
  'spots':{'neighbourhoods': (-17.895,28.613,0.05),'coast': (-17.914,28.605,0.05)}},
 'pakistan':{'s2':'42RUQ','pre':'S2A_42RUQ_20210905_0_L2A','post':'S2A_42RUQ_20220910_0_L2A','box':(67.43,26.35,67.98,27.03),'px':1050,'gamma':(.8,.8),'spotpx':800,
  'spots':{'johi': (67.61,26.69,0.09),'lake': (67.69,26.47,0.09),'dadu': (67.79,26.79,0.09)}},
 'portoalegre':{'s2':'22JDM','pre':'S2A_22JDM_20240418_0_L2A','post':'S2B_22JDM_20240506_0_L2A','box':(-51.33,-30.08,-51.1,-29.87),'px':1250,'gamma':(.8,.8),'spotpx':800,
  'spots':{'airport': (-51.175,-29.992,0.055),'eldorado': (-51.305,-29.995,0.045),'canoas': (-51.205,-29.915,0.055)}},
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
def part(url,box,W,H):
  """One UTM tile, read at about the output size and warped to longitude and latitude. Zeros where it has no data."""
  out=np.zeros((3,H,W),'uint8')
  with rasterio.open('/vsicurl/https://'+url) as d:
    u=transform_bounds('EPSG:4326',d.crs,*box);b=d.bounds;l,s,r,n=max(u[0],b.left),max(u[1],b.bottom),min(u[2],b.right),min(u[3],b.top)
    if l>=r or s>=n:return out
    w=from_bounds(l,s,r,n,d.transform);k=max(1,(u[2]-u[0])/W/d.res[0]);h2,w2=max(1,round(w.height/k)),max(1,round(w.width/k))
    a=d.read([1,2,3],window=w,out_shape=(3,h2,w2),resampling=Resampling.average)
    reproject(a,out,src_transform=grid(l,s,r,n,w2,h2),src_crs=d.crs,dst_transform=grid(*box,W,H),dst_crs='EPSG:4326',src_nodata=0,dst_nodata=0,resampling=Resampling.bilinear)
  return out
def urls(e,sid):
  if 's2' in e:t,d=e['s2'],sid.split('_')[2];return [f'sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{t[:2]}/{t[2]}/{t[3:]}/{d[:4]}/{int(d[4:6])}/{sid}/TCI.tif']
  return [f"maxar-opendata.s3.amazonaws.com/events/{e['maxar']}/ard/{t}/{sid}-visual.tif" for t in e['tiles']]
def crop(e,sid,box,W,H):
  if 'src' in e:return vantor(e['src'],sid,box,W,H)
  out=np.zeros((3,H,W),'uint8')
  for p in T(8).map(lambda u:part(u,box,W,H),urls(e,sid)):out=np.where(out.sum(0)==0,p,out)
  return np.moveaxis(out,0,2)
def vantor(ev,sid,box,W,H):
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
  i,k=j;e=EV[i];g=e['gamma'][k=='post'];wide=crop(e,e[k],e['box'],*size(e['box'],e['px']));c=curve(wide);r=[save(tone(wide,c,g),f'{OUT}/{i}-{k}.jpg')]
  for n,(x,y,w) in e['spots'].items():
    b=spot(x,y,w);a=crop(e,e[k],b,*size(b,e.get('spotpx',1200)));r.append(save(tone(a,curve(a) if k=='pre' and e.get('haze') else c,g),f'{OUT}/{i}-{n}-{k}.jpg',300000))
  return i,k,r,f'{(wide.sum(2)==0).mean():.3f} empty'
if __name__=='__main__':
  os.makedirs(OUT,exist_ok=True)
  for r in T(4).map(one,[(i,k) for i in EV if len(sys.argv)<2 or i in sys.argv[1:] for k in('pre','post')]):print(*r)
