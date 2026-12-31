"""The decision desk's agent. Command A+ looks records up with tools, then compares three options and recommends one.
Each question is run ten times with the options in a different order, to see how steady the recommendation is.
Every quote and number is checked in code, then a second pass checks that the records support each sentence.
Run from the repository root after pipeline/desk.py: python pipeline/cohere/decide.py. Writes site/data/desk.json."""
import json,math,os,random,re,sys,collections
from concurrent.futures import ThreadPoolExecutor as T
sys.path.insert(0,os.path.dirname(__file__))
from assess import call
M='command-a-plus-05-2026';RUNS=10
REC=json.load(open('site/data/desk-records.json'))
QS=[
 {'id':'supplies','asof':'June 27','step':1,'q':'Which health centre should get the first supply truck?','aim':'Help the most patients soonest, with a truck that can get there.','options':'health centre','kinds':['health centre','bridge'],'verb':'Send the first truck to',
  'pro':'still treating patients; many patients or injuries; patients who could not be treated; more supplies missing; access routes not blocked','con':'not treating patients; access routes blocked; fewer supplies missing than elsewhere; patient or injury numbers not given; power or water cut'},
 {'id':'roads','asof':'July 2','step':3,'q':'Which road report should a crew check first?','aim':'Restore the access that matters most for reaching health care and delivering aid.','options':'road report','kinds':['road report','health centre','bridge'],'verb':'Check first:',
  'pro':'a major blockage; marked on both dates; close to a health centre that is treating patients','con':'a minor blockage; size not given; marked on one date only; farther from a health centre'},
 {'id':'water','asof':'July 4','step':3,'q':'Which parish should get the first safe water delivery?','aim':'Reach the people with the greatest need for water, in a place trucks can get to.','options':'parish','kinds':['parish','bridge'],'verb':'Deliver water first to',
  'pro':'safe water named as the first need; severely affected; many people displaced; electricity not enough; can be reached','con':'safe water ranked lower or tied with another need; rated only moderately affected; about 25% or fewer displaced; hard to reach; only 2 or 3 people interviewed'},
 {'id':'survey','asof':'July 14','step':4,'q':'Which place should a ground team survey first?','aim':'Find damage that may have been missed in the satellite checks.','options':'place','kinds':['place','parish','road report','bridge'],'verb':'Survey first:',
  'pro':'many strong signals that volunteers did not confirm; many flagged areas left unconfirmed; no clear image from before','con':'few strong signals left unconfirmed; much of the damage already confirmed; a clear image from before is available'}]
WD=dict(zip('one two three four five six seven eight nine ten eleven twelve'.split(),map(str,range(1,13))))
nums=lambda x:set(re.findall(r'\d[\d.]*\d|\d',x.replace(',','')))|{WD[w] for w in re.findall(r'[a-z]+',x.lower()) if w in WD and w!='one'}
nm=lambda x:re.sub(r'\s+',' ',x).strip().strip('."“”').lower()
ob=lambda p:{'type':'object','properties':p,'required':list(p)};st={'type':'string'};ar=lambda x:{'type':'array','items':x}
CL=ob({'text':st,'evidence':ar(ob({'record':st,'quote':st}))})
fn=lambda n,d,p,r:{'type':'function','function':{'name':n,'description':d,'parameters':{'type':'object','properties':p,'required':r}}}
TOOLS=[fn('list_records','List the ids and names of the records of one kind.',{'kind':{**st,'enum':['health centre','parish','road report','place','bridge']}},['kind']),
 fn('read_records','Read the full text of up to eleven records.',{'ids':ar(st)},['ids']),
 fn('measure_distance','Straight-line distance in kilometres between two records.',{'from':st,'to':st},['from','to'])]
def chat(ms,t,seed,**k):return call('/v2/chat',{'model':M,'temperature':t,'seed':seed,'thinking':{'type':'enabled','token_budget':2048},'messages':ms,**k})
def js(p,sch,t,seed=0):
  r=chat([{'role':'user','content':p}],t,seed,response_format={'type':'json_object','json_schema':sch})
  try:return json.loads(next(x['text'] for x in r['message']['content'] if x['type']=='text'))
  except Exception:return None
