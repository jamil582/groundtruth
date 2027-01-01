"""Builds the three war files in site/events from published humanitarian figures.
Regions only: no incident points, positions or strike locations are read or written.
Usage: python pipeline/wars.py RAW_DIR   (downloads into RAW_DIR when a file is missing)"""
import collections,csv,datetime,io,json,os,sys,urllib.request,zipfile
import openpyxl,shapely
from shapely.geometry import shape,mapping
RAW=sys.argv[1] if len(sys.argv)>1 else 'raw/wars';OUT='site/events';os.makedirs(RAW,exist_ok=True)
HDX='https://data.humdata.org/dataset/'
def package(i):
  f=f'{RAW}/{i}.json'
  if not os.path.exists(f):open(f,'wb').write(urllib.request.urlopen('https://data.humdata.org/api/3/action/package_show?id='+i,timeout=60).read())
  return json.load(open(f))['result']
def fetch(i,match):
  r=next(r for r in package(i)['resources'] if match in r['url']);f=f'{RAW}/'+r['url'].split('/')[-1]
  if not os.path.exists(f):open(f,'wb').write(urllib.request.urlopen(r['url'],timeout=120).read())
  return f
def unosat(i=14):  # image date i of 14; structures by governorate and damage class; only these totals leave this function, never a location
  import pyogrio
  f=fetch('unosat-gaza-strip-comprehensive-damage-assessment-11-october-2025','.zip');g=f'/vsizip/{f}/UNOSAT_GazaStrip_CDA_11October2025.gdb'
  d=pyogrio.read_dataframe(g,layer='Damage_Sites_GazaStrip_20251011',read_geometry=False,columns=[(k:='Main_Damage_Site_Class'+(f'_{i}' if i>1 else '')),'Governorate'])
  K={1:'destroyed',2:'severe',3:'moderate',4:'possible',11:'possible'};o={}   # class 6 means no longer counted as damaged
  for a,c in zip(d.Governorate,d[k]):
    if c in K:o.setdefault(a,dict.fromkeys(K.values(),0))[K[c]]+=1
  t={k:sum(v[k] for v in o.values()) for k in K.values()}
  assert i!=14 or t=={'destroyed':123464,'severe':17116,'moderate':33857,'possible':23836} and {a:sum(v.values()) for a,v in o.items()}=={'Khan Yunis':51885,'Gaza':51530,'North Gaza':41454,'Rafah':35307,'Deir Al-Balah':18097},'does not match the totals UNOSAT published'
  return o
rows=lambda f:[r for r in csv.DictReader(open(f,encoding='utf-8-sig')) if not r.get('error')]   # HDX flags duplicate and faulty rows
def bounds(i,layer,code,keep=lambda p:True,tol=.01):
  z=zipfile.ZipFile(fetch(i,'.geojson.zip'));n=next(n for n in z.namelist() if n.endswith(layer+'.geojson'))
  F=[f for f in json.load(z.open(n))['features'] if keep(f['properties'])]
  def big(g):  # drop islands smaller than the tolerance can draw
    P=[p for p in getattr(g,'geoms',[g]) if p.area>tol*tol*4];return shapely.MultiPolygon(P or [max(g.geoms,key=lambda p:p.area)])
  S=[big(shapely.set_precision(shapely.make_valid(shape(f['geometry']),method='structure'),1e-5)) for f in F]
  G=shapely.coverage_simplify(S,tol)   # keeps shared borders shared
  return {f['properties'][code]:g for f,g in zip(F,G)}
def feature(g,name,value,rs):
  if g.geom_type=='MultiPolygon':  # drop specks too small to see
    big=max(p.area for p in g.geoms);g=shapely.MultiPolygon([p for p in g.geoms if p.area>big*.002])
  g=shapely.make_valid(shapely.set_precision(g,1e-4),method='structure')
  m=json.loads(json.dumps(mapping(g)),parse_float=lambda x:round(float(x),4))
  return {'type':'Feature','properties':{'name':name,'value':value,'rows':rs},'geometry':m}
