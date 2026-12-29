import rasterio,os,numpy as np
from rasterio.windows import Window
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='30',CURL_CA_BUNDLE=os.environ.get('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt',GDAL_CACHEMAX='512')
P='/vsicurl/https://vantor-opendata.s3.amazonaws.com/events/Venezuela-Earthquake-Jun-2026/%s.tif'
def crop(sid,box,W,H):
  """RGB uint8 array for a lon/lat box resampled to WxH; black where no data."""
  out=np.zeros((H,W,3),'uint8')
  with rasterio.open(P%sid) as d:
    t=d.transform;x0,y1=t.c,t.f;rx,ry=t.a,-t.e
    c0,c1=(box[0]-x0)/rx,(box[2]-x0)/rx;r0,r1=(y1-box[3])/ry,(y1-box[1])/ry
    a0,a1=max(c0,0),min(c1,d.width);b0,b1=max(r0,0),min(r1,d.height)
    if a1<=a0 or b1<=b0:return out
    ox0,ox1=round((a0-c0)/(c1-c0)*W),round((a1-c0)/(c1-c0)*W);oy0,oy1=round((b0-r0)/(r1-r0)*H),round((b1-r0)/(r1-r0)*H)
    if ox1<=ox0 or oy1<=oy0:return out
    a=d.read([1,2,3],window=Window(a0,b0,a1-a0,b1-b0),out_shape=(3,oy1-oy0,ox1-ox0),resampling=rasterio.enums.Resampling.average)
    out[oy0:oy1,ox0:ox1]=np.moveaxis(a,0,2)
  return out