def look(q,seed):
  """The tool loop. Returns the records it read, the distances it measured, and what it did."""
  rnd=random.Random(seed);seen={};trace=[];ok={i:r for i,r in REC.items() if r['kind'] in q['kinds']}
  def tool(n,a):
    if n=='list_records':
      L=[{'id':i,'name':r['name'],'date':r['date']} for i,r in ok.items() if r['kind']==a.get('kind')];rnd.shuffle(L);trace.append(f"Listed {len(L)} {a.get('kind')} record{'' if len(L)==1 else 's'}" if L else f"Looked for {a.get('kind')} records and found none for this date");return L or 'No records of this kind exist for this date.'
    if n=='read_records':
      I=[i for i in a.get('ids',[]) if i in ok][:11];new=[i for i in I if i not in seen];seen.update({i:ok[i] for i in I})
      if new:trace.append('Read '+', '.join(ok[i]['name'] for i in new))
      return [{'id':i,'title':ok[i]['t'],'text':ok[i]['x']} for i in I] or 'No such records.'
    if n=='measure_distance':
      x,y=ok.get(a.get('from')),ok.get(a.get('to'))
      if not x or not y or not x['c'] or not y['c']:return 'One of these has no known position.'
      d=round(math.hypot((x['c'][0]-y['c'][0])*math.cos(math.radians(10.6))*111.32,(x['c'][1]-y['c'][1])*110.6),1);k=f"d-{a['from']}-{a['to']}"
      note=' Parish positions are a point near the middle of the parish.' if 'parish' in(x['kind'],y['kind']) else ''
      seen[k]={'t':'Distance measured on the map','x':f"{x['name']} is {d} km from {y['name']} in a straight line.{note}",'u':None};trace.append(f"Measured {x['name']} to {y['name']}: {d} km");return {'id':k,'text':seen[k]['x']}
    return 'Unknown tool.'
  ms=[{'role':'system','content':'You prepare a decision for a disaster response coordinator, who will approve or reject it. Use the tools to look up records. Read every record that could be an option before you narrow them down, and look for reasons against each one as well as for it. Do not guess. When you have enough, reply with one sentence saying which three options you would compare.'},
   {'role':'user','content':f"It is {q['asof']}, 2026, after the June 24 earthquakes on the La Guaira coast of Venezuela.\nQuestion: {q['q']}\nAim: {q['aim']}\nCounts in favour: {q['pro']}.\nCounts against: {q['con']}.\nThe options are records of the kind \"{q['options']}\"."}]
  for _ in range(10):
    r=chat(ms,.3,seed,tools=TOOLS)
    if not r:break
    m=r['message'];tc=m.get('tool_calls')
    if not tc:break
    ms.append({k:v for k,v in m.items() if k in('role','content','tool_calls','tool_plan') and v})
    for c in tc:
      try:a=json.loads(c['function']['arguments'] or '{}')
      except ValueError:a={}
      ms.append({'role':'tool','tool_call_id':c['id'],'content':json.dumps(tool(c['function']['name'],a),ensure_ascii=False)})
  return seen,trace
def pick(q,seen,seed):
  """Choose three options and a recommendation from what was looked up. No prose yet."""
  ids=[i for i in seen if seen[i].get('kind')==q['options']];random.Random(seed).shuffle(ids)
  src='\n'.join(f"[{i}] {seen[i]['t']}: {seen[i]['x']}" for i in ids+[i for i in seen if i not in ids])
  for t in(.3,.5,.7):
    r=js(f"{INTRO(q)}\n\nWhat was looked up:\n{src}\n\nChoose the three strongest options, by id, from: {', '.join(ids)}. Then choose the one to recommend.",ob({'options':ar({**st,'enum':ids}),'recommended':{**st,'enum':ids}}),t,seed) if len(ids)>2 else None
    if r and len(set(r['options']))==3==len(r['options']) and r['recommended'] in r['options']:return r
