import json,sys,random,os
import numpy as np
from assess import *
import assess as A
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as T
E=json.load(open('eval.json'));dev=[e for e in E if e['split']=='dev'];used={e['id'] for e in E}
SC=[c for c in json.load(open('sitecells.json')) if c['id'] not in used and 'pre' in c and c['n']>=5]
random.seed(3);ps=[c for c in SC if c['share']>=.85];ns=[c for c in SC if c['share']==0];random.shuffle(ps);random.shuffle(ns);shots=[ns[0],ps[0],ns[1],ps[1],ns[2],ps[2]]
S2={'type':'object','properties':{'before':{'type':'string'},'after':{'type':'string'},'same_roofs':{'type':'boolean'},'rubble':{'type':'boolean'},'damage':{'type':'string','enum':['collapsed','partial','none visible','cannot tell']},'score':{'type':'integer'}},'required':['before','after','same_roofs','rubble','damage','score']}
B='''You are checking earthquake damage flags made by another program. Most of its flags are wrong, so look for reasons a flag is false before you accept it.
You get two satellite images of the same place, before and after. A magenta outline marks one cell about 50 metres wide. Judge only buildings inside or touching the cell.
The after image is hazy, brownish and taken from another angle. Bare soil, concrete yards, flat grey roofs, parked cars, sand and dry plants all look pale and are NOT rubble. Rubble is a rough, speckled pale patch exactly where a building stood before.
Call damage only when you can name a building in the before image whose roof is missing or broken in the after image. If the roofs can be matched one to one, there is no visible damage.
Reply in JSON. before: the main buildings in the cell. after: what stands in the same spots now. same_roofs: true if they can all be matched. rubble: true only if you see rough rubble where a building stood. damage. score: 0 to 100, how likely it is that a building in the cell collapsed. Use the whole range; 50 means you can't tell.'''
def run(c,few,budget):
  def u(c):return {'role':'user','content':[{'type':'text','text':'Before:'},img(c['pre']),{'type':'text','text':'After:'},img(c['post'])]}
  m=[{'role':'system','content':B}]
  if few:
    for s in shots[:few]:
      p=s['share']>=.5;m+=[u(s),{'role':'assistant','content':json.dumps({'before':'Several buildings with intact roofs.','after':'A rough patch of rubble where a building stood.' if p else 'The same roofs, seen from another angle.','same_roofs':not p,'rubble':p,'damage':'collapsed' if p else 'none visible','score':93 if p else 8})}]
  r=call('/v2/chat',{'model':'command-a-plus-05-2026','temperature':0,'thinking':{'type':'enabled','token_budget':budget},'response_format':{'type':'json_object','json_schema':S2},'messages':m+[u(c)]})
  try:return json.loads((r or {})['message']['content'][-1]['text'])
  except Exception:return None
if __name__=='__main__':
  def go(v):
    R=list(T(10).map(lambda e:run(e,*v),dev));return v,stats(dev,R,30),stats(dev,R,50),stats(dev,R,70)
  for x in T(4).map(go,[(0,512),(0,2048),(4,512),(6,1536)]):print(x[0],*[{k:s[k] for k in('fail','tp','fp','prec','rec','acc','auc')} for s in x[1:]],sep='\n  ')
