"""Refresh site/data/live.json, the saved copy behind the live layer. Run from the repository root:
  python3 pipeline/live.py              feeds, then Cohere picks
  python3 pipeline/live.py --no-cohere  feeds only
Feeds: USGS earthquakes, magnitude 4.5 and above, past week; GDACS alerts, from the daily copy on HDX.
Standard library only. The file is replaced only when both feeds were read."""
import csv,datetime as dt,io,json,math,os,re,sys,urllib.request as u
from email.utils import parsedate_to_datetime as pd
USGS='https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson'
PKG='https://data.humdata.org/api/3/action/package_show?id=gdacs-rss-information'
OUT='site/data/live.json'
RANK={'red':3,'orange':2,'green':1,None:0}
iso=lambda t:t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
ms=lambda t:iso(dt.datetime.fromtimestamp(t/1000,dt.timezone.utc))
def get(url):
  with u.urlopen(u.Request(url,headers={'User-Agent':'groundtruth-demo'}),timeout=60) as r:return r.read()
day=lambda s:(lambda d:f'{d:%B} {d.day}')(dt.datetime.fromisoformat(s.replace('Z','+00:00')))
def many(names):
  n=[x.strip() for x in names.split(',') if x.strip()]
  return ' and '.join(n) if len(n)<3 else f"{', '.join(n[:2])} and {len(n)-2} more countries"
def people(s):
  m=re.search(r'([\d.]+)\s*(thousand|million)?\s+in 100km',s)
  return round(float(m[1])*{'thousand':1e3,'million':1e6}.get(m[2],1)) if m else None

place=lambda s:re.sub(r'^0 km [NSEW]+ of ','',s) if s else 'place not given'

def usgs(d):
  """site/live.js repeats these rules for the browser. Change both together."""
  L=[]
  for f in d['features']:
    p=f['properties'];a=p.get('alert')
    if p.get('type')!='earthquake' or p.get('mag') is None:continue
    L.append({'id':f['id'],'type':'Earthquake','title':f"Magnitude {p['mag']:.1f}, {place(p['place'])}",'c':[round(v,3) for v in f['geometry']['coordinates'][:2]],
      # USGS rates only some earthquakes. Unrated ones keep level null. USGS yellow has no GDACS equal and is shown as orange.
      'level':'orange' if a=='yellow' else a,'mag':p['mag'],'depth':round(f['geometry']['coordinates'][2]),'start':ms(p['time']),'updated':ms(p['updated']),'url':p['url'],'source':'USGS'})
  return L

def gdacs(text):
  L=[]
  for r in csv.DictReader(io.StringIO(text)):
    t,ty=r['title'],r['event_type'];g=re.match(r'(Green|Orange|Red)\b',t) or re.search(r'level is (Green|Orange|Red)',r['summary'])
    x={'id':r['id'],'type':ty,'title':f"{ty} in {many(r['country'])}" if r['country'].strip() else ty,'c':[round(float(r['geo_long']),3),round(float(r['geo_lat']),3)],
      'level':g[1].lower() if g else None,'mag':None,'start':iso(pd(r['from_date'])),'updated':iso(pd(r['to_date'])),'url':r['link'].replace('http://','https://'),'source':'GDACS'}
    if ty=='Earthquake':x['mag']=float(r['severity_value']);n=people(t);x.update({'people':n,'peopleIs':'living within 100 km'} if n else {})
    if ty in('Wildfire','Drought') and r['severity_value']:x['area']=round(float(r['severity_value']));x['areaUnit']={'ha':'hectares','km2':'km²'}[r['severity_unit']]
    if ty=='Drought':x['wide']=True  # the point is the middle of a large region, not a place
    m=re.search(r'caused (\d+) deaths and (\d+) displaced',r['summary'])
    if m:  # GDACS writes 0 both for none and for not known, so zeros are left out
      if int(m[1]):x['deaths']=int(m[1])
      if int(m[2]):x['people']=int(m[2]);x['peopleIs']='displaced'
    L.append(x)
  return L

