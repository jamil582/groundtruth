# Globe picture: Natural Earth II relief (public domain), warped to Web Mercator and toned to the page's palette.
import sys,glob,numpy as np,rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds
from PIL import Image
R=20037508.342789244;n=4096
with rasterio.open(glob.glob('raw/ne/**/*.tif',recursive=True)[0]) as s:
  o=np.zeros((3,n,n),'uint8');reproject(rasterio.band(s,[1,2,3]),o,src_crs='EPSG:4326',src_transform=s.transform,dst_transform=from_bounds(-R,-R,R,R,n,n),dst_crs='EPSG:3857',resampling=Resampling.bilinear)
a=np.moveaxis(o,0,2).astype('float32')/255
water=np.clip((a[...,2]-a[...,0]-.02)*9,0,1)[...,None]  # blue well above red
l=(a@[.3,.59,.11])[...,None];land=(l*.35+a*.65);land=np.clip((land-.42)*1.15,0,1)**1.12
land=land*np.array([.80,.86,.74])+np.array([.055,.12,.115])
sea=np.array([10,34,38])/255*(1+(l-.68)*1.6)
im=(np.clip(land*(1-water)+sea*water,0,1)*255).astype('uint8');Image.fromarray(im).save(sys.argv[1],quality=80,optimize=True,progressive=True)