def write(name,o):
  s=json.dumps(o,ensure_ascii=False,separators=(',',':') if name.endswith('areas.json') else None,indent=None if name.endswith('areas.json') else 1);open(f'{OUT}/{name}','w').write(s+'\n');print(name,len(s)//1000,'KB')
n=lambda v:f'{round(v):,}'
def funding(code):
  r=next(r for r in rows(fetch('hdx-hapi-funding','funding_global')) if r['appeal_code']==code);return r,float(r['requirements_usd']),float(r['funding_usd'])
def ipc(country,level,start,typ='current'):
  o={}
  for r in rows(fetch('hdx-hapi-food-security','food_security_global')):
    if r['location_code']==country and r['admin_level']==str(level) and r['reference_period_start']==start and r['ipc_type']==typ:o.setdefault(r[f'admin{level}_code'] if level else '',{})[r['ipc_phase']]=(int(r['population_in_phase']),float(r['population_fraction_in_phase']))
  return o
def money(d,t,code,plan):
  r,need,got=funding(code);x=f"{plan}: US${n(need)} required and US${n(got)} received, {round(100*got/need)} per cent, as reported to the Financial Tracking Service by December 30, 2026."
  return {'t':'UN Financial Tracking Service: '+t.lower(),'x':x,'u':HDX+'hdx-hapi-funding','date':'December 30, 2026','made':True},round(100*got/need),need,got
SRC=dict(
 dtm={'name':'IOM Displacement Tracking Matrix, Sudan','url':HDX+'sudan-displacement-situation-countrywide-idps-iom-dtm','licence':'CC BY'},
 ipc={'name':'Integrated Food Security Phase Classification, via HDX','url':HDX+'hdx-hapi-food-security','licence':'CC BY'},
 fts={'name':'OCHA Financial Tracking Service, via HDX','url':HDX+'hdx-hapi-funding','licence':'CC BY'},
 hpc={'name':'OCHA Humanitarian Programme Cycle needs, via HDX','url':HDX+'global-hpc-hno','licence':'CC BY-IGO'})
cod=lambda i,who:{'name':f'Boundaries: {who}, via HDX','url':HDX+i,'licence':'CC BY-IGO'}
need26={r['location_code']+r['population_status']:int(r['population']) for r in rows(fetch('hdx-hapi-humanitarian-needs','needs-2026')) if r['admin_level']=='0' and r['sector_code']=='Intersectoral' and not r['category']}

def past(id,when,measure,F,note,sources):  # one earlier date, drawn on the same scale as the current map
  f=f'{id}-{when}-areas.json';write(f,{'type':'FeatureCollection','features':F})
  return {'date':when,'measure':{'label':measure[0],'unit':measure[1],'date':day(when)},'areas':'events/'+f,'note':note,'sources':sources}
day=lambda s:'July 2021' if s=='2021-07-31' else datetime.date.fromisoformat(s).strftime('%B %-d, %Y')   # that source names only the month
def displaced(code,place,note):  # people displaced at the end of each year since 2021
  r=[(x['year'],int(x['total_displacement'])) for x in rows(fetch('idmc-idp-data-'+code,'internal-displacements-new-displacements-idps')) if x['year'].isdigit() and int(x['year'])>=2021];r.sort()
  assert [y for y,_ in r]==['2021','2022','2023','2024','2025']
  return ({'t':f'Internal displacement by year, {place}','x':f'People living in internal displacement in {place} at the end of each year: '+'; '.join(f'{y}, {n(v)}' for y,v in r)+'.','u':HDX+'idmc-idp-data-'+code,'date':'End of 2021 to end of 2025','made':True},
   {'label':f'People displaced inside {place}, at the end of each year','unit':'people','points':[{'date':y+'-12-31','value':v,'source':'h1'} for y,v in r],'note':note},
   {'name':'Internal Displacement Monitoring Centre, via HDX','url':HDX+'idmc-idp-data-'+code,'licence':'CC BY-IGO'})

def sudan():
  w=openpyxl.load_workbook(fetch('sudan-displacement-situation-countrywide-idps-iom-dtm','snapshot_011'),data_only=True)
  get=lambda t:{r[1]:r[2] for r in w[t].iter_rows(values_only=True) if str(r[1]).startswith('SD') and isinstance(r[2],int)}
  idp,ret=get('IDPs Masterlist (ADMIN1)'),get('Returnees Masterlist (ADMIN1)')
  assert sum(idp.values())==8594507 and sum(ret.values())==5395491 and len(idp)==18
  food,nat=ipc('SDN',1,'2026-02-01'),ipc('SDN',0,'2026-02-01')['']
  assert len(food)==18 and all(f['all'][0]>3e5 for f in food.values())
  B=bounds('cod-ab-sdn','admin1','adm1_srcid',tol=.02)
  NM={'SD15':'Aj Jazirah'};names={f['properties']['adm1_srcid']:f['properties']['adm1_name'] for f in json.load(zipfile.ZipFile(fetch('cod-ab-sdn','.geojson.zip')).open('sdn_admin1.geojson'))['features']}
  F=[]
  for c,g in B.items():
    if c in idp:
      p,s=food[c]['3+']
      F.append(feature(g,NM.get(c,names[c]),idp[c],[['Displaced people sheltering here, Oct 27, 2026',n(idp[c])],['People who have returned here, Oct 27, 2026',n(ret[c]) if c in ret else 'None recorded'],['People in crisis-level hunger or worse, Feb to May 2026',f'{n(p)} ({round(100*s)}%)']]))
    else:F.append(feature(g,names[c],None,[['No separate figure','Status not settled']]))
  write('sudan-areas.json',{'type':'FeatureCollection','features':F})
  M=('Displaced people sheltering in each state','people');DT='sudan-displacement-situation-countrywide-idps-iom-dtm';HN={'name':'OCHA, Sudan humanitarian needs data, with IOM counts, via HDX','url':HDX+'sudan-humanitarian-needs','licence':'CC BY'}
  def dtm(k):
    w=openpyxl.load_workbook(fetch(DT,k),data_only=True);t=next(x for x in w if 'ADMIN1' in x.title and 'Ret' not in x.title)
    R=[r for r in t.iter_rows(values_only=True) if str(r[1]).startswith('SD') and isinstance(r[2],int)];return {r[1]:r[2] for r in R},{r[0].strip():r[1] for r in R}
  code=dtm('031122024')[1]
  def hno(f,sheet,col):  # localities added up by state; a state without displaced people on file stays without a figure
    o=collections.Counter();h=None
    for r in openpyxl.load_workbook(fetch('sudan-humanitarian-needs',f),read_only=True,data_only=True)[sheet].iter_rows(values_only=True):
      if h is None:
        c=[str(x or '').strip() for x in r]
        if any(x.upper()=='STATE' for x in c):h=(next(i for i,x in enumerate(c) if x.upper()=='STATE'),next(i for i,x in enumerate(c) if x.startswith(col)))
      elif r[h[0]] and isinstance(r[h[1]],(int,float)) and r[h[1]]:o[code[r[h[0]].strip()]]+=r[h[1]]
    return dict(o)
  def old(when,V,total,note,src,gap):
    assert sum(V.values())==total,(when,sum(V.values()))
    return past('sudan',when,M,[feature(g,NM.get(c,names[c]),V.get(c),[['Displaced people sheltering here, '+day(when),n(V[c])]] if c in V else [[gap if c in idp else 'No separate figure','' if c in idp else 'Status not settled']]) for c,g in B.items()],note,[src])
  PAST=[old('2021-07-31',hno('sdn-hno-2022','Baseline populations','IDPs'),3036593,'Before this war. This July 2021 count found displaced people in eight states, most of them in Darfur; the other states have no figure.',HN,'No figure in this count'),
   old('2022-01-13',hno('sdn-2023-hno','Baseline Data','IDPs'),3714377,'Before this war. This count ran from December 13, 2021 to January 13, 2022 and covered twelve states; the other six have no figure.',HN,'Not covered by this count')]
  for k,when,total,note in(('20240502','2024-05-02',9957655,'The first open count by state found after the war began on April 15, 2023; none was found for 2023. From here on the counts cover all 18 states.'),('031122024','2024-12-31',11559970,'The highest of the counts shown here.'),('25062025','2025-06-25',10065329,'Fewer people were displaced than six months earlier.'),('002_30122025','2025-12-30',9139309,'The total kept falling. The five Darfur states held 62% of it.')):PAST.append(old(when,dtm(k)[0],total,note,SRC['dtm'],''))
  h1,series,IDMC=displaced('sdn','Sudan','IDMC revises its figures. They include people displaced before April 2023, and can differ from IOM counts on other dates.')
  dar=sum(idp[c] for c in('SD02','SD03','SD04','SD05','SD06'));print('Darfur share',dar/sum(idp.values()))
  m,pct,need,got=money('d4','Aid funding, 2026','HSDN26','Sudan Humanitarian Needs and Response Plan 2026')
  D={'d1':{'t':'IOM displacement snapshot 11, Sudan','x':' '.join(next(r for r in package('sudan-displacement-situation-countrywide-idps-iom-dtm')['resources'] if 'snapshot_011' in r['url'])['description'].split('Main Findings')[1].split()),'u':SRC['dtm']['url'],'date':'October 27, 2026'},
   'd2':{'t':'Food insecurity analysis (IPC), Sudan','x':f"February to May 2026: of {n(nat['all'][0])} people analysed, {n(nat['3+'][0])} ({round(100*nat['3+'][1])} per cent) faced crisis-level hunger or worse (Phase 3 or above). {n(nat['5'][0])} of them were in catastrophe (Phase 5).",'u':SRC['ipc']['url'],'date':'February to May 2026','made':True},
   'd3':{'t':'Humanitarian needs, Sudan 2026','x':f"2026 plan: {n(need26['SDNINN'])} people in need of aid in Sudan, of whom {n(need26['SDNTGT'])} were targeted for help.",'u':SRC['hpc']['url'],'date':'2026 plan','made':True},
   'd4':m,
   'd5':{'t':'UNOSAT damage assessment, El Fasher','x':'In total, more than 23,600 structures are estimated to have been damaged or destroyed in these areas. This is a preliminary analysis and has not yet been validated in the field.','u':HDX+'el-fasher-damage-assessment-overview','date':'Images to July 31, 2024'},
   'h1':h1}
  return {'id':'sudan','kind':'war','type':'War','title':'War in Sudan','place':'Sudan','date':'2023-04-15','center':[30.2,15.6],'zoom':4.6,
   'headline':'Nearly two in three displaced people in Sudan are sheltering in Darfur',
   'summary':f'Since fighting began on April 15, 2023, millions of people have fled their homes. On October 27, 2026, IOM counted {n(sum(idp.values()))} people displaced inside Sudan, {round(100*dar/sum(idp.values()))}% of them in the five Darfur states.',
   'facts':[{'label':'People displaced inside Sudan','value':'8.6 million','date':'October 27, 2026','source':'d1'},{'label':'People who have returned','value':'5.4 million','date':'October 27, 2026','source':'d1'},{'label':'In crisis-level hunger or worse','value':'19.5 million','date':'February to May 2026','source':'d2'},{'label':'Aid plan funded','value':f'{pct}%','date':'December 30, 2026','source':'d4'}],
   'docs':D,'areas':'events/sudan-areas.json','measure':{'label':'Displaced people sheltering in each state','unit':'people','date':'October 27, 2026','source':'d1'},'past':PAST,'series':series,
   'sources':[SRC['dtm'],HN,IDMC,SRC['ipc'],SRC['hpc'],SRC['fts'],{'name':'UNOSAT, El Fasher damage assessment','url':D['d5']['u'],'licence':'CC BY-SA'},cod('cod-ab-sdn','OCHA')],
   'limits':['The displacement count includes people displaced before April 2023. IOM calls its figures preliminary, and some come from phone interviews because areas are unsafe.','Hunger figures are from February to May 2026. A later projection covers only part of the country, so it is not shown.','The El Fasher damage count is from satellite images up to July 31, 2024, was not checked on the ground, and is out of date.','The status of Abyei and the Hala\'ib Triangle is not settled. Borders shown do not imply endorsement.','Deaths are not shown. Estimates differ widely.']}

# Table 2 of the fifth Rapid Damage and Needs Assessment: damage and recovery needs, US$ billion, to December 31, 2025
RDNA='''UA71 Cherkasy 0.7 4.3
UA74 Chernihiv 6.5 17.2
UA73 Chernivtsi 0.3 2.1
UA12 Dnipropetrovsk 6.7 27.1
UA14 Donetsk 53.0 109.4
UA26 Ivano-Frankivsk 0.8 4.9
UA63 Kharkiv 32.3 73.5
UA65 Kherson 14.1 38.0
UA68 Khmelnytskyi 0.5 3.8
UA35 Kirovohrad 0.4 3.3
UA80 Kyiv_city 6.5 15.5
UA32 Kyiv_region 11.4 38.9
UA44 Luhansk 15.5 32.9
UA46 Lviv 1.0 5.1
UA48 Mykolaiv 6.5 18.3
UA51 Odesa 3.4 11.7
UA53 Poltava 1.5 8.3
UA56 Rivne 0.1 1.8
UA59 Sumy 5.3 15.1
UA61 Ternopil 0.1 2.0
UA05 Vinnytsia 1.3 7.8
UA07 Volyn 0.0 2.0
UA21 Zakarpattia 0.2 1.7
UA23 Zaporizhzhia 19.3 61.7
UA18 Zhytomyr 1.1 5.1'''
# Earlier assessments, damage by region in US$ billion, in the order of the codes below. Each was checked against the published report.
EARLIER={'2022-06-01':(97.4,2.2,dict(UA14=26.2,UA23=6.0,UA44=16.7,UA48=3.7,UA51=.3,UA63=14.4,UA65=4.4,UA05=.1,UA12=.5,UA35=.1,UA53=.1,UA71=.1,UA07=0,UA21=.05,UA26=.02,UA46=.07,UA56=.02,UA61=.01,UA68=.02,UA73=0,UA80=1.1,UA18=.8,UA32=11.2,UA59=2.9,UA74=6.4)),
'2023-02-24':(134.7,8.3,dict(UA14=35.2,UA23=9.7,UA44=18.1,UA48=5.6,UA63=25.8,UA65=9.1,UA05=.2,UA12=1.7,UA35=.1,UA51=.6,UA53=.1,UA07=.1,UA21=0,UA26=0,UA46=.1,UA56=.1,UA61=0,UA68=0,UA73=0,UA71=.1,UA80=1.3,UA18=.8,UA32=9.2,UA59=2.8,UA74=5.7)),
'2023-12-31':(152.5,7.1,dict(UA14=38.7,UA23=13.5,UA44=17.8,UA48=5.6,UA63=27.8,UA65=12.6,UA05=.2,UA12=2.9,UA35=.2,UA51=1.3,UA53=.8,UA07=.1,UA21=.3,UA26=.1,UA46=.3,UA56=.1,UA61=0,UA68=.2,UA73=0,UA71=.2,UA80=2.2,UA18=1.1,UA32=11.2,UA59=3.0,UA74=5.5)),
'2024-12-31':(176.1,17.0,dict(UA14=43.2,UA23=14.6,UA44=15.6,UA48=6.3,UA63=29.1,UA65=13.3,UA05=.5,UA12=4.1,UA35=.3,UA51=2.9,UA53=.6,UA07=0,UA21=.3,UA26=.1,UA46=.8,UA56=.1,UA61=.1,UA68=.4,UA73=.1,UA71=.2,UA80=4.4,UA18=1.2,UA32=11.6,UA59=4.0,UA74=5.1))}
def ukraine():
  T={l.split()[0]:(l.split()[1].replace('_',' '),float(l.split()[2]),float(l.split()[3])) for l in RDNA.split('\n')};assert len(T)==25 and abs(sum(t[1] for t in T.values())+6.8-195.1)<.6 and abs(sum(t[2] for t in T.values())+76-587.7)<.6
  pin={r['admin1_code']:int(r['population']) for r in rows(fetch('hdx-hapi-ukr','humanitarian_needs_ukr')) if r['admin_level']=='1' and r['sector_code']=='Intersectoral' and r['category']=='total' and r['population_status']=='INN' and r['reference_period_start']=='2025-01-01'}
  B=bounds('cod-ab-ukr','admin1','adm1_srcid',tol=.015);F=[]
  for c,g in B.items():
    if c in T:
      a,d,r=T[c];F.append(feature(g,a,d,[['Damage, Feb 2022 to Dec 2025',f'US${d} billion' if d else 'Under US$0.05 billion'],['Cost to rebuild and recover, Dec 31, 2025',f'US${r} billion'],['People in need of aid, 2025 plan',n(pin[c])]]))
    else:F.append(feature(g,{'UA01':'Crimea','UA85':'Sevastopol'}[c],None,[['No figure in these sources','']]))
  write('ukraine-areas.json',{'type':'FeatureCollection','features':F})
  WB='World Bank, Government of Ukraine and partners, ';NC='© World Bank, non-commercial use with attribution'
  INFO={'2022-06-01':('The first assessment covered selected sectors only, and some Kyiv city damage is counted under Kyiv region.',{'name':WB+'Rapid Damage and Needs Assessment, August 2022','url':'https://openknowledge.worldbank.org/entities/publication/8e23952b-3674-512e-bb45-aacd8e222ebe','licence':'CC BY 3.0 IGO'}),
   '2023-02-24':('One year of war. Regional figures cover selected sectors, and some Kyiv region damage was lowered from the first assessment.',{'name':WB+'Second Rapid Damage and Needs Assessment','url':'https://documents1.worldbank.org/curated/en/099184503212328877/pdf/P1801740d1177f03c0ab180057556615497.pdf','licence':NC}),
   '2023-12-31':('Each assessment revises the one before, so a region can go down as well as up.',{'name':WB+'Third Rapid Damage and Needs Assessment','url':'https://ukraine.un.org/sites/default/files/2024-02/UA%20RDNA3%20report%20EN.pdf','licence':NC}),
   '2024-12-31':('US$17.0 billion of the US$176.1 billion total is not assigned to a region, more than in other years.',{'name':WB+'Fourth Rapid Damage and Needs Assessment','url':'https://documents1.worldbank.org/curated/en/099022025114040022/pdf/P180174-ca39eccd-ea67-4bd8-b537-ff73a675a0a8.pdf','licence':NC})}
  PAST=[]
  for when,(total,loose,V) in EARLIER.items():
    assert set(V)==set(T) and abs(sum(V.values())+loose-total)<.35,(when,sum(V.values())+loose)
    PAST.append(past('ukraine',when,('Damage in each region, in billions of US dollars','billion US$'),[feature(g,T[c][0],V[c],[['Damage, Feb 24, 2022 to '+day(when),f'US${V[c]} billion' if V[c]>=.05 else 'Under US$0.05 billion']]) if c in T else feature(g,{'UA01':'Crimea','UA85':'Sevastopol'}[c],None,[['No figure in these sources','']]) for c,g in B.items()],INFO[when][0],[INFO[when][1]]))
  h1,series,IDMC=displaced('ukr','Ukraine','The 2021 figure is from before the full-scale invasion of February 24, 2022. People who left the country are not counted here.')
  top=T['UA14'][1]+T['UA63'][1]+T['UA23'][1];print('top three share',top/195.1)
  m,pct,need,got=money('d4','Aid funding, 2026','HUKR26','Ukraine Humanitarian Needs and Response Plan 2026')
  R='https://documents1.worldbank.org/curated/en/099022026094036395/pdf/P514499-22f93f3a-4278-42bc-b907-db9553d12069.pdf'
  H='https://www.unhcr.org/ua/sites/ua/files/2026-01/Ukraine%20HNRP%202026%20Humanitarian%20Needs%20and%20Response%20Plan%20EN.pdf'
  D={'d1':{'t':'World Bank, Ukraine, EU and UN damage assessment','x':'Total damage to December 31, 2025: US$195.1 billion. The largest totals by region are Donetsk, US$53.0 billion; Kharkiv, US$32.3 billion; Zaporizhzhia, US$19.3 billion; Luhansk, US$15.5 billion; and Kherson, US$14.1 billion. Recovery needs total US$587.7 billion.','u':R,'date':'December 31, 2025','made':True},
   'd2':{'t':'World Bank on the same assessment','x':'As of December 31, 2025, 14 percent of housing has been damaged or destroyed, impacting over three million households.','u':'https://www.worldbank.org/en/news/press-release/2026/02/23/updated-ukraine-recovery-and-reconstruction-needs-assessment-released','date':'February 23, 2026'},
   'd3':{'t':'Humanitarian Needs and Response Plan 2026, Ukraine','x':'In 2026, 10.8 million people will be in need of humanitarian assistance, compared to 12.7 million in 2025. This reduction does not signal an improvement in conditions. … Of nearly 3.7 million people internally displaced, 73 per cent have been displaced for more than two years','u':H,'date':'January 2026'},
   'd4':m,'h1':h1}
  return {'id':'ukraine','kind':'war','type':'War','title':'War in Ukraine','place':'Ukraine','date':'2022-02-24','center':[31.4,48.6],'zoom':5.1,
   'headline':'Three regions hold more than half of the damage in Ukraine',
   'summary':f'By December 31, 2025, the war had caused an estimated US$195.1 billion in direct damage. Donetsk, Kharkiv and Zaporizhzhia account for {round(100*top/195.1)}% of it.',
   'facts':[{'label':'Direct damage','value':'US$195.1 billion','date':'December 31, 2025','source':'d1'},{'label':'Homes damaged or destroyed','value':'14%','date':'December 31, 2025','source':'d2'},{'label':'People displaced inside Ukraine','value':'Nearly 3.7 million','date':'January 2026','source':'d3'},{'label':'People in need of aid','value':'10.8 million','date':'2026 plan','source':'d3'}],
   'docs':D,'areas':'events/ukraine-areas.json','measure':{'label':'Damage in each region, in billions of US dollars','unit':'billion US$','date':'December 31, 2025','source':'d1'},'past':PAST,'series':series,
   'sources':[{'name':'World Bank, Government of Ukraine, European Union and United Nations, Fifth Rapid Damage and Needs Assessment','url':R,'licence':'© World Bank, non-commercial use with attribution'},{'name':'OCHA, Ukraine Humanitarian Needs and Response Plan 2026 (quoted)','url':H,'licence':'© United Nations, short quotes with attribution'},{'name':'OCHA needs by region, 2025, via HDX','url':HDX+'ukraine-humanitarian-needs','licence':'CC BY'},IDMC,SRC['fts'],cod('cod-ab-ukr','Kartographia and OCHA')],
   'limits':['Damage is measured in money, so regions with costly industry and housing rank higher. It does not count people.','US$6.8 billion of damage is not assigned to a region. Regional figures are rounded and may not add up exactly.','People in need by region are from the 2025 plan. No open regional figures for 2026 were found.','There are no figures for Crimea and Sevastopol in these sources.','Regional displacement estimates by IOM exist, but their licence does not allow reuse here.']}

def gaza():
  food,nat=ipc('PSE',2,'2026-07-01','first projection'),ipc('PSE',0,'2026-07-01','first projection')['']
  names={'PS0255':'North Gaza','PS0260':'Gaza','PS0265':'Deir al Balah','PS0270':'Khan Younis','PS0275':'Rafah'}
  B=bounds('cod-ab-pse','admin2','adm2_srcid',lambda p:p['adm1_srcid']=='PS02',tol=.0004)
  assert set(B)==set(names)==set(food) and sum(f['all'][0] for f in food.values())==nat['all'][0]
  U={{'Khan Yunis':'PS0270','Gaza':'PS0260','North Gaza':'PS0255','Rafah':'PS0275','Deir Al-Balah':'PS0265'}[a]:v for a,v in unosat().items()};tot={c:sum(v.values()) for c,v in U.items()};dead={c:v['destroyed'] for c,v in U.items()}
  F=[feature(B[c],names[c],tot[c],[['Of them, destroyed',f"{n(dead[c])} ({round(100*dead[c]/tot[c])}%)"],['Severely or moderately damaged',n(U[c]['severe']+U[c]['moderate'])],['Possibly damaged',n(U[c]['possible'])],['People projected in crisis-level hunger or worse, Jul to Dec 2026',f"{n(food[c]['3+'][0])} of {n(food[c]['all'][0])} ({round(100*food[c]['3+'][1])}%)"]]) for c in B]
  GV={'Khan Yunis':'PS0270','Gaza':'PS0260','North Gaza':'PS0255','Rafah':'PS0275','Deir Al-Balah':'PS0265'};UN={'name':'UNOSAT, Gaza Strip damage assessment','url':HDX+'unosat-gaza-strip-comprehensive-damage-assessment-11-october-2025','licence':'CC BY-SA'};PAST=[]
  for i,when,note in((1,'2023-10-15','The first satellite count, eight days into the war.'),(3,'2023-11-26','Seven weeks into the war, with most of the damage in the north.'),(4,'2024-01-07','The damage had spread south to Khan Younis.'),(8,'2024-07-06','The count in Rafah had risen from about 3,100 to 20,000 structures in six months.'),(10,'2024-12-01','More than a year into the war, more of the damaged structures were counted as destroyed.'),(13,'2025-07-08','Three months before the ceasefire of October 10, 2025.')):
    V={GV[a]:v for a,v in unosat(i).items()};S={c:sum(v.values()) for c,v in V.items()}
    PAST.append(past('gaza',when,('Structures damaged or destroyed, by governorate','structures'),[feature(B[c],names[c],S[c],[['Of them, destroyed',f"{n(V[c]['destroyed'])} ({round(100*V[c]['destroyed']/S[c])}%)"],['Severely or moderately damaged',n(V[c]['severe']+V[c]['moderate'])],['Possibly damaged',n(V[c]['possible'])]]) for c in B],note+' UNOSAT later revised its counts, so totals differ slightly from those published at the time.',[UN]));print(when,sum(S.values()),S)
  h1,series,IDMC=displaced('pse','Gaza and the West Bank','This figure covers the West Bank as well as Gaza; no separate yearly figure for Gaza was found in this source.')
  order=sorted(tot,key=lambda c:-tot[c])
  write('gaza-areas.json',{'type':'FeatureCollection','features':F})
  m,pct,need,got=money('d5','Aid funding, 2026','FPSE26','Flash Appeal 2026 for the Occupied Palestinian Territory (Gaza and the West Bank)')
  D={'d1':{'t':'OCHA Gaza Strip reported impact snapshot','x':'82% of all structures are destroyed or damaged (source: UNOSAT, as of 16 June 2026). … 76.6% of housing units (371,888 out of 485,361) destroyed or damaged … 1.98 million people (94% of the population) estimated to need shelter and NFI assistance','u':'https://www.ochaopt.org/sites/default/files/Gaza_Reported_Impact_Snapshot_2_December_2026.pdf','date':'December 2, 2026'},
   'd2':{'t':'OCHA humanitarian situation report','x':'Since the ceasefire took effect on 10 October 2025 … Nearly 1.4 million people, representing 65 per cent of Gaza’s population, continue to live in tents … Emergency assistance has reached about 10,800 of 45,400 flood-affected households','u':'https://www.ochaopt.org/content/humanitarian-situation-report-17-december-2026','date':'December 17, 2026'},
   'd3':{'t':'Food insecurity projection (IPC), Gaza Strip','x':f"Projection for July to December 2026: of {n(nat['all'][0])} people, {n(nat['3+'][0])} ({round(100*nat['3+'][1])} per cent) were expected to face crisis-level hunger or worse (Phase 3 or above), including {n(nat['4'][0])} in emergency (Phase 4).",'u':SRC['ipc']['url'],'date':'July to December 2026','made':True},
   'd4':{'t':'UNOSAT damage assessment, Gaza Strip','x':'Among the damaged structures, UNOSAT identified 123,464 destroyed structures, 17,116 severely damaged structures, 33,857 moderately damaged structures, and 23,836 possibly damaged structures for a total of 198,273 affected structures. … This is a preliminary analysis and has not yet been validated in the field.','u':HDX+'unosat-gaza-strip-comprehensive-damage-assessment-11-october-2025','date':'October 11, 2025'},
   'd5':m,
   'd6':{'t':'UNOSAT damage assessment by governorate, Gaza Strip','x':'Damaged or destroyed structures by governorate, from satellite images of October 11, 2025: '+'; '.join(f"{names[c]}, {n(tot[c])}, of which {n(dead[c])} destroyed" for c in order)+'. The totals include possible damage. This is a preliminary analysis that was not checked on the ground.','u':HDX+'unosat-gaza-strip-comprehensive-damage-assessment-11-october-2025','date':'October 11, 2025','made':True},
   'h1':h1}
  return {'id':'gaza','kind':'war','type':'War','title':'War in Gaza','place':'Gaza Strip','date':'2023-10-07','center':[34.39,31.41],'zoom':10.3,
   'headline':'Four in five structures in Gaza are damaged or destroyed',
   'summary':'The war began on October 7, 2023, and a ceasefire took effect on October 10, 2025. In December 2026, nearly 1.4 million people were still living in tents or makeshift shelters, according to OCHA.',
   'facts':[{'label':'Structures damaged or destroyed','value':'82%','date':'June 16, 2026','source':'d1'},{'label':'Living in tents or makeshift shelters','value':'Nearly 1.4 million','date':'December 17, 2026','source':'d2'},{'label':'Projected in crisis-level hunger or worse','value':'1.4 million','date':'July to December 2026','source':'d3'},{'label':'Aid appeal funded','value':f'{pct}%','date':'December 30, 2026','source':'d5'}],
   'docs':D,'areas':'events/gaza-areas.json','measure':{'label':'Structures damaged or destroyed, by governorate','unit':'structures','date':'October 11, 2025','source':'d6'},'past':PAST,'series':series,
   'sources':[{'name':'OCHA occupied Palestinian territory (quoted)','url':'https://www.ochaopt.org/','licence':'© United Nations, short quotes with attribution'},{'name':'UNOSAT, Gaza Strip damage assessment','url':D['d4']['u'],'licence':'CC BY-SA'},IDMC,SRC['ipc'],SRC['fts'],cod('cod-ab-pse','Palestinian Ministry of Planning and OCHA')],
   'limits':['The columns count structures, so built-up governorates can rank higher. They use October 2025 images, the newest open data by governorate found. The 82% figure is newer and covers the whole Gaza Strip.','The column totals include 23,836 structures that were only possibly damaged.','The hunger figures are a projection made in July 2026, not a count.','Damage is judged from satellite images and was not checked on the ground.','Governorate populations change as people move. Rafah was counted at only 11,320 people.','The aid appeal covers the West Bank as well as Gaza.','Deaths are not shown. OCHA takes its casualty numbers from the Ministry of Health in Gaza and the Israeli authorities.']}
if __name__=='__main__':
  for f in(sudan,ukraine,gaza):
    e=f()
    for d in e['docs'].values():  # our wording of a data table, not a quotation, so say so to the reader
      if d.pop('made',0):d['t']+=' (our summary of its data)'
    p=f"{OUT}/{e['id']}.json"
    if os.path.exists(p):  # keep the reviewed brief
      o=json.load(open(p))
      if o.get('claims') and all(d['x']==e['docs'].get(k,{}).get('x') for k,d in o['docs'].items()):e['claims']=o['claims']
    write(e['id']+'.json',e)
