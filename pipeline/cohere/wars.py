"""Writes the short brief for each war file with Command A+, checks every quote and number in code,
then has a second Command A+ pass judge whether the source supports the sentence.
Run from pipeline/cohere: python wars.py ../../site/events"""
import json,re,sys
from assess import call
ob=lambda p:{'type':'object','properties':p,'required':list(p)}
nm=lambda x:re.sub(r'\s+',' ',x.replace('’',"'")).strip().strip('."').lower()
def js(p,sch,t):
  r=call('/v2/chat',{'model':'command-a-plus-05-2026','temperature':t,'thinking':{'type':'enabled','token_budget':2048},'response_format':{'type':'json_object','json_schema':sch},'messages':[{'role':'user','content':p}]})
  try:return json.loads(next(x['text'] for x in r['message']['content'] if x['type']=='text'))
  except Exception:return None
def values(x):  # every number, with 'million' and 'billion' worked out, and how finely it was written
  o=[];x=re.sub(r'\b(two|three|four|five)(?= million| billion)',lambda m:str(dict(two=2,three=3,four=4,five=5)[m[0]]),x)
  for a,u in re.findall(r'(\d[\d,]*(?:\.\d+)?)\s*(million|billion)?',x):
    m={'million':1e6,'billion':1e9}.get(u,1);v=a.rstrip(',').replace(',','');o.append((float(v)*m,m*10**-len(v.partition('.')[2])))
  return o
def numbers_ok(text,src):  # a number must be in the source, or be a source number rounded to the digits shown
  S=[v for v,_ in values(src)]
  return all(any(abs(s-v)<=(step/2+1e-6 if step>1 or s!=round(s) else 1e-6) for s in S) for v,step in values(text))
def tidy(t):  # formatting only: round long figures, digits for spelled numbers, a missing 'The'
  def r(m):
    v=int(m[0].replace(',',''));return f'{v/1e9:.1f} billion' if v>=1e9 else f'{v/1e6:.1f} million'
  t=re.sub(r'\d{1,3}(?:,\d{3}){2,}',r,t.strip().strip('"“”'))
  t=re.sub(r'\b(two|three|four|five)(?= million| billion)',lambda m:str(dict(two=2,three=3,four=4,five=5)[m[0]]),t).replace('internally displaced persons','displaced people').replace(' percent','%').replace(' per cent','%')
  return re.sub(r'^(?=(UN|IPC|World Bank|Financial) )','The ',t)
ASK={  # what each sentence is about, its one source, and how to name who said it
 'sudan':[('d1','how many people are displaced inside Sudan','the UN migration agency (IOM)'),('d1','how many people have returned to their home areas, mostly from elsewhere inside Sudan, and which state received the most','IOM'),('d2','how many people faced hunger, and what share of those analysed','the IPC hunger analysis'),('d5','damage to structures in El Fasher','the UN satellite centre (UNOSAT)'),('d4','how much of the aid plan was funded',"the UN's Financial Tracking Service")],
 'ukraine':[('d3','how many people are displaced inside Ukraine and for how long','the UN-led aid plan for Ukraine, issued in January 2026'),('d2','damage to housing','the World Bank'),('d1','total damage and the three regions with the most','a joint assessment by the World Bank and partners'),('d3','how the number of people in need of aid in 2026 compares with 2025','the UN-led aid plan for Ukraine'),('d4','how much of the aid plan was funded',"the UN's Financial Tracking Service")],
 'gaza':[('d2','how many people live in tents','the UN aid office (OCHA)'),('d1','the share of structures destroyed or damaged','OCHA, citing the UN satellite centre (UNOSAT)'),('d6','which governorate has the most damaged or destroyed structures, and how many of those were destroyed','the UN satellite centre (UNOSAT)'),('d1','how many people need shelter assistance, and the share of the population','OCHA, in its December 2, 2026 snapshot'),('d3','how many people were projected to face hunger','the IPC hunger analysis'),('d5','how much of the aid appeal was funded, and that the appeal also covers the West Bank',"the UN's Financial Tracking Service")]}
