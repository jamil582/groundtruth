// The Venezuela map. world.js starts it the first time someone opens it.
window.startVenezuela=()=>{
const $=s=>document.querySelector(s),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const W=-67.06,S=10.575,E=-66.81,N=10.63,D=(E-W)/5,calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const WIKI='https://en.wikipedia.org/wiki/2026_Venezuela_earthquakes',HOT='https://huggingface.co/datasets/hotosm/venezuela_eq_2026';
const link=(u,t)=>`<p class="src"><a href="${u}">${t}</a></p>`;
// Each step reveals only the evidence that existed by that date.
const STEPS=[
 {d:'June 24',h:'Two earthquakes within a minute',t:'Magnitude 7.2, then 7.5, struck just after 6 pm local time. The second was centred about 20 km west of Catia La Mar.',q:1,s:link('https://earthquake.usgs.gov/','U.S. Geological Survey')},
 {d:'June 26',h:'An aftershock cuts off Caraballeda',t:'A bridge linking Caraballeda to the rest of La Guaira collapsed, as rescue convoys were arriving from abroad.',s:link(WIKI,'Wikipedia, citing news reports')},
 {d:'June 29',h:'The whole coast, seen clearly',t:'The after images on this map were taken on this day. Volunteers marked seven possible road blockages along this coast.',img:1,road:'2026-06-29',s:link('https://data.humdata.org/dataset/venezuela-earthquake-road-blockages','Planetary Response Network')},
 {d:'July 1',h:'Teams ask people what they need',t:'In Caraballeda, Catia La Mar and Macuto, search and rescue was still the first need, a week after the earthquakes.',img:1,road:'2026-07-01',need:1,s:link('https://data.humdata.org/dataset/venezuela-earthquakes-rapid-needs-assessment-rna','REACH Initiative, July 1 to 3')},
 {d:'July 13',h:'Volunteers finish checking the AI',t:'',img:1,road:'2026-07-01',need:1,area:1,s:link(HOT,'Humanitarian OpenStreetMap Team and MapSwipe')},
 {d:'August 15',h:'Four roads still marked as blocked',t:'Seven weeks on, volunteers still marked blockages at El Teleférico, Las Colinas and two points in Macuto.',img:1,road:'2026-08-15',need:1,area:1,s:link('https://data.humdata.org/dataset/venezuela-earthquake-road-blockages','Planetary Response Network')},
 {d:'August 24',h:'The toll is still disputed',t:'The last official count was 6,509 deaths. In December, one outside estimate put deaths in La Guaira alone between 27,000 and 40,000.',img:1,road:'2026-08-15',need:1,area:1,s:link(WIKI,'Wikipedia, citing official and independent counts')}];
const LAYERS=[['ok','Damage confirmed by volunteers','--coral',1],['no','Flagged by AI, not confirmed','--sand',0],['road','Possible road blockages','--road',1],['health','Health centres','--foam',1],['sig','3D damage signal','--coral',1]];
let deep=false;
let step=6,site=null,cut=.5,data={},on=Object.fromEntries(LAYERS.map(l=>[l[0],!!l[3]])),pins={road:[],health:[]};
const cs=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const quad=(a,b,c,d)=>[[a,d],[c,d],[c,b],[a,b]];
// Land heights: every tile sits in one picture, so cut out the one the map asks for.
const land=Promise.all([fetch('data/dem.json').then(r=>r.json()),fetch('img/dem.png').then(r=>r.blob()).then(b=>createImageBitmap(b,{colorSpaceConversion:'none',premultiplyAlpha:'none'}))]);
maplibregl.addProtocol('dem',async q=>{const [k,im]=await land,i=k.indexOf(q.url.slice(6)),c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');
 if(i<0){g.fillStyle='rgb(128,0,0)';g.fillRect(0,0,256,256)}else g.drawImage(im,i%8*256,Math.floor(i/8)*256,256,256,0,0,256,256);
 return{data:await(await new Promise(r=>c.toBlob(r))).arrayBuffer()}});
const mk=(id,kind)=>{
 const st={version:8,sky:{'sky-color':'#071a1d','horizon-color':'#2c5a60','fog-color':'#12333a','sky-horizon-blend':.7,'horizon-fog-blend':.6,'fog-ground-blend':.85},sources:{dem:{type:'raster-dem',encoding:'terrarium',tileSize:256,minzoom:8,maxzoom:12,bounds:[-67.22,10.42,-66.65,10.79],tiles:['dem://{z}/{x}/{y}']}},layers:[{id:'bg',type:'background',paint:{'background-color':'#0a2226'}}]};
 st.sources.wide={type:'image',url:new URL(`img/${kind}-wide.jpg`,location.href).href,coordinates:quad(-67.17,10.47,-66.70,10.74)};st.layers.push({id:'wide',type:'raster',source:'wide',paint:{'raster-fade-duration':0}});
 for(let i=0;i<5;i++)if(!(kind==='pre'&&i===3)){st.sources['o'+i]={type:'image',url:new URL(`img/${kind}${i}.jpg`,location.href).href,coordinates:quad(W+i*D,S,W+(i+1)*D,N)};st.layers.push({id:'o'+i,type:'raster',source:'o'+i,minzoom:12.8,paint:{'raster-fade-duration':0}})}
 return new maplibregl.Map({container:id,style:st,center:[-66.8396,10.6147],zoom:15.6,minZoom:10,maxZoom:19,maxBounds:[[-67.22,10.42],[-66.65,10.79]],attributionControl:false,maxPitch:75,dragRotate:false,pitchWithRotate:false,touchPitch:false})};
const A=mk('before','pre'),B=mk('after','post');
B.touchZoomRotate.disableRotation();A.touchZoomRotate.disableRotation();
let busy=false;const sync=(x,y)=>x.on('move',()=>{if(busy)return;busy=true;y.jumpTo({center:x.getCenter(),zoom:x.getZoom(),pitch:x.getPitch(),bearing:x.getBearing()});busy=false;near()});
const near=()=>document.body.classList.toggle('near',B.getZoom()>14.2);
sync(A,B);sync(B,A);
// 3D: measured terrain under the images, and columns whose height is the model's damage signal.
function tilt(v,quick){deep=v;document.body.classList.toggle('deep',v);$('#deep').setAttribute('aria-pressed',v);
 for(const m of [A,B]){m.setTerrain(v?{source:'dem',exaggeration:1.4}:null);for(const h of [m.dragRotate,m.touchZoomRotate])v?h.enable():h===m.dragRotate?h.disable():h.disableRotation();v?m.touchPitch.enable():m.touchPitch.disable()}
 view(quick);draw()}
function view(quick){const p=data.sites.find(x=>x.id===site),phone=innerWidth<860,o=deep?{pitch:p?60:66,bearing:p?-28:236,zoom:p?(phone?15.2:15.9):(phone?12.1:13),center:p?p.c:[-66.886,10.606]}:null;
 if(deep&&!p)cut=.04;
 if(!o)return p?B[quick||calm?'jumpTo':'flyTo']({center:p.c,zoom:phone?16:16.8,pitch:0,bearing:0,duration:1800}):B.fitBounds([[W,S],[E,N]],{pitch:0,bearing:0,padding:{top:60,bottom:90,left:20,right:20},duration:calm||quick?0:1600});
 quick||calm?B.jumpTo(o):B.flyTo({...o,duration:2400})}
const turn=d=>B.easeTo({bearing:B.getBearing()+d,duration:calm?0:700});
const wait=m=>new Promise(r=>m.loaded()?r():m.once('load',r));
const idle=()=>{$('#load').hidden=false;Promise.all([A,B].map(m=>new Promise(r=>m.once('idle',r)))).then(()=>$('#load').hidden=true)};

function split(){const w=$('#stage').clientWidth,x=STEPS[step].img?cut*w:w;$('#after').style.clipPath=`inset(0 0 0 ${x}px)`;
 $('#split').style.left=x+'px';$('#split').hidden=$('#tagA').hidden=!STEPS[step].img;$('#split').setAttribute('aria-valuenow',Math.round(cut*100));
 const gap=site?!data.sites.find(s=>s.id===site).pre:false;$('#tagB').textContent=gap?'No open before image here':'Before'}
const drag=$('#split');
drag.onpointerdown=e=>{drag.setPointerCapture(e.pointerId);drag.onpointermove=e=>{const r=$('#stage').getBoundingClientRect();cut=Math.min(.98,Math.max(.02,(e.clientX-r.left)/r.width));split()}};
drag.onpointerup=drag.onpointercancel=()=>drag.onpointermove=null;
drag.onkeydown=e=>{const k={ArrowLeft:-.04,ArrowRight:.04}[e.key];if(k){cut=Math.min(.98,Math.max(.02,cut+k));split();e.preventDefault()}};

const pin=(c,cls,name,html,click)=>{const b=document.createElement('button');b.className='pin '+cls;b.setAttribute('aria-label',name);b.innerHTML='<i></i>';
 const m=new maplibregl.Marker({element:b}).setLngLat(c);if(html)m.setPopup(new maplibregl.Popup({offset:18,maxWidth:'260px'}).setHTML(html));b.setAttribute('aria-label',name);if(click)b.onclick=click;return m};
const show=(ms,v)=>ms.forEach(m=>v?m.addTo(B):m.remove());
const stock=h=>`${h.full} of ${h.n} medicines and supplies fully in stock, ${h.part} partly, ${h.none} missing`;

function draw(){
 const s=STEPS[step],ok=data.areas.features.filter(f=>f.properties.ok).length,all=data.areas.features.length;
 $('#time').innerHTML=STEPS.map((x,i)=>`<button data-i="${i}" class="${i<=step?'past':''}" ${i===step?'aria-current="step"':''}>${x.d}</button>`).join('');
 {const c=$('#time [aria-current]'),n=$('#time');n.scrollLeft=c.offsetLeft-n.clientWidth/2+c.clientWidth/2}
 const t=step===4?`AI models flagged ${all.toLocaleString('en-US')} areas on this stretch of coast. Volunteers confirmed damage in ${ok}. The rest stayed uncertain.`:s.t;
 $('#moment').innerHTML=`<h3>${s.h}</h3><p>${t}</p>${s.q?`<div class="qk" role="img" aria-label="18 earthquakes of magnitude 4.3 or more from June 24 to July 19">${data.quakes.map(q=>`<i class="${q.m>=7?'big':''}" style="height:${(q.m-3.6)/3.9*100}%" title="Magnitude ${q.m}, ${esc(q.p)}"></i>`).join('')}</div><p class="src">All 18 recorded in the next month, in order. The two in coral are 7.2 and 7.5.</p>`:''}${s.s}`;
 for(const [k,v] of [['ok',s.area&&on.ok],['no',s.area&&on.no]])for(const l of ['f','l'])B.setLayoutProperty(k+l,'visibility',v?'visible':'none');
 show(pins.road,false);if(on.road&&s.road)show(pins.road.filter(m=>m.date===s.road),true);
 show(pins.health,on.health&&!!s.need);
 B.setLayoutProperty('sig','visibility',deep&&s.area&&on.sig?'visible':'none');$('#key').hidden=!(deep&&s.area&&on.sig);
 const avail={sig:s.area,ok:s.area,no:s.area,road:s.road,health:s.need},count={sig:data.signal.features.length,ok,no:all-ok,road:data.roads.filter(r=>r.date===s.road).length,health:data.health.length};
 $('#toggles').innerHTML=LAYERS.filter(l=>l[0]!=='sig'||deep).map(([k,n,c])=>`<label class="${avail[k]?'':'off'}"><input type="checkbox" id="t-${k}" data-k="${k}" style="--c:var(${c})" ${on[k]?'checked':''}>${n}<small>${avail[k]?count[k].toLocaleString('en-US'):'not yet known'}</small></label>`).join('');
 $('#list').innerHTML=data.sites.slice().sort((a,b)=>b.ok-a.ok).map(p=>`<button data-s="${p.id}"><img src="img/t-${p.id}.jpg" alt="" loading="lazy"><b>${esc(p.name)}</b>${s.area?`<span title="Areas with confirmed damage">${p.ok}</span>`:''}</button>`).join('')+(s.area?'<p class="src">Areas in view where volunteers confirmed damage.</p>':'');
 detail();split()}

function detail(){
 const p=data.sites.find(x=>x.id===site),s=STEPS[step],el=$('#detail');if(!p){el.innerHTML='';return}
 const n=data.needs[p.parish],h=data.health.find(x=>x.name===p.near);
 el.innerHTML=`<button class="back" id="all">Show the whole coast</button><h3>${esc(p.name)}</h3><dl>
 ${s.area?`<dt>Damage confirmed by volunteers</dt><dd><strong>${p.ok}</strong> of ${p.flag} areas the AI flagged here</dd>`:''}
 ${s.need?`<dt>First needs in ${esc(n.name)} parish, July 1 to 3</dt><dd>${n.needs.map(x=>x.map(esc).join(' or ')).map((x,i)=>`${i+1}. ${x}`).join('<br>')}<br><span class="src">${esc(n.impact)}, according to ${n.n} people interviewed</span></dd>
 <dt>Nearest assessed health centre, ${p.km} km in a straight line</dt><dd>${esc(h.name)}<span class="bar" role="img" aria-label="${stock(h)}"><i style="width:${h.none/h.n*100}%"></i><i style="width:${h.part/h.n*100}%"></i></span><span class="src">Of ${h.n} medicines and supplies checked, ${h.none} were missing, ${h.part} partly in stock and ${h.full||'none'} fully in stock</span></dd>`:''}
 ${s.img?'':'<dd class="src">There is no after image on this map until June 29.</dd>'}</dl>${step===6?brief(p):''}`}

const HEAD={damage:'Damage',access:'Access',people:'People'};
function brief(p){const b=data.briefs.find(x=>x.id===p.id),n=b.check.length,ids=[...new Set(b.lines.flatMap(l=>l.claims.map(c=>c.source)))];
 return `<div id="brief"><h3>Brief</h3><p class="src">Written by Cohere Command A+ from the records on this map. Tap a number to see the exact words behind each sentence.</p>
 ${b.lines.map(l=>`<h4>${HEAD[l.k]}</h4><p>${l.claims.map((c,i)=>`${esc(c.text)} <button class="cite" id="c-${l.k}-${i}" data-k="${l.k}" data-i="${i}" aria-expanded="false" aria-label="Source ${ids.indexOf(c.source)+1}">${ids.indexOf(c.source)+1}</button>`).join(' ')}</p><div class="proof" hidden></div>`).join('')}
 <h4>Check next</h4><p>${n?`${n===1?'One cell here is':n+' cells here are'} among the 200 strongest damage signals on the coast, but volunteers did not confirm damage there.`:'No strong damage signal here was left unconfirmed by volunteers.'}</p>${n?`<button class="go" id="next">Show ${n===1?'it':'them one by one'}</button>`:''}</div>`}
let nth=-1,ring=null;
const spot=(c,name)=>{ring?.remove();const d=document.createElement('div');d.className='spot';ring=new maplibregl.Marker({element:d}).setLngLat(c).addTo(B);d.setAttribute('aria-label',name);B[calm?'jumpTo':'flyTo']({center:c,zoom:deep?16.6:17.4,duration:1200});if(innerWidth<860)$('#stage').scrollIntoView({behavior:calm?'auto':'smooth'})};
function proof(t){const b=data.briefs.find(x=>x.id===site),c=b.lines.find(l=>l.k===t.dataset.k).claims[+t.dataset.i],d=b.docs[c.source],box=t.closest('p').nextElementSibling,was=t.getAttribute('aria-expanded')==='true';
 t.closest('p').querySelectorAll('.cite').forEach(x=>x.setAttribute('aria-expanded','false'));box.hidden=was;if(was)return;t.setAttribute('aria-expanded','true');
 const q=c.quote.trim().replace(/[."]+$/,''),i=d.x.toLowerCase().indexOf(q.toLowerCase());
 box.innerHTML=`<b>${d.u?`<a href="${d.u}">${esc(d.t)}</a>`:esc(d.t)}</b>${i<0?esc(d.x):`${esc(d.x.slice(0,i))}<mark>${esc(d.x.slice(i,i+q.length))}</mark>${esc(d.x.slice(i+q.length))}`}${d.c?`<button class="go" data-c="${d.c}">Show this cell</button>`:''}`}

function go(id,first){site=id;nth=-1;ring?.remove();const p=data.sites.find(x=>x.id===id);
 if(p){if(!p.pre)cut=.1;else if(cut<.2)cut=.5;for(const [m,k] of [[A,'pre'],[B,'post']])if(p[k]&&!m.getSource(id)){m.addSource(id,{type:'image',url:new URL(`img/${id}-${k}.jpg`,location.href).href,coordinates:quad(p.c[0]-.0036,p.c[1]-.0027,p.c[0]+.0036,p.c[1]+.0027)});m.addLayer({id,type:'raster',source:id,paint:{'raster-fade-duration':0}},m===B?'nof':undefined)}
 }
 view(first);
 idle();draw();if(!first)$('#ven aside').scrollTo?.({top:0})}

$('#time').onclick=e=>{const b=e.target.closest('button');if(b){step=+b.dataset.i;draw();$('#time [aria-current]').focus()}};
$('#list').onclick=e=>{const b=e.target.closest('button');if(b)location.hash=b.dataset.s};
$('#detail').onclick=e=>{const t=e.target;if(t.id==='all')location.hash='venezuela';else if(t.matches('.cite'))proof(t);else if(t.dataset.c)spot(t.dataset.c.split(',').map(Number),'Cell in the image note');else if(t.id==='next'){const c=data.briefs.find(x=>x.id===site).check;nth=(nth+1)%c.length;spot(c[nth],'Cell to check');if(c.length>1)t.textContent=`Show the next one (${nth+1} of ${c.length})`}};
$('#deep').onclick=()=>tilt(!deep);$('#left').onclick=()=>turn(45);$('#right').onclick=()=>turn(-45);
$('#toggles').onchange=e=>{on[e.target.dataset.k]=e.target.checked;draw();$('#t-'+e.target.dataset.k).focus()};
const route=()=>{const h=location.hash.slice(1);return data.sites.some(s=>s.id===h)?h:null};

Promise.all([...['areas','roads','health','needs','quakes','sites','places','briefs','signal','score'].map(n=>fetch(`data/${n}.json`).then(r=>r.json()).then(j=>data[n]=j)),wait(A),wait(B)]).then(()=>{
 B.addSource('areas',{type:'geojson',data:data.areas});
 for(const [k,v,c,f,w] of [['no',0,cs('--sand'),.05,1],['ok',1,cs('--coral'),.12,2.5]]){
  B.addLayer({id:k+'f',type:'fill',source:'areas',filter:['==',['get','ok'],v],paint:{'fill-color':c,'fill-opacity':['interpolate',['linear'],['zoom'],13,.75,16,f]}});
  B.addLayer({id:k+'l',type:'line',source:'areas',filter:['==',['get','ok'],v],paint:{'line-color':c,'line-width':['interpolate',['linear'],['zoom'],13,1,17,w]}});
  B.on('click',k+'f',e=>{const p=e.features[0].properties;new maplibregl.Popup({maxWidth:'260px'}).setLngLat(e.lngLat).setHTML(`<b>${v?'Damage confirmed':'Not confirmed'}</b>${p.d} of ${p.n} volunteers marked damage here. First flagged by ${p.s.split(',').map(x=>({fair:'the HOT model',microsoft:'the Microsoft model'})[x]||'an AI model').join(' and ')}.`).addTo(B)});
  B.on('mouseenter',k+'f',()=>B.getCanvas().style.cursor='pointer');B.on('mouseleave',k+'f',()=>B.getCanvas().style.cursor='')}
 B.addSource('signal',{type:'geojson',data:data.signal});
 B.addLayer({id:'sig',type:'fill-extrusion',source:'signal',layout:{visibility:'none'},paint:{'fill-extrusion-color':['case',['==',['get','ok'],1],cs('--coral'),cs('--sand')],'fill-extrusion-height':['interpolate',['linear'],['zoom'],13,['interpolate',['exponential',2],['get','s'],.3,15,1,650],15.5,['interpolate',['exponential',2],['get','s'],.3,4,1,120]],'fill-extrusion-opacity':.86,'fill-extrusion-vertical-gradient':true}});
 B.on('click','sig',e=>{const p=e.features[0].properties;new maplibregl.Popup({maxWidth:'260px'}).setLngLat(e.lngLat).setHTML(`<b>Damage signal ${Math.round(p.s*100)} out of 100</b>Number ${p.r.toLocaleString('en-US')} of 3,443 cells on this coast. Volunteers ${p.ok?'confirmed':'did not confirm'} damage here.`).addTo(B)});
 {const k=data.score.curve.curve;$('#curve').innerHTML=[100,200,449,1000].map(n=>`<li><span>Strongest ${n.toLocaleString('en-US')}</span><i style="--w:${k[n]/n*100}%"></i><b>${Math.round(k[n]/n*100)}%</b></li>`).join('')}
 pins.road=data.roads.map(r=>Object.assign(pin(r.c,'road','Possible road blockage',`<b>Possible road blockage</b>Marked by volunteers as "${esc(r.type)}"${r.loc?` near ${esc(r.loc)}`:''}.`),{date:r.date}));
 pins.health=data.health.map(h=>pin(h.c,'health',h.name,`<b>${esc(h.name)}</b>${stock(h)}.`));
 data.sites.forEach(p=>pin(p.c,'site',p.name,'',()=>location.hash=p.id).addTo(B));
 for(const m of [A,B])data.places.forEach(p=>{const d=document.createElement('div');d.className='pl '+p.k;d.textContent=p.n;new maplibregl.Marker({element:d,offset:p.k==='suburb'?[0,0]:[0,-46]}).setLngLat(p.c).addTo(m);d.removeAttribute('role');d.removeAttribute('tabindex');d.removeAttribute('aria-label')});
 {const d=document.createElement('div');d.className='pl gap';d.textContent='No open before image of Macuto';new maplibregl.Marker({element:d}).setLngLat([-66.886,10.59]).addTo(A);d.removeAttribute('role');d.removeAttribute('tabindex');d.removeAttribute('aria-label')}
 near();go(route(),true);if(!site)tilt(true,true);
 GTDesk.start({map:i=>STEPS[i].img?B:A,step:i=>{step=i;site=null;cut=.04;draw()},whole:()=>view(),resize:()=>{A.resize();B.resize()},
  fly:c=>B[calm?'jumpTo':'flyTo']({center:c,zoom:15.4,pitch:deep?55:0,duration:1800}),
  frame:b=>{const wide=b.getEast()-b.getWest()>.2;for(const m of [A,B]){m.stop();m.setTerrain(null);m.setMinZoom(wide?8.5:10);m.setMaxBounds(wide?[[-67.7,10.1],[-66.2,11.1]]:[[-67.22,10.42],[-66.65,10.79]]);if(deep&&!wide)m.setTerrain({source:'dem',exaggeration:1.4})}B.fitBounds(b,{padding:innerWidth<860?{top:90,bottom:110,left:60,right:90}:{top:130,bottom:150,left:110,right:170},maxZoom:14.6,pitch:deep&&!wide?48:0,bearing:0,duration:calm?0:2200})},
  free:()=>{for(const m of [A,B]){m.stop();m.setTerrain(null);m.setMinZoom(10);m.setMaxBounds([[-67.22,10.42],[-66.65,10.79]]);if(deep)m.setTerrain({source:'dem',exaggeration:1.4})}}})
  .then(()=>desk(location.hash.slice(1))).catch(e=>console.error(e))}).catch(e=>{$('#load').hidden=false;$('#load').textContent='The map could not load. Reload the page to try again.';console.error(e)});
new ResizeObserver(()=>{if(data.sites)split()}).observe($('#stage'));
 const desk=h=>h?.startsWith('desk')&&GTDesk.open(h.slice(5));
 window.showVenezuela=id=>{if(!data.sites||!B.getSource("signal"))return;if(id?.startsWith('desk')){A.resize();B.resize();site=null;ring?.remove();draw();return desk(id)}GTDesk.close();A.resize();B.resize();go(id)};
};
