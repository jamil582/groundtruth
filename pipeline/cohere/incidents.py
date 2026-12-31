import json,re,math
from concurrent.futures import ThreadPoolExecutor as T
from assess import call,assess
from var import run
C={c['id']:c for k in range(3) for c in json.load(open(f'all{k}.json'))};sc=json.load(open('scores.json'));SC={c['id']:c for c in json.load(open('sitecells.json'))}
S=json.load(open('site/data/sites.json'));N=json.load(open('site/data/needs.json'));H={h['name']:h for h in json.load(open('site/data/health.json'))};RD=json.load(open('site/data/roads.json'));D={d['id']:d for d in json.load(open('reports.json'))};M=json.load(open('match.json'))
TOP=set(sorted(sc,key=lambda k:-sc[k])[:200])
km=lambda a,b:math.hypot((a[0]-b[0])*109.4,(a[1]-b[1])*110.6)
def build(s):
  cs=sorted([c for c in SC.values() if c['site']==s['id'] and c['id'] in sc],key=lambda c:-sc[c['id']]);ok=[c for c in cs if c['ok']]
  docs=[];meta={}
  def add(i,kind,title,text,**x):docs.append({'id':i,'data':{'title':title,'text':text}});meta[i]={'kind':kind,'title':title,'text':text,**x}
  hi=[c for c in cs if c['id'] in TOP];un=[c for c in hi if not c['ok']]
  add('cells','image','Damage checks from satellite images, June 29',f"{s['name']}: {len(cs)} cells about 50 metres wide were checked. Volunteers confirmed damage in {len(ok)} of them.")
  pl=lambda n:f"{n} cell{'' if n==1 else 's'}"
  add('signal','image','Embed 5 damage signal',f"{s['name']}: {pl(len(hi)) if hi else 'no cells'} here rank among the 200 strongest damage signals on the coast."+(f" Volunteers did not confirm damage in {pl(len(un))} of these." if un else ''),cells=[c['id'] for c in un])
  for n,c in enumerate(cs[:4],1):
    r=run(c,0,2048) if 'pre' in c else assess(c,'a',1024)
    if not r or r['damage'] in('none visible','cannot tell'):continue
    t=r['after'] if 'after' in r else r['evidence']
    add(f'img{n}','cell',f'Image note, cell {n}',f"{t} Volunteers marking damage here: {round(c['share']*c['n'])} of {c['n']}.",c=[round(v,5) for v in c['c']],before=r.get('before'),cell=c['id'])
  for d in ('2026-06-29','2026-08-15'):
    q=[r for r in RD if r['date']==d and km(r['c'],s['c'])<1.5]
    if q:add('road'+d[5:].replace('-',''),'road',f"Road reports, {'June 29' if '06' in d[5:7] else 'August 15'}",f"Volunteers marked {len(q)} possible road blockage{'s' if len(q)>1 else ''} within 1.5 km, unverified."+(''.join(f" One near {r['loc']}: {r['type']}." for r in q if r['loc'])),c=q[0]['c'])
  if not any(k.startswith('road') for k in meta):add('road0','road','Road reports, June 29 and August 15','Volunteers marked no road blockage within 1.5 km of this place on either date. That does not prove the roads were open.')
  n=N[s['parish']];add('needs','needs',f"Needs in {n['name']} parish, July 1 to 3",f"{n['n']} people interviewed rated the parish {n['impact'].lower()}. Priority needs, in order: "+'; '.join(' or '.join(x) for x in n['needs'])+'.')
  h=H[s['near']];add('health','health',f"{h['name']}, supplies",f"The nearest assessed health centre is {h['name']}, {s['km']} km away in a straight line. Of {h['n']} medicines and supplies checked, {h['none']} were missing and {h['part']} partly in stock. {'None were' if not h['full'] else str(h['full'])+' were'} fully in stock.",c=h['c'])
  for i,v in M[s['id']][:5]:
    if v>=.35 and i not in('R54','R39'):add(i,'report',{'wiki':'Wikipedia: '+D[i]['sec'],'imc':'International Medical Corps, October 15'}[D[i]['src']],D[i]['text'],rel=v)
  G={'damage':(['cells','img','R'],'What is damaged at this place, and what is the evidence? Each image note describes one 50 metre cell, not the whole place, so say "in one cell" or "in some cells" when you use one. Give the number of cells volunteers confirmed. If a report names buildings or places here, name them.'),
     'access':(['road','R'],'Which road or bridge problems affect this place, and are they verified? If none are reported, say so. Write only about roads and bridges.'),
     'people':(['needs','health'],'What are the three top needs in the parish, and how well stocked is the nearest health centre? Name the health centre.'),
     'next':(['signal','road06','road08'],'What should a person on the ground check first here, and why? Start with a verb. Prefer the cells where the damage signal is strong but volunteers did not confirm damage, and give how many there are. If there are none, use the unverified road blockages.')}
  L=[]
  for k,(pre,ask) in G.items():
    ds=[d for d in docs if any(d['id'].startswith(x) for x in pre) and not(k=='access' and d['id'][0]=='R' and not re.search(r'\b(road|bridge|highway)',d['data']['text']))]
    if k=='next' and not meta['signal']['cells'] and not any(d['id'][:5]=='road0' and d['id']!='road0' for d in ds):ds=[d for d in docs if d['id'] in('health','cells')]
    src='\n'.join(f"[{d['id']}] {d['data']['title']}: {d['data']['text']}" for d in ds);best=None;why=''
    for t in(0,.2,.4,.6,.8):
      r=js(f"{ask}\n\nPlace: {s['name']}, La Guaira state, Venezuela.\n\nSources:\n{src}\n\nAnswer from the sources only, as one to three claims. Write the claims for a reader: never mention a source id, the word source, an image note or a quotation in the claim text. Say what happened in the past tense, in natural grammar. Each claim is one plain, complete sentence of at most 22 words, with the id of the one source that supports it and a quote copied exactly, character for character, from that source. If a source covers a parish, the whole state or another place, say so in the claim. Copy numbers as digits. Do not name private people.{why}",CL,t)
      if not r:continue
      e=[]
      for c in r['claims']:
        c['source']=c['source'].strip('[] ');c['quote']=re.sub(r'^\[\w+\] ?','',c['quote']);c['quote']=c['quote'].removeprefix(meta.get(c['source'],{}).get('title','~')+': ')
        if re.search(r'[\[\]"“]|\bsources?\b|\bR\d+\b|\b(road|img)\d|collapse connects|[Ii]mage note',c['text']):e.append('claim text must read as a plain sentence, without source ids or quotation marks')
        m=meta.get(c['source'])
        if not m or c['source'] not in [d['id'] for d in ds]:e.append('unknown source '+c['source']);continue
        if nm(c['quote']) not in nm(m['text']+' '+m['title']) or len(c['quote'])<4:e.append('not an exact quote: '+c['quote'][:60])
        if nums(c['text'])-nums(m['text']+' '+m['title']+s['name']):e.append('number not in source: '+c['text'][:60])
        if len(c['text'].split())>30:e.append('too long')
      if not e:
        v=js('Check each claim against its source. A claim is supported only if the source states it. Be strict about places, numbers, causes and certainty. An instruction to go and check something is supported if the reason it gives is.\n\n'+'\n'.join(f"Claim {i}: {c['text']}\nSource {i}: {meta[c['source']]['title']}. {meta[c['source']]['text']}\n" for i,c in enumerate(r['claims'])),VS,0)
        if not v or len(v['checks'])!=len(r['claims']):e=['checker failed']
        else:e=[f"unsupported: {r['claims'][i]['text']} ({x['reason']})" for i,x in enumerate(v['checks']) if not x['supported']]
      if not e:best={'k':k,'claims':r['claims'],'try':t};break
      RJ.append(1);print('REJ',s['id'],k,e);why='\nAn earlier answer was rejected: '+'; '.join(e)[:400]
    if not best:  # no answer passed: show the records themselves, not AI text
      best={'k':k,'raw':True,'claims':[{'text':d['data']['text'],'source':d['id'],'quote':d['data']['text']} for d in ds if d['id'][:4]=='road' or d['id'] in('cells','needs','health','signal')][:2]}
    L.append(best)
  return {'id':s['id'],'lines':L,'docs':meta}
