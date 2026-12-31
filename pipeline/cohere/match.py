import json,numpy as np
from assess import call
D=json.load(open('reports.json'));S=json.load(open('site/data/sites.json'));N=json.load(open('site/data/needs.json'))
Q={'caribe':'Urbanización Caribe and Tanaguarena, in Caraballeda, La Guaira state','caraballeda':'Caraballeda and its marina, La Guaira state','corales':'Los Corales neighbourhood in Caraballeda, La Guaira state','macuto':'Macuto and El Cojo, El Teleférico, La Guaira state','laguaira':'La Guaira city, its old town, port and José María Vargas hospital','vargas':'Maiquetía, Pariata and Urbanización José María Vargas, La Guaira state','playagrande':'Playa Grande in Catia La Mar, near the airport','atlantida':'Catia La Mar and La Atlántida, naval academy and Hospital Naval'}
emb=lambda T,k:np.array(sum((call('/v2/embed',{'model':'embed-v5.0-pro','input_type':k,'embedding_types':['float'],'output_dimension':1024,'texts':T[i:i+90]})['embeddings']['float'] for i in range(0,len(T),90)),[]))
E=emb([d['sec']+'. '+d['text'] for d in D],'search_document');q=emb([f'Earthquake damage, rescue, roads, water, health care or shelter at {x}' for x in Q.values()],'search_query')
sim=(q/np.linalg.norm(q,axis=1,keepdims=True))@(E/np.linalg.norm(E,axis=1,keepdims=True)).T;out={}
for i,(k,x) in enumerate(Q.items()):
  top=np.argsort(-sim[i])[:25];r=call('/v2/rerank',{'model':'rerank-v5.0-pro','query':f'What happened at {x} after the earthquake? The passage must be about this place.','documents':[D[j]['text'] for j in top],'top_n':8})['results']
  out[k]=[(D[top[z['index']]]['id'],round(z['relevance_score'],3)) for z in r];print(k)
  for z in r[:6]:print('  ',round(z['relevance_score'],3),D[top[z['index']]]['id'],D[top[z['index']]]['text'][:130])
json.dump(out,open('match.json','w'))
