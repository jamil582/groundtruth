import sys,re
src=open('cells.py').read().split("random.seed(7)")[0];exec(src)
import json
k=int(sys.argv[1]);mine=[c for i,c in enumerate(C) if i%3==k]
def post(c):
  x,y=c['c'];b=(x-R,y-R*.98,x+R,y+R*.98);fn=f"chips/{c['id']}-post.jpg"
  if os.path.exists(fn):c['post']=fn;return c
  for i in POST:
    a=crop(i,b,512,512)
    if (a.sum(2)<24).mean()<.02:
      im=Image.fromarray(tone(a.astype(float),i));ImageDraw.Draw(im).line([((q[0]-b[0])/(2*R)*512,(b[3]-q[1])/(b[3]-b[1])*512) for q in c['ring']],fill=(255,0,200),width=2);im.save(fn,quality=90);c['post']=fn;break
  return c
json.dump([c for c in T(5).map(post,mine) if 'post' in c],open(f'all{k}.json','w'))
