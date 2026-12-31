# Writes the briefs and the 3D damage columns the page uses.
import json,sys
out=sys.argv[1];O=json.load(open('incidents.json'));sc=json.load(open('scores.json'));C=sum((json.load(open(f'all{k}.json')) for k in range(3)),[]);cen={c['id']:c['c'] for c in C}
# Removed on review: the source covers all of La Guaira state, not this place.
DROP={('macuto','R40')}
W='https://en.wikipedia.org/wiki/2026_Venezuela_earthquakes';url=lambda i,m:W if m['title'].startswith('Wikipedia') else None
R=[]
for o in O:
  L=[]
  for l in o['lines']:
    if l['k']!='next':L.append({'k':l['k'],'claims':[c for c in l['claims'] if (o['id'],c['source']) not in DROP]})
  used={c['source'] for l in L for c in l['claims']}
  un=[[round(v,5) for v in cen[i]] for i in o['docs']['signal']['cells']]
  R.append({'id':o['id'],'lines':L,'check':un,'docs':{i:{k:v for k,v in {'t':m['title'],'x':m['text'],'c':m.get('c') if m['kind']=='cell' else None,'u':url(i,m)}.items() if v} for i,m in o['docs'].items() if i in used}})
json.dump(R,open(out+'/briefs.json','w'),ensure_ascii=False,indent=0)
rk={k:n for n,k in enumerate(sorted(sc,key=lambda k:-sc[k]),1)}
F=[{'type':'Feature','properties':{'s':sc[c['id']],'r':rk[c['id']],'ok':int(c['ok'])},'geometry':{'type':'Polygon','coordinates':[[[round(x,5),round(y,5)] for x,y in c['ring']]]}} for c in C if sc[c['id']]>=.3]
open(out+'/signal.json','w').write('{"type":"FeatureCollection","features":[\n'+',\n'.join(json.dumps(f,separators=(',',':')) for f in F)+'\n]}')
h=json.load(open('eval_result.json')) if 0 else None
json.dump({'curve':json.load(open('eval_full.json'))},open(out+'/score.json','w'))
print(len(F),[ (r['id'],len(r['check'])) for r in R])
