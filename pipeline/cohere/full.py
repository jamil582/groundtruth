import json,numpy as np
from emb import embed
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler,normalize
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
C=sum((json.load(open(f'all{k}.json')) for k in range(3)),[]);sp={e['id']:e['split'] for e in json.load(open('eval.json'))}
import os
if os.path.exists('all.npz'):X=np.load('all.npz')['x']
else:X=normalize(embed([c['post'] for c in C]));np.savez('all.npz',x=X)
sh=np.array([c['share'] for c in C]);pos=np.array([[c['c'][0]*109400,c['c'][1]*110600] for c in C]);S=np.array([sp.get(c['id'],'') for c in C])
bl=[tuple(b) for b in (pos//400).astype(int)];ub=sorted(set(bl))
def score(targets,ban,Cc):
  tr=np.array([(s<=.25 or s>=.5) and x not in ban for s,x in zip(sh,S)]);o=np.full(len(C),np.nan)
  for b in ub:
    t=np.array([i for i in targets if bl[i]==b],int)
    if not len(t):continue
    d=np.min(np.linalg.norm(pos[:,None]-pos[t][None],axis=2),axis=1);r=tr&(d>200)
    o[t]=make_pipeline(StandardScaler(),LogisticRegression(C=Cc,class_weight='balanced',max_iter=2000)).fit(X[r],sh[r]>=.5).predict_proba(X[t])[:,1]
  return o
dev=np.where(S=='dev')[0];te=np.where(S=='test')[0];best=None
for Cc in(.0001,.001):
  p=score(dev,{'dev','test'},Cc)[dev];a=roc_auc_score(sh[dev]>=.5,p);print('dev',Cc,round(a,3))
  if not best or a>best[0]:best=(a,Cc)
p=score(te,{'test'},best[1])[te];y=sh[te]>=.5;h=p>=.5
tp,fp,fn,tn=map(int,((h&y).sum(),(h&~y).sum(),(~h&y).sum(),(~h&~y).sum()))
g=np.random.default_rng(0);B=[roc_auc_score(y[i],p[i]) for i in(g.integers(0,len(y),len(y)) for _ in range(1000))]
res=dict(C=best[1],n=len(y),tp=tp,fp=fp,fn=fn,tn=tn,prec=round(tp/(tp+fp),3),rec=round(tp/(tp+fn),3),acc=round((tp+tn)/len(y),3),auc=round(float(roc_auc_score(y,p)),3),auc95=[round(float(v),3) for v in np.percentile(B,[2.5,97.5])]);print('test',res)
# every cell, each scored by a model that never saw cells within 200 m
allp=score(range(len(C)),set(),best[1]);ok=np.array([c['ok'] for c in C]);r=np.argsort(-allp)
curve={k:int(ok[r[:k]].sum()) for k in(100,200,449,700,1000,1700)};rand=ok.mean()
print('cells',len(C),'confirmed',ok.sum(),'auc all',round(roc_auc_score(ok,allp),3),curve,round(rand,3))
res.update(all_n=len(C),all_ok=int(ok.sum()),all_auc=round(float(roc_auc_score(ok,allp)),3),curve=curve)
json.dump(res,open('eval_full.json','w'));json.dump({c['id']:round(float(q),3) for c,q in zip(C,allp)},open('scores.json','w'))
