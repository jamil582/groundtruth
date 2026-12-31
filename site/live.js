// Live layer. GTLive.load() resolves to {items, updated, live, sources, picks, saved}.
//   live     true only if a feed answered this browser just now. False means everything comes from the saved copy.
//   updated  when the newest part of what is returned was published. For a saved copy, that is the time of the copy.
//   sources  one entry per feed with its own live and updated, so the page can date each one honestly.
//   picks    the alerts Cohere's models chose, with one checked sentence each. Dated by saved.
// GTLive.watch(fn, minutes) calls fn(result, newIds) now and then again while the page is visible. It returns a stop function.
// Browsers may read USGS directly. GDACS doesn't allow that, so its alerts always come from data/live.json.
{
const FEED='https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson',COPY='data/live.json',WEEK=7*864e5;
const iso=t=>new Date(t).toISOString().replace(/\.\d+Z$/,'Z'),r3=v=>Math.round(v*1e3)/1e3;
const RANK={red:3,orange:2,green:1};
const get=async(u,ms)=>{const c=new AbortController(),t=setTimeout(()=>c.abort(),ms);try{const r=await fetch(u,{signal:c.signal,cache:'no-cache'});if(!r.ok)throw Error(r.status);return await r.json()}finally{clearTimeout(t)}};
// Same rules as usgs() in pipeline/live.py. Change both together.
const quake=f=>{const p=f.properties,g=f.geometry.coordinates;return{id:f.id,type:'Earthquake',title:`Magnitude ${p.mag.toFixed(1)}, ${p.place?p.place.replace(/^0 km [NSEW]+ of /,''):'place not given'}`,
 c:[r3(g[0]),r3(g[1])],level:p.alert==='yellow'?'orange':p.alert||null,mag:p.mag,depth:Math.round(g[2]),start:iso(p.time),updated:iso(p.updated),url:p.url,source:'USGS'}};
const order=L=>L.sort((a,b)=>(RANK[b.level]||0)-(RANK[a.level]||0)||(b.deaths||0)-(a.deaths||0)||(a.start<b.start?1:-1));

async function load(){
 const [f,s]=await Promise.allSettled([get(FEED,8000),get(COPY,15000)]);
 const copy=s.value,feed=f.value&&Array.isArray(f.value.features)?f.value:null;
 if(!copy&&!feed)throw Error('No live feed and no saved copy');
 const saved=copy?copy.items:[],sources=(copy?copy.sources:[]).map(x=>({...x,live:false}));
 let items=saved;
 if(feed){
  const old=new Map(saved.map(x=>[x.id,x])),now=Date.now();
  const Q=feed.features.filter(x=>x.properties.type==='earthquake'&&x.properties.mag!=null).map(quake);
  for(const q of Q){const g=old.get(q.id)?.gdacs;if(g){q.gdacs=g;if((RANK[g.level]||0)>=(RANK[q.level]||0))q.level=g.level;if(g.people){q.people=g.people;q.peopleIs=g.peopleIs}}}
  // Saved earthquakes are dropped once they are a week old or USGS has withdrawn them.
  items=[...Q,...saved.filter(x=>x.source!=='USGS'&&(x.type!=='Earthquake'||now-Date.parse(x.start)<WEEK))];
  let u=sources.find(x=>x.name==='USGS');
  if(!u)sources.unshift(u={name:'USGS',what:'Earthquakes of magnitude 4.5 and above, past 7 days',url:'https://earthquake.usgs.gov/earthquakes/feed/',licence:'Public domain'});
  u.live=true;u.updated=iso(feed.metadata.generated)}
 const ids=new Set(items.map(x=>x.id));
 return{items:order(items.slice()),live:!!feed,updated:sources.map(x=>x.updated).sort().pop(),sources,saved:copy?copy.saved:null,picks:copy?copy.picks.filter(p=>ids.has(p.id)):[],picksBy:copy?copy.picksBy:null}}

function watch(fn,minutes=5){
 let seen=null,timer,stop=false,last=0;
 const run=async()=>{clearTimeout(timer);if(stop)return;if(!document.hidden){last=Date.now();
   try{const r=await load();if(stop)return;const fresh=seen?r.items.filter(x=>!seen.has(x.id)).map(x=>x.id):[];seen=new Set([...(seen||[]),...r.items.map(x=>x.id)]);fn(r,fresh)}catch(e){console.warn('Live layer:',e.message)}}
  if(!stop)timer=setTimeout(run,minutes*6e4)};
 const wake=()=>{if(!document.hidden&&Date.now()-last>=minutes*6e4)run()};
 document.addEventListener('visibilitychange',wake);run();
 return()=>{stop=true;clearTimeout(timer);document.removeEventListener('visibilitychange',wake)}}

window.GTLive={load,watch};
}
