import re,json,subprocess
R='raw/text/'
t=open(R+'en.wiki').read()
def clean(s):
  s=re.sub(r'<ref[^>]*/>','',s);s=re.sub(r'<ref.*?</ref>','',s,flags=re.S);s=re.sub(r'<!--.*?-->','',s,flags=re.S)
  s=re.sub(r'\{\{(?:convert|cvt)\|([\d.,]+)\|(\w+)[^}]*\}\}',r'\1 \2',s)
  for _ in range(5):s=re.sub(r'\{\{[^{}]*\}\}','',s)
  s=re.sub(r'\[\[(?:File|Image):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]','',s);s=re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]',r'\1',s);s=re.sub(r'\[https?://\S+ ([^\]]*)\]',r'\1',s)
  return re.sub(r'[ \t]+',' ',s.replace("'''",'').replace("''",'')).strip()
want={'Recovering bodies','Damage','Caracas','La Guaira','Elsewhere','Other damage','Search and rescue','Aftermath','Response','Ground motion'}
D=[];sec=None
for part in re.split(r'(?m)^(=+[^=].*?=+)\s*$',t):
  if re.match(r'^=+[^=]',part):sec=part.strip('= ').strip();continue
  if sec in want:
    for p in clean(part).split('\n'):
      p=p.strip('*: ')
      if len(p)<60 or p[0] in'{|!':continue
      S=re.split(r'(?<=[.!?])\s+(?=[A-Z])',p);b=''
      for s in S:
        if len(b)+len(s)>420 and b:D.append(('wiki',sec,b.strip()));b=''
        b+=' '+s
      if b.strip():D.append(('wiki',sec,b.strip()))
x=subprocess.run(['pdftotext',R+'imc11.pdf','-'],capture_output=True,text=True).stdout
for p in re.split(r'\n\s*\n',x):
  p=re.sub(r'\s+',' ',p).strip()
  if len(p)>120 and re.search(r'Guaira|Catia|camp|water|health',p):D.append(('imc','Situation report 11, October 15, 2026',p[:900]))
json.dump([{'id':f'R{i+1}','src':a,'sec':b,'text':c} for i,(a,b,c) in enumerate(D)],open('reports.json','w'),ensure_ascii=False,indent=0)
import collections;print(len(D),collections.Counter((a,b) for a,b,_ in D))
for a,b,c in D:
  if b=='La Guaira':print('-',c)
