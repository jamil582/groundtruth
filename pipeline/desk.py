"""Turn the assessments into the short dated records the decision desk's agent can look up.
Run from the repository root after data.py: python pipeline/desk.py. Writes site/data/desk-records.json."""
import json,math,zipfile,openpyxl
from shapely.geometry import shape
J=lambda n:json.load(open(f'site/data/{n}.json'))
km=lambda a,b:round(math.hypot((a[0]-b[0])*math.cos(math.radians(10.6))*111.32,(a[1]-b[1])*110.6),1)
HOPE='https://data.humdata.org/dataset/venezuela-earthquake-rapid-assessment-of-health-facilities';REACH='https://data.humdata.org/dataset/venezuela-earthquakes-rapid-needs-assessment-rna'
ROAD='https://data.humdata.org/dataset/venezuela-earthquake-road-blockages';HOT='https://huggingface.co/datasets/hotosm/venezuela_eq_2026';WIKI='https://en.wikipedia.org/wiki/2026_Venezuela_earthquakes'
R={}
def add(i,kind,name,date,text,c,url,facts):R[i]={'kind':kind,'name':name,'date':date,'t':f'{name}, {date}','x':text,'c':c,'u':url,'facts':facts}
# Health centres, assessed the day after the earthquakes.
wb=openpyxl.load_workbook('raw/health.xlsx',data_only=True);L=list(wb['Evaluacion establecimientos'].iter_rows(values_only=True));head=L[0]
at=lambda q,n=0:[i for i,h in enumerate(head) if h and h.startswith(q)][n]
Q={'works':at('¿El centro de salud sigue siendo funcional'),'er':at('¿El área de emergencia se encuentra'),'blocked':at('Rutas de acceso bloqueadas'),'power':at('¿Se interrumpió el suministro eléctrico'),'water':at('¿Se interrumpió el suministro de agua'),'cold':at('En caso de contar con cadena'),'ambulance':at('¿El centro cuenta con ambulancias'),'stores':at('¿Se afectó el acceso a almacenes'),'trauma':at('¿Se han reportado un aumento de atenciones por traum')+1,'away':at('¿Se ha reportado pacientes que no pudieron')}
NOTE={'Hospital José María Vargas':' 380 patients were being treated during the visit.','Materno de Macuto':' Patients were being treated in the car park.'}
for n,h in enumerate(J('health'),1):
  r=next(r for r in L[1:] if r[2]==h['name']);v={k:r[i] for k,i in Q.items()};yes=lambda k:str(v[k]).lower().startswith('s');many=r[Q['away']+1]
  t=f"{'Still able to treat patients' if yes('works') else 'Not able to treat patients'}. The emergency area was {'open' if yes('er') else 'closed'}.{NOTE.get(h['name'],'')}"
  t+=f" Of {h['n']} medicines and supplies checked, {h['none']} were missing, {h['part']} were partly in stock and none were fully in stock."
  if str(v['trauma'] or '').isdigit():t+=f" About {v['trauma']} injury cases were reported."
  t+=f" Some patients could not be treated{f', about {many}' if str(many or '').isdigit() else ''}." if yes('away') else ' No patients were reported as turned away.'
  t+=f" Power was cut. Water was {'cut' if yes('water') else 'still running'}. Access routes were {'blocked' if yes('blocked') else 'not blocked'}."
  t+=f" It {'had' if yes('ambulance') else 'had no'} ambulance{'s' if yes('ambulance') else ''}. Cold storage was {'working' if yes('cold') else 'not working'}."
  assert yes('power')
  add(f'h{n}','health centre',h['name'],'June 25',t,h['c'],HOPE,{'Treating patients':'Yes' if yes('works') else 'No','Supplies missing':f"{h['none']} of {h['n']}",'Injury cases':f"About {v['trauma']}" if str(v['trauma'] or '').isdigit() else 'Not given','Access routes':'Blocked' if yes('blocked') else 'Not blocked'})
