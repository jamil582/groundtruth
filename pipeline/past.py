"""Build site/data/past.json: disasters from January 1, 2021 to the start of the live layer. Run from the repository root.
Sources: USGS for earthquakes; ReliefWeb's disaster list and the GLIDE register, both from HDX, for everything else.
What is included, so the globe stays readable:
  earthquakes  magnitude 6.5 or more, or a USGS PAGER alert of orange or red
  the rest     every natural disaster on ReliefWeb's list, and GLIDE records whose own text reports 10 or more deaths
Death tolls are read from the source text by Command A+. One is kept only if its quote is exact, the number is in the quote, and a
second Command A+ pass agrees that it is the toll of the whole disaster. python3 pipeline/past.py --no-cohere leaves tolls out."""
import collections,csv,datetime as dt,html,io,json,math,os,re,sys
from concurrent.futures import ThreadPoolExecutor as T
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'cohere')]
from live import get,iso,ms,ask,ob,arr,S,B,place
csv.field_size_limit(10**9)
START='2021-01-01';OUT='site/data/past.json';Q='https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime='+START
HDX='https://data.humdata.org/api/3/action/package_show?id='
KIND={'FL':'Flood','FF':'Flood','TC':'Tropical cyclone','ST':'Storm','TO':'Storm','SS':'Storm','VW':'Storm','DR':'Drought','WF':'Wildfire','EQ':'Earthquake','TS':'Tsunami','VO':'Volcano','LS':'Landslide','MS':'Landslide','AV':'Avalanche','CW':'Cold wave','HT':'Heat wave'}
NAME={'Flood':'Floods','Flash Flood':'Flash floods','Tropical cyclone':'Tropical cyclone','Wildfire':'Wildfires','Landslide':'Landslide'}
def hdx(pkg):
  p=json.loads(get(HDX+pkg))['result'];f=next(r for r in p['resources'] if r['format'].upper()=='CSV')
  return list(csv.DictReader(io.StringIO(get(f['url']).decode('utf-8-sig')))),f['last_modified'][:10]
km=lambda a,b:111.2*math.degrees(math.acos(max(-1,min(1,math.sin(math.radians(a[1]))*math.sin(math.radians(b[1]))+math.cos(math.radians(a[1]))*math.cos(math.radians(b[1]))*math.cos(math.radians(a[0]-b[0]))))))
when=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00'))
days=lambda a,b:abs((when(a)-when(b)).total_seconds())/86400

