import json,numpy as np,math
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler,normalize
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
Z=np.load('emb.npz');I={i:k for k,i in enumerate(Z['ids'])}
E=json.load(open('eval.json'));ids={e['id'] for e in E}
A=E+[c for c in json.load(open('sitecells.json')) if c['id'] not in ids and 'pre' in c]
P,Q=normalize(Z['pre']),normalize(Z['post']);pos=np.array([[c['c'][0]*109400,c['c'][1]*110600] for c in A]);sh=np.array([c['share'] for c in A])
F={'post':Q,'diff':Q-P,'post+diff':np.hstack([Q,Q-P])}
dev=[k for k,c in enumerate(A) if c.get('split')=='dev'];other=[k for k,c in enumerate(A) if 'split' not in c]
def fitpred(X,tr,te,C):
  # leave out training cells within 200 m of the cell being scored, in blocks, so neighbours cannot leak
  out=np.zeros(len(te));bl=[tuple((pos[k]//400).astype(int)) for k in te]
  for b in set(bl):
    m=[j for j,x in enumerate(bl) if x==b];t=[te[j] for j in m]
    d=np.min(np.linalg.norm(pos[tr][:,None]-pos[t][None],axis=2),axis=1);r=np.array(tr)[d>200]
    out[m]=make_pipeline(StandardScaler(),LogisticRegression(C=C,class_weight='balanced',max_iter=3000)).fit(X[r],sh[r]>=.5).predict_proba(X[t])[:,1]
  return out
if __name__=='__main__':
  y=sh[dev]>=.5;strong=[k for k in other if sh[k]<=.25 or sh[k]>=.5];print(len(strong),(sh[strong]>=.5).sum())
  # tuning uses only dev and unsplit cells; the 260 test cells stay untouched
  for n,X in F.items():
    for C in(.0003,.003,.03):
      p=fitpred(X,strong,dev,C);print(n,C,round(roc_auc_score(y,p),3),'acc',round(((p>=.5)==y).mean(),3))