def merge(Q,G):
  """GDACS repeats large USGS earthquakes. Keep the USGS record and add the GDACS rating and population to it."""
  T=lambda x:dt.datetime.fromisoformat(x['start'].replace('Z','+00:00')).timestamp()
  rest=[]
  for g in G:
    q=next((q for q in Q if g['type']=='Earthquake' and abs(T(q)-T(g))<90 and math.dist(q['c'],g['c'])<1.5),None)
    if not q:rest.append(g);continue
    q['gdacs']={k:g[k] for k in('id','url','level','people','peopleIs') if k in g}
    if RANK[g['level']]>=RANK[q['level']]:q['level']=g['level']
    if 'people' in g:q['people'],q['peopleIs']=g['people'],g['peopleIs']
  return order(Q+rest)
order=lambda L:sorted(sorted(L,key=lambda x:x['start'],reverse=True),key=lambda x:(-RANK[x['level']],-x.get('deaths',0)))

def describe(x):
  """One plain passage per event, built only from feed fields. The AI sees nothing else."""
  s=[f"{x['title']}. "+(f"Struck on {day(x['start'])}." if x['type']=='Earthquake' else f"Began {day(x['start'])}, {x['start'][:4]}, last updated {day(x['updated'])}.")]
  if x.get('depth') is not None:s.append(f"Depth {x['depth']} km.")
  s.append(f"Alert level: {x['level'] or 'not rated'}.")
  if x.get('deaths'):s.append(f"Deaths recorded by GDACS: {x['deaths']:,}.")
  if x.get('people',0)>=10:s.append(f"People {x['peopleIs']}: {x['people']:,}.")
  if x.get('area'):s.append(f"Area affected: {x['area']:,} {x['areaUnit']}.")
  return ' '.join(s)

nums=lambda t:set(re.findall(r'\d[\d,.]*\d|\d',t))
nm=lambda t:re.sub(r'\s+',' ',t).strip().strip('."').lower()
ob=lambda p:{'type':'object','properties':p,'required':list(p)}
arr=lambda i:{'type':'array','items':i}
S,B=({'type':t} for t in('string','boolean'))
def ask(prompt,schema,t=0):
  from assess import call
  r=call('/v2/chat',{'model':'command-a-plus-05-2026','temperature':t,'thinking':{'type':'enabled','token_budget':2048},'response_format':{'type':'json_object','json_schema':schema},'messages':[{'role':'user','content':prompt}]})
  try:return json.loads(next(x['text'] for x in r['message']['content'] if x['type']=='text'))
  except Exception:return None