def clean(t):
  """Markdown to plain text. Citations such as (OCHA, 2 Dec 2024) stay, picture and document lists go."""
  t=html.unescape(t);t='\n'.join(l for l in t.split('\n') if '/previews/' not in l and not l.startswith('!['))
  t=re.sub(r'!\[[^\]]*\]\([^)]*\)','',t);t=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',t);t=re.sub(r'[*_#]{1,3}','',t)
  return re.sub(r'[ \t\xa0]+',' ',t).strip()
WORDS=dict(zip('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(),range(1,21)))
WORDS.update(zip('thirty forty fifty sixty seventy eighty ninety'.split(),range(30,100,10)))
def found(t):
  """Every number in a text, as integers."""
  n={int(re.sub(r'[, ]','',x)) for x in re.findall(r'\d{1,3}(?:[, ]\d{3})+(?!\d)|\d+',t)}|{WORDS[w] for w in re.findall(r'[a-z]+',t.lower()) if w in WORDS}
  return n|{WORDS[a]+WORDS[b] for a,b in re.findall(r'\b([a-z]+ty)[- ]([a-z]+)\b',t.lower()) if a in WORDS and WORDS.get(b,99)<10}
DEAD=re.compile(r'\b(dead|deaths?|died|dies|killed|killing|fatalit|toll|lost their lives|loss of life|claimed|lives|perished|casualt|bodies)',re.I)
ILL=re.compile(r'cholera|malaria|dengue|measles|mpox|covid|outbreak|epidemic',re.I)
def checked(title,start,text,n,q,whose):
  """True if the quote is exact, holds the number and is about deaths from the disaster, and a second pass agrees. None asks for another try."""
  i=text.find(q)
  if i<0 or len(q)<8 or n not in found(q) or not DEAD.search(q):return None
  if ILL.search(q):return False
  v=ask(f"""Disaster: {title}, starting {start[:10]}.
Passage: {text[max(0,i-500):i+len(q)+250]}

Claim: this disaster killed {n} people in {whose}, according to the passage.
supported is true only if the passage gives {n} as people killed by this disaster in {whose} as a whole. It is false if the figure is for only part of that area, for another event, for an earlier year, for disease, includes missing or injured people, or is a forecast. Rounded or "at least" figures are fine.""",ob({'reason':S,'supported':B}))
  return bool(v and v['supported'])
def asof(text,q,start):
  m=re.search(r'\(([^()]{2,90}?), (\d{1,2} \w{3,9} \d{4})[^()]*\)',text[text.find(q)+len(q):])
  for f in('%d %b %Y','%d %B %Y') if m else ():
    try:d=dt.datetime.strptime(m[2].replace('Sept ','Sep '),f).strftime('%Y-%m-%d')
    except ValueError:continue
    return {'asOf':d,'by':m[1].strip()} if d>=start[:10] else {}  # a few citations carry the wrong year
  return {}
def parts(title,start,text,names):
  """For a disaster with no single toll in its text: the latest toll for each country."""
  why=''
  for t in(0,.3):
    a=ask(f"""Text about one disaster: {title}, starting {start[:10]}.

{text}

Countries: {', '.join(names)}.
For each of these countries, give the latest death toll the text states for this disaster in that country as a whole. Tolls grow, so use the newest cumulative figure. Leave a country out if the text gives none, or gives only a figure for one of its districts, regions or towns. Never use figures for disease, another event, another year, or people injured, missing or affected. Do not add figures together.
quote: the sentence or part of a sentence with the figure, copied exactly, character for character.{why}""",ob({'tolls':arr(ob({'country':{'type':'string','enum':names},'deaths':{'type':'integer'},'quote':S}))}),t)
    if not a:continue
    L={}
    for x in a['tolls']:
      x['quote']=x['quote'].strip();k=checked(title,start,text,x['deaths'],x['quote'],x['country']) if x['deaths']>0 else False
      if k is None:why='\nAn earlier answer was rejected: each quote must be exact, mention deaths and contain the number.'
      if k:L[x['country']]={'country':x['country'],'deaths':x['deaths'],'quote':x['quote'][:300],**asof(text,x['quote'],start)}
    if L:return list(L.values())
  return None
CITE=re.compile(r'\([^()]{2,90}?, \d{1,2} \w{3,9} \d{4}[^()]*\)')
def digest(text):
  """Long reports: only the sentences about deaths, with the source and date that follow each. Order and wording stay as they were."""
  if len(text)<9000:return text
  out=[]
  for block in re.split(r'(?<=\))\s*\n|\n\n+',text):
    k=[x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-Z\[(])',block) if DEAD.search(x) or CITE.search(x)]
    if any(DEAD.search(x) for x in k):out.append(' '.join(k))
  t='\n'.join(out);return t if len(t)<16000 else t[:3000]+'\n'+t[-13000:]
def toll(title,start,text,names=()):
  if not DEAD.search(text):return None
  text=digest(text);r=whole(title,start,text)
  if r:return r
  if not names:return area(title,start,text)
  p=parts(title,start,text,list(names))
  if not p:return None
  if len(p)==1 and len(names)==1:p[0].pop('country');return p[0]
  no=[n for n in names if n not in {x['country'] for x in p}]
  return {'deaths':sum(x['deaths'] for x in p),'parts':p,**({'noToll':no} if no else {})}
def area(title,start,text):
  """GLIDE records only: a toll for the hardest hit region, kept with the region's name, when the text gives no wider one."""
  a=ask(f"""Text about one disaster: {title}, starting {start[:10]}.

{text}

If the text states how many people this disaster killed in one named region, state, province or city, give the newest such figure for the place with the most deaths. Otherwise known is false, with deaths 0 and the other fields empty.
area: the name of that place as the text writes it. quote: the sentence or part of a sentence with the figure, copied exactly.""",ob({'known':B,'area':S,'deaths':{'type':'integer'},'quote':S}))
  if not a or not a['known'] or a['deaths']<1 or not a['area'] or a['area'] not in text:return None
  q=a['quote'].strip()
  v=checked(title,start,text,a['deaths'],q,a['area']);return {'deaths':a['deaths'],'area':a['area'],'quote':q[:300],**asof(text,q,start)} if v else None
def whole(title,start,text):
  why=''
  for t in(0,.3):
    a=ask(f"""Text about one disaster: {title}, starting {start[:10]}.

{text}

Find the latest death toll the text gives for this disaster as a whole.
known: true only if the text states how many people this disaster killed, as one figure. Otherwise false, with deaths 0 and an empty quote.
Use the latest figure, which is usually near the end. Do not add figures together. Do not use a figure for only one town or one of several countries, a figure from another disaster, another year or a whole season of separate events, a count of injured, missing, affected or livestock, or a forecast.
quote: the sentence or part of a sentence with the figure, copied exactly, character for character.{why}""",ob({'known':B,'deaths':{'type':'integer'},'quote':S}),t)
    if not a:continue
    if not a['known'] or a['deaths']<1:return None
    q=a['quote'].strip();i=text.find(q)
    if i<0 or len(q)<8 or a['deaths'] not in found(q) or not DEAD.search(q):why='\nAn earlier answer was rejected: the quote must be exact, mention deaths and contain the number.';continue
    around=text[max(0,i-500):i+len(q)+250]
    v=ask(f"""Disaster: {title}, starting {start[:10]}.
Passage: {around}

Claim: this disaster killed {a['deaths']} people in total, according to the passage.
supported is true only if the passage gives {a['deaths']} as people killed, by this disaster, for the disaster as a whole. It is false if the figure is for one district, town or one of several countries, for another event, for a whole season or year, includes missing or injured people, or is a forecast. A country's toll is fine when the title names only that country. Rounded or "at least" figures are fine.""",ob({'reason':S,'supported':B}))
    if not v or not v['supported']:return None
    if ILL.search(q):return None
    return {'deaths':a['deaths'],'quote':q[:300],**asof(text,q,start)}
  return None

# Corrections from reading every toll against its source. None removes a toll; a list gives (country or None, deaths, exact quote).
# The script stops if a quote is no longer in the source text, so a correction can't outlive what it was based on.
REVIEW={
 'FL-2021-000005-IDN':None,  # the figure was for one place, and a later cyclone is mixed into the report
 'FL-2021-000173-IDN':None,  # a season of separate floods, with a count from only one
 'FL-2022-000321-CAF':[(None,11,'11 fatalities')],  # the newest figure, as of October 4
 'EQ-2023-000015-TUR':[('Türkiye',50339,'the death toll from the devastating earthquakes has risen to 50,339'),('Syria',6000,'almost 6,000 deaths and more than 12,800 people injured in Syria')],
 'FL-2025-000209-THA':[(None,276,'reports 276 deaths')],
 'FF-2026-000043-AFG':[(None,161,'161 fatalities')],  # the 28 chosen was from one spell of rain in May
 'FL-2025-000154-SDN':None,  # leaves out a landslide in the same report said to have killed over 1,000
 'FL-2022-000379-MYS':None,  # leaves out the Batang Kali landslide in the same report
 'LS-2024-000003-PHL':None,  # the figure belongs to Typhoon Gaemi
 'FL-2023-000241-TZA':None}  # leaves out the Katesh landslide in the same report
MANGLED={'Nurda??':'Nurdağı','Onagawa Ch?':'Onagawa Chō','Kh?st':'Khōst','Uzunba?':'Uzunbağ','Gen?veh':'Genāveh'}  # USGS place names with lost letters
SHORT={'pri':'Puerto Rico','tca':'Turks and Caicos Islands','vir':'US Virgin Islands','reu':'Réunion','mnp':'Northern Mariana Islands'}
def reviewed(x,t):
  if x['id'] not in REVIEW:return t
  f=REVIEW[x['id']]
  if f is None:return None
  L=[]
  for c,n,q in f:
    assert q in x['_t'] and n in found(q),'correction no longer matches its source: '+x['id']
    L.append({**({'country':c} if c else {}),'deaths':n,'quote':q,**asof(x['_t'],q,x['start'])})
  return L[0] if len(L)==1 else {'deaths':sum(y['deaths'] for y in L),'parts':L}

def quakes():
  seen={}
  for x in('minmagnitude=6.5','alertlevel=orange','alertlevel=red'):
    for f in json.loads(get(Q+'&'+x))['features']:
      p=f['properties'];a=p['alert']
      if p['type']!='earthquake':continue
      w=place(p['place'])
      for a0,b0 in MANGLED.items():w=w.replace(a0,b0)
      seen[f['id']]={'id':f['id'],'type':'Earthquake','title':f"Magnitude {p['mag']:.1f}, {w}",'c':[round(v,2) for v in f['geometry']['coordinates'][:2]],'level':'orange' if a=='yellow' else a,'mag':p['mag'],'start':ms(p['time']),'url':p['url'],'source':'USGS'}
  return list(seen.values())

def main():
  live=json.load(open('site/data/live.json'));end=iso(when(live['saved'])-dt.timedelta(days=7))
  (R,rd),(G,gd)=hdx('reliefweb-disasters-list'),hdx('global-glide-events');L=quakes()
  C={r['primary_country-iso3'].upper():(r['primary_country-shortname'] or r['primary_country-name'],[float(r['primary_country-location-lon']),float(r['primary_country-location-lat'])]) for r in R if r['primary_country-location-lat']}
  G=[r for r in G if r['year'].isdigit() and int(r['year'])>=2021 and r['event'] in KIND];R=[r for r in R if r['date-event'][:10]>=START and r['primary_type-code'] in KIND]
  rep=collections.Counter((r['geocode'],r['latitude'][:7],r['longitude'][:7]) for r in G)
  by=collections.defaultdict(list)
  for r in G:by[r['glidenumber'][:14]].append(r)
  def where(gs,iso3):
    """A GLIDE position, if the record names a place within the country. Otherwise the point is only the middle of the country."""
    for r in sorted(gs,key=lambda r:r['geocode']!=iso3):
      y,x=float(r['latitude'] or 0),float(r['longitude'] or 0);mid=C.get(r['geocode'])
      loc=clean(r['location']).strip(' .-').lower()
      if loc and loc!=C.get(r['geocode'],('',))[0].lower() and (x or y) and abs(y)<=85 and abs(x)<=180 and rep[r['geocode'],r['latitude'][:7],r['longitude'][:7]]<3 and not(mid and km([x,y],mid[1])<60):return [round(x,2),round(y,2)],False
    return ([round(v,2) for v in C[iso3][1]],True) if iso3 in C else (None,True)
  N=[];used=set()
  for r in R:
    g=r['glide'][:14];i3=r['primary_country-iso3'].upper();used.add(g);c,wide=where(by.get(g,[]),i3)
    if not c:continue
    k=KIND[r['primary_type-code']];wide=wide or k=='Drought';n=re.sub(r'(?: [-–]|:) (?:\w{3,9} )?\d{4}(?:-\d{4})?$| \d{4}-\d{4}$','',r['name']);m=re.match(r'([^:]+): (.+)$',n)
    N.append({'id':r['glide'] or 'RW'+r['id'],'type':k,'title':f"{m[2][0]+m[2][1:].lower()} in {m[1]}" if m else n,'c':c,**({'wide':True} if wide else {}),'level':None,'start':r['date-event'][:10]+'T00:00:00Z','url':r['url_alias'] or r['url'],'source':'ReliefWeb','_t':clean(r['description']),'_n':r['name'],'_c':[C.get(i.strip().upper(),(SHORT.get(i.strip(),i.strip()),))[0] for i in r['country-iso3'].split(',')],'_g':i3})
  for r in G:
    g=r['glidenumber'][:14]
    if g in used:continue
    c,wide=where([r],r['geocode']);name=C.get(r['geocode'],(None,))[0]
    if not c or not name:continue
    try:d=dt.date(int(r['year']),int(r['month'] or 1),int(r['day'] or 1)).isoformat()
    except ValueError:continue
    k=KIND[r['event']]
    N.append({'id':r['glidenumber'],'type':k,'title':f"{NAME.get(k,k)} in {name}",'c':c,**({'wide':True} if wide else {}),'level':None,'start':d+'T00:00:00Z','url':'https://glidenumber.net/glide/public/search/details.jsp?glide='+r['docid'],'source':'GLIDE',**({'place':l} if 2<len(l:=clean(r['location']).strip(' .,'))<70 and l!=name else {}),'_g':r['geocode'],'_t':clean(r['comments']),'_n':f"{k} in {name}, {clean(r['location'])[:80]}"})
  N=[x for x in N if x['start']<end]
  if '--no-cohere' not in sys.argv:
    for x,t in zip(N,T(16).map(lambda x:toll(x['_n'],x['start'],x['_t'],x.get('_c',())),N)):
      t=reviewed(x,t)
      if t:x['deaths'],x['toll']=t['deaths'],{k:v for k,v in t.items() if k!='deaths'}
  # The same disaster is often on both lists under different numbers. A GLIDE record gives way to a ReliefWeb one of a related kind,
  # in the same country, that began up to 75 days before it or 20 days after.
  WET={'Flood','Storm','Tropical cyclone','Landslide'};kin=lambda a,b:a==b or {a,b}<=WET
  RW=[x for x in N if x['source']=='ReliefWeb']
  lag=lambda g,r:(when(g['start'])-when(r['start'])).total_seconds()/86400
  # Which countries a ReliefWeb item covers is in its country list, so a storm over several countries counts for each.
  N=RW+[g for g in N if g['source']=='GLIDE' and g.get('deaths',0)>=10 and not any(kin(g['type'],r['type']) and C[g['_g']][0] in r['_c'] and -20<=lag(g,r)<=75 for r in RW)]
  # An earthquake on both lists becomes one item: the USGS record, with the ReliefWeb or GLIDE page and toll added.
  O=[]
  for x in sorted(N,key=lambda x:x['source']!='ReliefWeb'):
    m=[q for q in L if x['type']=='Earthquake' and days(q['start'],x['start'])<2.5 and (km(q['c'],x['c'])<(900 if x.get('wide') else 400) or days(q['start'],x['start'])<1.5 and any(len(n)>3 and n in q['title'] for n in [x['title'].split(' in ')[-1]]))]
    if not m:O.append(x);continue
    q=max(m,key=lambda q:q['mag'])
    if 'report' not in q:q['report']={'title':x['title'],'url':x['url'],'source':x['source']}
    if 'deaths' in x and 'deaths' not in q:q['deaths'],q['toll']=x['deaths'],x['toll']
  L=[x for x in L if x['start']<end]+O
  # Nothing may be both past and live. GDACS lists several live events by country, so those are matched on type, country and start.
  low=lambda s:s.lower()
  def is_live(x):
    return any(l['id']==x['id'] or l['type']!='Earthquake' and low(l['type'])==low(x['type']) and days(l['start'],x['start'])<60 and any(w and w in l['title'] for w in [x['title'].split(' in ')[-1]]) for l in live['items'])
  drop=[x for x in L if is_live(x)];L=[x for x in L if not is_live(x)]
  print('left to the live layer:',[x['id']+' '+x['title'] for x in drop])
  for x in L:
    for k in('_t','_n','_c','_g'):x.pop(k,None)
    if 'deaths' in x and not x['deaths']:del x['deaths']
    # A count from the first week is often far below the final one.
    a=[p.get('asOf') for p in x['toll'].get('parts',[x['toll']])] if 'toll' in x else []
    if a and all(a) and days(max(a)+'T00:00:00Z',x['start'])<=7:x['toll']['early']=True
  L.sort(key=lambda x:x['start'])
  o={'saved':iso(dt.datetime.now(dt.timezone.utc)),'from':START,'to':end[:10],'sources':[
    {'name':'USGS','what':'Earthquakes of magnitude 6.5 and above, or with an orange or red USGS alert','url':'https://earthquake.usgs.gov/fdsnws/event/1/','licence':'Public domain'},
    {'name':'ReliefWeb','what':'Disasters that led to a humanitarian response, updated '+rd,'url':'https://data.humdata.org/dataset/reliefweb-disasters-list','licence':'CC BY'},
    {'name':'GLIDE','what':'Positions, and other disasters whose record reports 10 or more deaths, updated '+gd,'url':'https://data.humdata.org/dataset/global-glide-events','licence':'CC BY-IGO'}],
    'tollsBy':'Cohere Command A+',
    'gaps':'Past GDACS alert levels are not available here, so only earthquakes have a level, from USGS. Floods, storms, droughts and wildfires come from ReliefWeb and GLIDE, which cover wealthier countries less completely. Epidemics and industrial accidents are left out. Death tolls are the latest in each source\'s text and can be lower than the final count.',
    'items':L}
  open(OUT+'.tmp','w').write(json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('{"id"','\n{"id"')+'\n');os.replace(OUT+'.tmp',OUT)
  print(len(L),'items',os.path.getsize(OUT)//1024,'KB',collections.Counter(x['start'][:4] for x in L),collections.Counter(x['type'] for x in L),collections.Counter(x['source'] for x in L),'with tolls',sum('deaths' in x for x in L),'wide',sum('wide' in x for x in L))
if __name__=='__main__':main()
