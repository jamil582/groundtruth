from clf import *
from assess import *
from concurrent.futures import ThreadPoolExecutor as T
from var import run
te=[k for k,c in enumerate(A) if c.get('split')=='test'];tr=[k for k in range(len(A)) if k not in set(te) and (sh[k]<=.25 or sh[k]>=.5)]
y=sh[te]>=.5;p=fitpred(Q,tr,te,.0003)
def m(y,s,t):
  h=s>=t;tp=(h&y).sum();fp=(h&~y).sum();fn=(~h&y).sum();tn=(~h&~y).sum()
  return dict(n=len(y),pos=int(y.sum()),prec=round(tp/(tp+fp),3),rec=round(tp/(tp+fn),3),acc=round((tp+tn)/len(y),3),auc=round(roc_auc_score(y,s),3),tp=int(tp),fp=int(fp),fn=int(fn),tn=int(tn))
a=m(y,p,.5)
R=list(T(16).map(lambda k:run(A[k],0,2048),te));ok=[i for i,r in enumerate(R) if r]
s=np.array([R[i]['score'] for i in ok]);b=m(y[ok],s,70)
rng=np.random.default_rng(0);bs=[roc_auc_score(y[i],p[i]) for i in (rng.integers(0,len(y),len(y)) for _ in range(1000)) if 0<y[i].sum()<len(i)]
a['auc95']=[round(float(v),3) for v in np.percentile(bs,[2.5,97.5])]
print('embed classifier',a);print('command a+ prompt',b,'failed',len(R)-len(ok));print('train',len(tr))
json.dump({'embed':a,'command':b,'train':len(tr),'failed':len(R)-len(ok)},open('eval_result.json','w'))
