"""Cited briefs for the 2026 events with Command A+. Every quote and number is checked in code, then a second pass checks support.
Run from the repository root: python pipeline/cohere/event_briefs.py, after pipeline/events.py. Writes site/events/<id>.json."""
import json,os,re,sys
from concurrent.futures import ThreadPoolExecutor as T
sys.path[:0]=[os.path.dirname(__file__),os.path.join(os.path.dirname(__file__),'..')]
from assess import call
from events_data import EVENTS
WD=dict(zip('two three four five six seven eight nine ten eleven twelve'.split(),map(str,range(2,13))))
nums=lambda x:set(re.findall(r'\d[\d.]*\d|\d',x.replace(',','')))|{WD[w] for w in re.findall(r'[a-z]+',x.lower()) if w in WD}
nm=lambda x:re.sub(r'\s+',' ',x).strip().strip('."“”').lower()
ob=lambda p:{'type':'object','properties':p,'required':list(p)}
ONE=ob({'text':{'type':'string'},'quote':{'type':'string'}});VS=ob({'reason':{'type':'string'},'supported':{'type':'boolean'}})
def js(p,sch,t):
  r=call('/v2/chat',{'model':'command-a-plus-05-2026','temperature':t,'thinking':{'type':'enabled','token_budget':1024},'response_format':{'type':'json_object','json_schema':sch},'messages':[{'role':'user','content':p}]})
  try:return json.loads(next(x['text'] for x in r['message']['content'] if x['type']=='text'))
  except Exception:return None
def claim(e,ask,ids):
  """One sentence for one question. Each passage is shown whole; the quote has to come from a single passage."""
  D=e['docs'];P=[(i,x.strip()) for i in ids for x in D[i]['x'].split('…')];why=''
  src='\n'.join(f"- {D[i]['t']}, {D[i]['date']}: {x}" for i,x in P)
  for t in(0,.2,.4,.6,.8):
    r=js(f"""{ask}

Event: {e['type']}, {e['place']}, {e['date']}.

Passages:
{src}

Answer from the passages only, as one plain, complete sentence of at most 25 words, in the past tense. Use one passage, and give a quote copied exactly, character for character, from it. Quote the whole phrase that answers the question. Name a place only if that passage names it. Keep words such as "at least", "about" and "more than" next to their numbers. Copy numbers as digits with their commas. Start with a capital letter. Do not mention passages or sources in the sentence. Do not name private people.{why}""",ONE,t)
    if not r:continue
    er=[];i,x=next(((i,x) for i,x in P if len(r['quote'])>19 and nm(r['quote']) in nm(x)),('',''))
    if not i:er.append('the quote is not an exact copy from one passage')
    if i and nums(r['text'])-nums(x)-{str(int(v)) for v in D[i]['date'].split('-')}-nums(e['place']):er.append('a number in the sentence is not in the passage')
    if len(r['text'].split())>30 or re.search(r'[\[\]"“]|\b([Ss]ources?|[Pp]assages?)\b',r['text']):er.append('write one short plain sentence without quotation marks')
    if not er:
      v=js(f"Does the source state the claim? Be strict about places, numbers, causes and certainty. Leaving out other details is fine.\n\nClaim: {r['text']}\nSource: {e['place']}, {e['title']}, {e['type']} of {e['date']}. {D[i]['t']}, {D[i]['date']}: {x}",VS,0)
      if not v:er=['checker failed']
      elif not v['supported']:er=['not supported: '+v['reason']]
    if not er:return {'text':r['text'],'source':i,'quote':r['quote'].strip(' "“”').rstrip('.')}
    print('REJ',e['id'],r['text'][:90],er);why='\nAn earlier answer was rejected: '+'; '.join(er)[:300]
def brief(e):return [c for c in T(6).map(lambda a:claim(e,*a),e['asks']) if c]
if __name__=='__main__':
  EVENTS=[e for e in EVENTS if len(sys.argv)<2 or e['id'] in sys.argv[1:]]
  for e,c in zip(EVENTS,T(4).map(brief,EVENTS)):
    e.pop('asks');e['claims']=c
    json.dump(e,open(f"site/events/{e['id']}.json",'w'),ensure_ascii=False,indent=1)
    print('##',e['id']);[print('  -',x['text'],f"[{x['source']}: {x['quote']}]") for x in c]
