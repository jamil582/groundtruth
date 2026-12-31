import os
for v in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[v]='1'
import json,numpy as np
from multiprocessing import Pool
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
C=sum((json.load(open(f'all{k}.json')) for k in range(3)),[]);X=np.load('all.npz')['x'];sh=np.array([c['share'] for c in C]);pos=np.array([[c['c'][0]*109400,c['c'][1]*110600] for c in C])
bl=np.array([hash(tuple(b)) for b in (pos//900).astype(int)]);tr=(sh<=.25)|(sh>=.5)
def f(b):
  t=np.where(bl==b)[0];d=np.min(np.linalg.norm(pos[:,None]-pos[t][None],axis=2),axis=1);r=tr&(d>200)
  return t,make_pipeline(StandardScaler(),LogisticRegression(C=.001,class_weight='balanced',max_iter=400,tol=1e-3)).fit(X[r],sh[r]>=.5).predict_proba(X[t])[:,1]
if __name__=='__main__':
  o=np.zeros(len(C));U=sorted(set(bl));print(len(U),'blocks')
  with Pool(4) as P:
    for t,p in P.imap_unordered(f,U):o[t]=p
  ok=np.array([c['ok'] for c in C]);r=np.argsort(-o);cv={k:int(ok[r[:k]].sum()) for k in(100,200,449,700,1000,1700)}
  res=dict(all_n=len(C),all_ok=int(ok.sum()),all_auc=round(float(roc_auc_score(ok,o)),3),curve=cv,flag=int((o>=.5).sum()),flag_ok=int((ok&(o>=.5)).sum()));print(res)
  json.dump(res,open('eval_full.json','w'));json.dump({c['id']:round(float(q),3) for c,q in zip(C,o)},open('scores.json','w'))