undated=lambda x:re.sub(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2},? \d{4}|\b\d{1,2} (?:January|June|October|December) \d{4}|\b20\d\d\b|\d+(?:,\d{3})* states|Phase \d','',x)
def claim(e,k,ask,who):
  d=e['docs'][k];why=''
  for t in(0,.2,.4,.6,.8):
    r=js(f"""Write one plain, complete sentence for a general reader about {ask}, in {e['place']}, from the source only.
Use at most 30 words, in natural English, like a careful news report. Attribute it to {who} and give the date or period the figure refers to, once each.
Write numbers as digits, rounded to millions or billions with one decimal when large, for example 8.6 million or US$2.9 billion. Never use the abbreviations IDP or NFI. Call Phase 3 or above "crisis-level hunger or worse".
If the source calls its figure preliminary, estimated or projected, say so. Do not write about fighting, armed groups, weapons, blame or tactics.
Also give a quote copied exactly, character for character, from the source text. The quote must not contain "…".

Source: {d['t']}, {d['date']}
Text: {d['x']}{why}""",ob({'text':{'type':'string'},'quote':{'type':'string'}}),t)
    if not r:continue
    r['quote']=r['quote'].strip().strip('"“”');r['text']=tidy(re.sub(r'[\u202f\u00a0]',' ',r['text']));E=[]
    if nm(r['quote']) not in nm(d['x']) or len(r['quote'])<8:E.append('not an exact quote: '+r['quote'][:70])
    if not numbers_ok(r['text'],' '.join((d['t'],d['date'],d['x'],who))):E.append('number not in source: '+r['text'][:80])
    q=undated(r['quote'])
    if not any(numbers_ok(m[0],q) for m in re.finditer(r'\d[\d,.]*\d(?: million| billion)?|\d+',undated(r['text'])) if m.start()==re.search(r'\d',undated(r['text'])).start()):E.append('the quote must contain the first figure in the sentence')
    if re.search('more than|over ',r['quote'],re.I) and not re.search('more than|over |at least',r['text'],re.I):E.append('keep "more than" from the source')
    if re.search(r'returned to Sudan|[a-z]%|, .* says? ',r['text']):E.append('wrong or clumsy wording: '+r['text'][:80])
    if len(r['text'].split())>38:E.append('too long')
    if re.search(r'[\[\]"“]|\b(IDPs?|NFI)\b',r['text']):E.append('no abbreviations or quotation marks')
    if not E:
      v=js(f"Is the claim supported by the source? Be strict about places, numbers, dates and certainty. Rounded numbers are fine. The figure may be attributed to {who}: that is known to be right.\n\nClaim: {r['text']}\n\nSource: {d['t']}, {d['date']}. {d['x']}",ob({'reason':{'type':'string'},'supported':{'type':'boolean'}}),0)
      if not v or not v['supported']:E=['unsupported: '+(v or {}).get('reason','checker failed')]
    if not E:return {'text':r['text'],'source':k,'quote':r['quote']}
    print('REJECTED',e['id'],t,E);why='\n\nAn earlier answer was rejected: '+'; '.join(E)[:400]
if __name__=='__main__':
  from concurrent.futures import ThreadPoolExecutor as T
  J=[]
  with T(8) as X:
    for i in ASK:
      p=f'{sys.argv[1]}/{i}.json';e=json.load(open(p));J.append((p,e,[X.submit(claim,e,*a) for a in ASK[i]]))
  for p,e,F in J:
    c=[f.result() for f in F];print('##',e['id'],sum(x is None for x in c),'without an answer');e['claims']=[x for x in c if x]
    open(p,'w').write(json.dumps(e,ensure_ascii=False,indent=1)+'\n')
    for x in e['claims']:print('  ',x['text'],f"[{x['source']}: {x['quote']}]")
