# Terrain tiles (terrarium encoding) from the Copernicus 30 m elevation model.
import sys,os,json,math,numpy as np,rasterio
from rasterio.merge import merge
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds
from PIL import Image
import glob
a,t=merge([rasterio.open(f) for f in glob.glob('raw/dem/*.tif')],bounds=(-67.7,10.05,-66.2,10.98));a=np.maximum(a[0],0)
R=20037508.342789244;P=[];K=[]
tx=lambda lon,z:int((lon+180)/360*2**z);ty=lambda lat,z:int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**z)
for z in range(8,13):
  for x in range(tx(-67.22,z),tx(-66.65,z)+1):
    for y in range(ty(10.79,z),ty(10.42,z)+1):
      s=2*R/2**z;b=(-R+x*s,R-(y+1)*s,-R+(x+1)*s,R-y*s);o=np.zeros((256,256),'float32')
      reproject(a,o,src_transform=t,src_crs='EPSG:4326',dst_transform=from_bounds(*b,256,256),dst_crs='EPSG:3857',resampling=Resampling.bilinear if z>10 else Resampling.average)
      v=np.round(o)+32768;im=np.dstack([v//256,v%256,v*0]).astype('uint8');P.append(Image.fromarray(im));K.append(f'{z}/{x}/{y}')
# One picture, eight tiles across, plus the list of tile names in the same order.
A=Image.new('RGB',(2048,256*math.ceil(len(P)/8)))
for i,q in enumerate(P):A.paste(q,(i%8*256,i//8*256))
A.save(sys.argv[1]+'/img/dem.png',optimize=True);json.dump(K,open(sys.argv[1]+'/data/dem.json','w'))
print(len(P),'tiles',os.path.getsize(sys.argv[1]+'/img/dem.png')//1024,'KB max',a.max())