INTRO=lambda q:f"It is {q['asof']}, 2026, after the June 24 earthquakes on the La Guaira coast of Venezuela. Prepare this decision for a coordinator who will approve or reject it.\nQuestion: {q['q']}\nAim: {q['aim']}\nCounts in favour: {q['pro']}.\nCounts against: {q['con']}."
cut=lambda x:re.split(r'(?<=[.])\s+(?=[A-Z0-9])',x)
CL=ob({'text':st,'evidence':ar(st)})
RULES="""Each claim is one plain, natural sentence of at most 20 words. It only restates what its evidence says: never add what a fact means, causes, limits, allows, suggests or indicates, and never guess. Evidence is the numbers in square brackets of the sentences it restates, one to three, or one or two for each place when comparing, such as h9.2. Write numbers as digits, never as words. Past tense for what was seen or said. Never mention sentence numbers or sources in the claim text."""
def check(c,seen):
  """Turn sentence numbers into exact quotes, then check the numbers and the wording."""
  E=[]
  for v in c['evidence']:
    i,_,n=v.strip('[] ').rpartition('.')
    if i not in seen or not n.isdigit() or not 1<=int(n)<=len(cut(seen[i]['x'])):return ['unknown source '+v]
    E.append({'record':i,'quote':cut(seen[i]['x'])[int(n)-1]})
  if not 1<=len(E)<=6:return ['evidence missing or too long']
  c['evidence']=E;e=[];src=' '.join(v['quote']+' '+seen[v['record']]['t'] for v in E)+' '+' '.join(v['quote'] for v in E)
  if nums(re.sub('(?i)of these three|the other two','',c['text']))-nums(src):e.append('number not in the quoted sentences')
  if len(c['text'].split())>30:e.append('too long')
  if re.search(r'[\[\]"“]|\b[hprsHPRS]\d{1,2}\b|\b[Ss]entence|\b[Rr]ecords?\b|limiting|suggest|indicat|allowing|which may|could delay',c['text']):e.append('wording')
  return e
def support(C,seen):
  """Second pass, one claim at a time: do the records behind it say this?"""
  def one(c):
    v=js('Does the evidence support the claim? It is supported if the evidence states it, or if it follows directly by comparing or counting what the evidence states. Be strict about places, numbers, causes and certainty, and about anything the claim adds. If the claim says "of these three", the evidence must cover all three.\n\nClaim: '+c['text']+'\n\nEvidence:\n'+'\n'.join(f"About {seen[v['record']]['t']}: {v['quote']}" for v in c['evidence']),ob({'reason':st,'supported':{'type':'boolean'}}),0)
    return bool(v and v['supported']),(v or {}).get('reason','')
  return list(T(6).map(one,C))
def fits(q,c,side,n):
  """Does the fact belong on this side? Judged only against the stated reasons."""
  v=js(f"Question: {q['q']}\nCounts in favour of an option: {q['pro']}.\nCounts against an option: {q['con']}.\n\nFact about one option, {n}: {c['text']}\n\nUsing only those two lists, does this fact count in favour, against, or neither? If it mixes both, answer neither.",ob({'reason':st,'side':{**st,'enum':['in favour','against','neither']}}),0)
  return bool(v) and v['side']==side
def leads(q,c,n):
  """Does the comparison show the recommended option ahead on something that counts?"""
  v=js(f"Question: {q['q']}\nCounts in favour of an option: {q['pro']}.\nCounts against an option: {q['con']}.\n\nComparison: {c['text']}\n\nUsing only those two lists, does this comparison show {n} doing better than at least one of the other options, and no worse than the others on that same point? If they are all equal, or if it sets different kinds of figures against each other, such as patients against injuries, answer false.",ob({'reason':st,'ahead':{'type':'boolean'}}),0)
  return bool(v) and v['ahead']
def claims(q,seen,use,ask,used=(),side=None,every=()):
  """Ask for a few claims, keep the ones that pass every check, and ask again if fewer than two are left."""
  src='\n'.join(f"{seen[i]['t']}\n"+'\n'.join(f"[{i}.{n}] {x}" for n,x in enumerate(cut(seen[i]['x']),1)) for i in use);keep=[];why=[]
  key=lambda c:{(v['record'],v['quote']) for v in c['evidence']}
  for t in(.2,.4,.6,.8):
    r=js(f"{INTRO(q)}\n\n{src}\n\n{ask}\n\n{RULES}"+(' Already used, so pick other facts: '+' '.join(k['text'] for k in[*used,*keep]) if keep or used else ''),ob({'claims':ar(CL)}),t);C=[]
    for c in (r or {}).get('claims',[])[:4]:
      e=check(c,{i:seen[i] for i in use})
      if not e and not set(every)<={v['record'] for v in c['evidence']}:e=['leaves an option out of the comparison']
      if e:print('REJ',q['id'],c['text'],'|',e,flush=True)
      else:C.append(c)
    for c,(ok,why) in zip(C,support(C,seen)):
      if not ok:print('REJ',q['id'],c['text'],'|',why[:110],flush=True)
      elif every and not leads(q,c,seen[every[0]]['name']):print('SIDE',q['id'],'why',c['text'],flush=True)
      elif side and not fits(q,c,side,seen[use[0]]['name']):print('SIDE',q['id'],side,c['text'],flush=True)
      elif not any(key(c)<=key(k) or key(k)<=key(c) for k in[*used,*keep]):keep.append(c)
    if len(keep)>1:break
  return keep[:2]