def picks(L,n=5):
  """Rerank 5 makes a shortlist, Command A+ picks from it and writes one sentence each. A sentence is kept only if its quote and
  numbers are in the feed text and a second Command A+ pass finds it supported."""
  sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'cohere'))
  from assess import call
  D={x['id']:describe(x) for x in L};ids=list(D)
  r=call('/v2/rerank',{'model':'rerank-v5.0-pro','query':'Disasters doing the most harm to people now: many deaths, many people displaced, or an orange or red alert near many people','documents':[D[i] for i in ids],'top_n':16})
  short=[ids[x['index']] for x in r['results']]
  # Left alone, the model can fill the list with droughts and skip the deadliest event, so three rules are checked in code.
  I={x['id']:x for x in L};must=set()
  for k in('deaths','displaced'):
    b=max(L,key=lambda x:x.get('deaths',0) if k=='deaths' else x.get('people',0) if x.get('peopleIs')=='displaced' else 0)
    if b.get('deaths' if k=='deaths' else 'people'):must.add(b['id'])
  short+=[i for i in must if i not in short]
  src='\n'.join(f'[{i}] {D[i]}' for i in short);why=''
  for t in(0,.2,.4,.6,.8):
    a=ask(f"""These are current disaster records from public feeds.

{src}

Pick the {n} that matter most for people. Weigh deaths, people displaced, alert level and people living nearby. Include the record with the most deaths and the one with the most people displaced. Pick at most two droughts.
For each give its id, one plain sentence of at most 24 words, and a quote copied exactly from its record that supports the sentence.
The sentence names the place and states the one or two figures that made you pick it, such as "Floods in Chad have killed 12 people and displaced 4,310." or "10,500 people live within 100 km of the earthquake at Tonopah, Nevada." Add no judgement, comparison or adjective such as severe, major, highest or significant.
Use only the record. Copy numbers exactly, as digits, never rounded or in words. Do not guess causes, damage, trends or what happens next. People living near an earthquake are not all affected by it, so never say they were. An alert level is a rating, not a measured effect. Do not mention ids or records in the sentence.{why}""",ob({'picks':arr(ob({'id':S,'text':S,'quote':S}))}),t)
    if not a:continue
    P=a['picks'];e=[]
    if len(P)!=n or len({p['id'] for p in P})!=n:e.append(f'give {n} different ids')
    got={p['id'].strip('[] ') for p in P}
    if must-got:e.append('missing the most deaths or most displaced: '+', '.join(must-got))
    if sum(I[i]['type']=='Drought' for i in got if i in I)>2:e.append('more than two droughts')
    for p in P:
      p['id']=p['id'].strip('[] ');p['quote']=re.sub(r'^\[\w+\] ?','',p['quote']);d=D.get(p['id']) if p['id'] in short else None
      if not d:e.append('unknown id '+p['id']);continue
      if nm(p['quote']) not in nm(d) or len(p['quote'])<8:e.append('not an exact quote: '+p['quote'][:80])
      if nums(p['text'])-nums(d):e.append('number not in record: '+p['text'])
      if re.search(r'\b(hundred|thousand|million|severe|significant|major|massive|highest|worst|deadliest)\b',p['text'],re.I):e.append('rounded number or judgement: '+p['text'])
      if len(p['text'].split())>28:e.append('too long: '+p['text'])
    if not e:
      v=ask('Check each sentence against its record. It is supported only if the record states it. Be strict about numbers, places, causes and certainty.\n\n'+'\n'.join(f"Sentence {i}: {p['text']}\nRecord {i}: {D[p['id']]}\n" for i,p in enumerate(P)),ob({'checks':arr(ob({'reason':S,'supported':B}))}))
      if not v or len(v['checks'])!=n:e=['checker failed']
      else:e=[f"unsupported: {P[i]['text']} ({x['reason']})" for i,x in enumerate(v['checks']) if not x['supported']]
    if not e:return [{**p,'record':D[p['id']]} for p in P],short
    print('rejected:',e);why='\nAn earlier answer was rejected: '+'; '.join(e)[:600]
  return [],short

if __name__=='__main__':
  now=iso(dt.datetime.now(dt.timezone.utc));q=json.loads(get(USGS));pk=json.loads(get(PKG))['result']
  f=next(r for r in pk['resources'] if r['format'].upper()=='CSV');G=gdacs(get(f['url']).decode('utf-8-sig'))
  L=merge(usgs(q),G)
  assert len(G)>5 and q['features'],'a feed came back nearly empty, so the old copy is kept'
  o={'saved':now,'sources':[
    {'name':'USGS','what':'Earthquakes of magnitude 4.5 and above, past 7 days','updated':ms(q['metadata']['generated']),'url':'https://earthquake.usgs.gov/earthquakes/feed/','licence':'Public domain'},
    {'name':'GDACS','what':'Disaster alerts, from the daily copy on the Humanitarian Data Exchange','updated':iso(dt.datetime.fromisoformat(f['last_modified']).replace(tzinfo=dt.timezone.utc)),'url':'https://data.humdata.org/dataset/gdacs-rss-information','licence':'CC BY'}],
    'picks':[],'items':L}
  if '--no-cohere' not in sys.argv:
    o['picks'],short=picks(L);o['picksBy']='Cohere Rerank 5 and Command A+';print('shortlist',short)
  tmp=OUT+'.tmp';open(tmp,'w').write(json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('{"id"','\n{"id"')+'\n');os.replace(tmp,OUT)
  print(len(L),'events,',os.path.getsize(OUT)//1024,'KB')
  for p in o['picks']:print('-',p['text'],'|',p['record'])