RJ=[]
WD=dict(zip('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(),map(str,range(1,21))))
nums=lambda x:set(re.findall(r'\d[\d,.]*\d|\d',x))|{WD[w] for w in re.findall(r'[a-z]+',x.lower()) if w in WD and w!='one'}
nm=lambda x:re.sub(r'\s+',' ',x).strip().strip('."').lower()
ob=lambda p:{'type':'object','properties':p,'required':list(p)}
CL=ob({'claims':{'type':'array','items':ob({'text':{'type':'string'},'source':{'type':'string'},'quote':{'type':'string'}})}});VS=ob({'checks':{'type':'array','items':ob({'reason':{'type':'string'},'supported':{'type':'boolean'}})}})
def js(p,sch,t):
  r=call('/v2/chat',{'model':'command-a-plus-05-2026','temperature':t,'thinking':{'type':'enabled','token_budget':1024},'response_format':{'type':'json_object','json_schema':sch},'messages':[{'role':'user','content':p}]})
  try:return json.loads(next(x['text'] for x in r['message']['content'] if x['type']=='text'))
  except Exception:return None
if __name__=='__main__':
  O=list(T(8).map(build,S));json.dump(O,open('incidents.json','w'),ensure_ascii=False)
  print(len(RJ),'answers rejected; raw',sum('raw' in l for o in O for l in o['lines']))
  for o in O:
    print('##',o['id'])
    for l in o['lines']:print(' ',l['k'],l.get('try'),*[f"{c['text']} [{c['source']}: {c['quote'][:50]}]" for c in l['claims']])