def brief(q,seen,r):
  O=r['options'];near=lambda i:[i]+[k for k in seen if k.startswith('d-') and i in k.split('-') and re.search(r'[\d.]+ km',seen[k]['x'])[0] not in seen[i]['x']]+[k for k in seen if seen[k].get('kind') not in(None,q['options']) and k!='bridge' and seen[k]['name'].replace(' parish','') in seen[i]['x']]+(['bridge'] if 'bridge' in seen and 'Caraballeda' in seen[i]['x']+seen[i]['name'] else [])
  def both(i):
    n=seen[i]['name'];f=claims(q,seen,near(i),f"Give two claims with the strongest facts in favour of choosing {n}. Use only facts that count in favour, and start with the one that matters most.",(),'in favour')
    return {'id':i,'for':f,'against':claims(q,seen,near(i),f"Give two claims with facts that count against choosing {n}. Start with the one that matters most. If only one fact counts against it, give one claim.",f,'against')}
  rest=list(dict.fromkeys(j for i in O for j in near(i)));n=seen[r['recommended']]['name']
  why=claims(q,seen,rest,f"{n} is recommended over {' and '.join(seen[i]['name'] for i in O if i!=r['recommended'])}. Give two claims that compare it with the other two on the facts that matter most for the aim. Each claim must cover all three places, with evidence for each, on one point where the recommended place comes out ahead. Write them as full sentences with verbs, for example: Alpha had 9 injuries, more than Beta with 4 and Gamma with 2.",every=[r['recommended']]+[i for i in O if i!=r['recommended']])
  return {'options':list(T(3).map(both,O)),'recommended':r['recommended'],'why':why}
def run(a):
  q,seed=a;seen,trace=look(q,seed);return q['id'],seed,seen,trace,pick(q,seen,seed)
def finish(q,R):
  G=[x for x in R if x[0]==q['id'] and x[4]];n=collections.Counter(x[4]['recommended'] for x in G);top=n.most_common(1)[0][0]
  # Write up the run that agrees most with the others, on the pick first and then on the other two options.
  oc=collections.Counter(i for x in G for i in x[4]['options']);x=max((x for x in G if x[4]['recommended']==top),key=lambda x:sum(oc[i] for i in x[4]['options']));_,_,seen,trace,p=x;r=brief(q,seen,p);docs={}
  for o in r['options']:o.update(name=REC[o['id']]['name'],c=REC[o['id']]['c'],facts=REC[o['id']]['facts'])
  r['options'].sort(key=lambda o:(o['id']!=top,-oc[o['id']]))
  for c in [c for o in r['options'] for c in o['for']+o['against']]+r['why']:
    for v in c['evidence']:d=seen[v['record']];docs[v['record']]={k:d.get(k) for k in('t','x','u')}
  return {**{k:q[k] for k in('id','asof','step','q','aim','pro','con')},**r,'trace':trace,'runs':len(G),'picks':[[REC[i]['name'],k] for i,k in n.most_common()]},docs
if __name__=='__main__':
  R=list(T(20).map(run,[(q,s) for q in QS for s in range(1,RUNS+1)]));out=[];docs={}
  for d,x in T(4).map(lambda q:finish(q,R),QS):
    out.append(d);docs.update(x);print('\n##',d['q'],d['picks'],d['runs'],'valid; steps',d['trace'])
    for o in d['options']:
      print(' *',o['name']);[print('    ',s,c['text'],[v['record'] for v in c['evidence']]) for s in('for','against') for c in o[s]]
    for c in d['why']:print('   WHY',c['text'],[v['record'] for v in c['evidence']])
  json.dump({'model':'Cohere Command A+','questions':out,'docs':docs},open('site/data/desk.json','w'),ensure_ascii=False,indent=1)