# Parishes, from interviews.
L=list(openpyxl.load_workbook('raw/rna.xlsx',data_only=True)['Sheet 1'].iter_rows(values_only=True));head=next(r for r in L if 'priority_needs_first' in r);g=lambda r,k:str(r[head.index(k)])
z=zipfile.ZipFile('raw/adm.zip');n=[x for x in z.namelist() if 'admin3' in x and x.endswith('json')][0]
P={f['properties'].get('adm3_srcid'):shape(f['geometry']) for f in json.load(z.open(n))['features']}
share={'A tod':'all or almost all','Aprox':'about half','La ma':'most','Unos ':'a few, about 25%'}
def power(s):return 'people did not agree on how much electricity there was' if s.startswith('No hay') else 'electricity was enough, 12 or more hours a day' if '12+' in s else 'electricity was enough but on and off, 8 to 11 hours a day' if '8-11' in s else 'electricity was not enough, 1 to 7 hours a day'
for k,p in J('needs').items():
  r=next(r for r in L if r[5]==k);ac=g(r,'ynaccess');nm='Naiguatá' if p['name']=='Naiguata' else p['name']
  road='could be reached' if ac=='Sí' else 'was hard to reach, with damaged access' if ac.startswith('Con') else 'was described differently by each person when asked if it could be reached'
  t=f"{p['n']} people interviewed. They rated the parish {p['impact'].lower()}. First need: {' or '.join(p['needs'][0]).lower()}. Second: {' or '.join(p['needs'][1]).lower()}. Third: {' or '.join(p['needs'][2]).lower()}. The parish {road}. On power, {power(g(r,'et_electricity'))}."
  lv=g(r,'pop_leaving_prop')[:5];t+=f" People had left the parish: {share[lv]}." if lv in share else ''
  t+=f" People displaced inside the parish: {share[g(r,'pop_idp_prop')[:5]]}."
  c=P[k].representative_point()
  rank=next((i for i,x in enumerate(p['needs']) if 'Safe water' in x),9)
  add('p'+k[-2:],'parish',nm+' parish','July 1 to 3',t,[round(c.x,4),round(c.y,4)],REACH,{'Safe water is':['First need','Second need','Third need'][rank] if rank<3 else 'Not in the top three','How badly affected':p['impact'].replace(' affected',''),'Could be reached':'Yes' if ac=='Sí' else 'With difficulty' if ac.startswith('Con') else 'Unclear','People interviewed':str(p['n'])})
# Possible road blockages marked on the July 1 images.
RD=J('roads');S=J('sites');H=J('health');NM={'el teleferico':'El Teleférico','las colinas':'Las Colinas','Macuto':'Macuto'};m=0
SZ={'debris road blockage':'debris, size not given','minor road blockage':'minor','major/debris road blockage':'major, debris','minor debris road blockage':'minor, debris'}
SAY={'debris road blockage':'a possible debris blockage, with no size given','minor road blockage':'a possible minor blockage','major/debris road blockage':'a possible major debris blockage','minor debris road blockage':'a possible minor debris blockage'}
for n,r in enumerate([r for r in RD if r['date']=='2026-07-01'],1):
  h=min(H,key=lambda h:km(h['c'],r['c']));old=[q for q in RD if q['date']=='2026-06-29' and km(q['c'],r['c'])<=.1];s=[x['name'] for x in S if km(x['c'],r['c'])<=1.5]
  nm=NM[r['loc']]
  if nm=='Macuto':m+=1;nm=f'Macuto road {m}'
  t=f"Volunteers marked {SAY[r['type']]} here on satellite images. It was not verified on the ground. {'A possible blockage was also marked here on June 29.' if old else 'No blockage was marked here on June 29.'} The nearest health centre is {h['name']}, {km(h['c'],r['c'])} km away in a straight line."
  add(f'r{n}','road report',nm,'July 1',t,r['c'],ROAD,{'Marked as':SZ[r['type']].capitalize(),'Also marked June 29':'Yes' if old else 'No','Nearest health centre':f"{h['name']}, {km(h['c'],r['c'])} km"})
add('bridge','bridge','Caraballeda bridge','June 26','An aftershock caused the collapse of a bridge connecting the parish of Caraballeda to the rest of La Guaira, disrupting relief efforts.',None,WIKI,{})
# The eight places looked at closely.
BR={b['id']:b for b in J('briefs')};ND=J('needs')
for n,s in enumerate(S,1):
  u=len(BR[s['id']]['check']);p=ND[s['parish']]
  left=s['flag']-s['ok'];t=f"Volunteers confirmed damage in {s['ok']} of the {s['flag']} areas that AI models flagged here, leaving {left} not confirmed. "+(f"{u} cell{'s' if u>1 else ''} here ranked among the 200 strongest damage signals on the coast, but volunteers did not confirm damage there." if u else 'No strong damage signal here was left unconfirmed.')
  t+=f" {'A' if s['pre'] else 'No'} clear image from before the earthquakes is available here. It is in {p['name']} parish."
  add(f's{n}','place',s['name'],'July 13',t,s['c'],HOT,{'Strong signals to check':str(u),'Confirmed damage':f"{s['ok']} of {s['flag']} areas",'Before image':'Yes' if s['pre'] else 'No'})
if __name__=='__main__':
  json.dump(R,open('site/data/desk-records.json','w'),ensure_ascii=False,indent=1)
  for i,r in R.items():print(i,r['t'],'|',r['x'],r['c'])
