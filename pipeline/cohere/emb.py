import json,numpy as np,math,sys
from assess import call,img
from concurrent.futures import ThreadPoolExecutor as T
def embed(paths,model='embed-v5.0-pro',dim=1024):
  B=[paths[i:i+8] for i in range(0,len(paths),8)]
  f=lambda b:call('/v2/embed',{'model':model,'input_type':'image','embedding_types':['float'],'output_dimension':dim,'inputs':[{'content':[img(p)]} for p in b]})['embeddings']['float']
  return np.array(sum(T(8).map(f,B),[]))
if __name__=='__main__':
  E=json.load(open('eval.json'));ids={e['id'] for e in E}
  A=E+[c for c in json.load(open('sitecells.json')) if c['id'] not in ids and 'pre' in c]
  X0=embed([c['pre'] for c in A]);X1=embed([c['post'] for c in A]);np.savez('emb.npz',pre=X0,post=X1,ids=[c['id'] for c in A]);print(X0.shape)
