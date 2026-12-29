"""Turn the raw downloads into the small JSON files the map loads."""
import json,zipfile,io,shapefile,openpyxl,math,datetime,warnings
from shapely.geometry import shape,mapping,Point,box as Box
from shapely.ops import unary_union
warnings.simplefilter('ignore')
B=Box(-67.06,10.575,-66.81,10.63);inb=lambda p:B.contains(Point(p));r5=lambda c:[round(c[0],5),round(c[1],5)]
def w(n,o):json.dump(o,open(f'site/data/{n}.json','w'),ensure_ascii=False,separators=(',',':'))
z=zipfile.ZipFile('raw/adm.zip');n=[x for x in z.namelist() if 'admin3' in x and x.endswith('json')][0]
adm=[f for f in json.load(z.open(n))['features'] if str(f['properties'].get('adm3_srcid','')).startswith('VE24')]
P={f['properties']['adm3_srcid']:(f['properties']['adm3_name'],shape(f['geometry'])) for f in adm}
print(len(P),[v[0] for v in P.values()])
def parish(p):
  q=Point(p);k=min(P,key=lambda k:P[k][1].distance(q));return k
# crowd-checked areas
A=[];
for f in json.load(open('raw/val.geojson'))['features']:
  p=f['properties']
  if p['area'] in('catia_la_mar','la_guaira','caraballeda'):
    g=shape(f['geometry']);c=g.centroid
    if inb((c.x,c.y)):
      gs=g.geoms if g.geom_type=='MultiPolygon' else [g]
      A.append((p,c,[[r5(q) for q in h.simplify(.000004).exterior.coords] for h in gs]))
w('areas',{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'ok':int(p['verdict']=='accepted'),'d':p['damaged'],'n':p['total_validators'],'s':p['sources'],'par':P[parish((c.x,c.y))][0]},'geometry':{'type':'MultiPolygon','coordinates':[[h] for h in hs]}} for p,c,hs in A]})
print('areas',len(A),sum(p['verdict']=='accepted' for p,_,_ in A))
# road reports
R=[]
for f,d in(('roads0629.zip','2026-06-29'),('roads0701.zip','2026-07-01'),('roads0815.zip','2026-08-15')):
  z=zipfile.ZipFile('raw/'+f);b=[x[:-4] for x in z.namelist() if x.endswith('.shp') and not x.startswith('__')][0]
  for x in shapefile.Reader(shp=io.BytesIO(z.read(b+'.shp')),dbf=io.BytesIO(z.read(b+'.dbf'))).shapeRecords():
    p=x.shape.points[0]
    if inb(p):R.append({'c':r5(p),'date':d,'type':(x.record.as_dict().get('damagetype') or 'road_blockage').replace('_',' '),'loc':x.record.as_dict().get('location')})
w('roads',R);print(R)
# health
wb=openpyxl.load_workbook('raw/health.xlsx',data_only=True)
co={r[1].strip():(r[3],r[2]) for r in wb['coordenadas'].iter_rows(min_row=2,values_only=True) if r[1]}
M=list(wb['Disponibilidad de medicamentos'].iter_rows(values_only=True));H=[]
for c in range(1,17):
  nm=M[1][c].strip();v=[r[c] for r in M[2:] if r[c] in('Total','Parcial','Inexistente')]
  if nm in co and inb(co[nm]):H.append({'name':nm,'c':r5(co[nm]),'full':v.count('Total'),'part':v.count('Parcial'),'none':v.count('Inexistente'),'n':len(v),'out':[r[0] for r in M[2:] if r[c]=='Inexistente']})
w('health',H);print([(h['name'],h['c'],h['full'],h['part'],h['none']) for h in H]);print(H[1]['out'])
# needs
T={'Búsqueda y rescate':'Search and rescue','Refugio':'Shelter','Rastreo y reunificación familiar':'Family tracing and reunification','Salud':'Health care','Agua segura':'Safe water','Seguridad alimentaria':'Food','Acceso a electricidad':'Electricity','Asistencia psicosocial y psicológica':'Mental health support','Saneamiento e higiene':'Sanitation and hygiene','Productos no alimentarios':'Household goods'}
s=openpyxl.load_workbook('raw/rna.xlsx',data_only=True)['Sheet 1'];L=list(s.iter_rows(values_only=True));h=next(r for r in L if 'priority_needs_first' in r);N={};miss=set()
S={'1':'Moderately affected','2':'Severely affected','3':'Very severely affected','4':'Extremely severely affected'}
for r in L:
  if r[0]=='La Guaira' and str(r[5]).startswith('VE24') and r[5] not in N:
    g=[]
    for k in('first','second','third'):
      x=[t.strip() for t in str(r[h.index(f'priority_needs_{k}')]).split(';')];miss|={t for t in x if t not in T};g.append([T.get(t,t) for t in x])
    N[r[5]]={'name':r[4],'n':int(r[6]),'impact':S[str(r[7])[0]],'lvl':int(str(r[7])[0]),'needs':g}
print('untranslated',miss,len(N));w('needs',N)
Q=[{'t':f['properties']['time'],'m':f['properties']['mag'],'p':f['properties']['place'],'c':f['geometry']['coordinates'][:2],'u':f['properties']['url']} for f in json.load(open('raw/quakes.json'))['features']];Q.sort(key=lambda q:q['t']);w('quakes',Q)
def km(a,b):
  x=(a[0]-b[0])*math.cos(math.radians(10.6))*111.32;y=(a[1]-b[1])*110.6;return math.hypot(x,y)
out=[]
for s in json.load(open('pipeline/sites.json')):
  bx=Box(s['c'][0]-.0036,s['c'][1]-.0027,s['c'][0]+.0036,s['c'][1]+.0027);I=[p for p,c,_ in A if bx.contains(c)]
  hh=min(H,key=lambda h:km(h['c'],s['c']));k=parish(s['c'])
  out.append({**{a:s[a] for a in('id','name','c')},'pre':bool(s['pre']),'post':bool(s['post']),'ok':sum(p['verdict']=='accepted' for p in I),'flag':len(I),'parish':k,'near':hh['name'],'km':round(km(hh['c'],s['c']),1)})
w('sites',out)
for o in out:print(o,N.get(o['parish'],{}).get('name'))
ps=[];seen=set()
for a in json.load(open('raw/osm.json')):
  if a['l']=='place' and a['p'].get('class') in('city','town','suburb') and a['p']['name'] not in seen and inb(a['g']['coordinates']):seen.add(a['p']['name']);ps.append({'n':a['p']['name'],'k':a['p']['class'],'c':r5(a['g']['coordinates'])})
w('places',ps);print(len(ps))
