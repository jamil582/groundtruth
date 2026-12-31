"""Land heights for the Nepal event: Copernicus 30 m elevation as one picture of terrarium tiles. Run from the repository root."""
import json,math,os,numpy as np,rasterio
from rasterio.merge import merge
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds
from PIL import Image
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CURL_CA_BUNDLE=os.environ.get('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt')
BOX=(85.112,27.888,85.1745,27.9665);ZS=(10,11,12);STEP=4  # heights are rounded to 4 m to keep the file small
P='/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{0}_00_E{1:03d}_00_DEM/Copernicus_DSM_COG_10_N{0}_00_E{1:03d}_00_DEM.tif'
tx=lambda lon,z:int((lon+180)/360*2**z);ty=lambda lat,z:int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**z)
lon=lambda x,z:x/2**z*360-180;lat=lambda y,z:math.degrees(math.atan(math.sinh(math.pi*(1-2*y/2**z))))
if __name__=='__main__':
  # bounds sit on the edges of the finest tiles, one tile wider than the picture on each side
  Z=ZS[-1];b=(lon(tx(BOX[0],Z)-1,Z),lat(ty(BOX[1],Z)+2,Z),lon(tx(BOX[2],Z)+2,Z),lat(ty(BOX[3],Z)-1,Z));e=1e-6
  a,t=merge([rasterio.open(P.format(n,m)) for n in(27,28) for m in(84,85)],bounds=(84.7,27.5,85.8,28.4));a=a[0];R=20037508.342789244;T=[];K=[]
  for z in ZS:
    for x in range(tx(b[0]+e,z),tx(b[2]-e,z)+1):
      for y in range(ty(b[3]-e,z),ty(b[1]+e,z)+1):
        s=2*R/2**z;o=np.zeros((256,256),'float32')
        reproject(a,o,src_transform=t,src_crs='EPSG:4326',dst_transform=from_bounds(-R+x*s,R-(y+1)*s,-R+(x+1)*s,R-y*s,256,256),dst_crs='EPSG:3857',resampling=Resampling.average if z<12 else Resampling.bilinear)
        assert o.min()>50,(z,x,y,o.min());v=np.round(o/STEP).astype(int)*STEP+32768;T.append(Image.fromarray(np.dstack([v//256,v%256,v*0]).astype('uint8')));K.append(f'{z}/{x}/{y}')
  A=Image.new('RGB',(2048,256*math.ceil(len(T)/8)));[A.paste(q,(i%8*256,i//8*256)) for i,q in enumerate(T)]
  f='site/img/events/nepal-dem.png';A.save(f,optimize=True);json.dump(K,open('site/events/nepal-dem.json','w'))
  print(len(T),'tiles',os.path.getsize(f)//1024,'KB',a.min(),a.max(),'bounds',[round(v,6) for v in b])
