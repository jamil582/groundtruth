// The globe: pick a disaster, a war or a live alert, then fly into it. Venezuela opens its own, deeper map (app.js).
{
const $=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';'),web=u=>/^https:\/\//.test(u||'')?esc(u):'';
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches,phone=()=>innerWidth<860,num=n=>Number(n).toLocaleString('en-US');
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim(),COL={disaster:'--coral',war:'--sand'},LV={green:'--mist',orange:'--road',red:'--coral'};
const lv=x=>`var(${LV[x.level]||'--line'})`;let fires=false;
const day=d=>/^\d{4}-\d\d-\d\d/.test(d||'')?new Date(d.slice(0,10)+'T12:00').toLocaleDateString('en-US',{month:'long',day:'numeric',year:'numeric'}):esc(d);
const VEN=['venezuela','coast','caribe','caraballeda','corales','macuto','laguaira','vargas','playagrande','atlantida'];
let EV=[],live={items:[],updated:null},cur=null,G,H=null,cut=.5,busy=false,spin=!calm,pop=null,marks=[],started=false,past={items:[]},T=null,playing=0;
// The timeline counts months from January 2021. T is null for today, with live alerts, or the month being looked at.
const Y0=2021,LAST=(()=>{const d=new Date();return(d.getUTCFullYear()-Y0)*12+d.getUTCMonth()})(),mon=d=>(+d.slice(0,4)-Y0)*12+ +d.slice(5,7)-1,yr=m=>Y0+Math.floor(m/12),named=m=>new Date(Date.UTC(Y0,m,15)).toLocaleDateString('en-US',{month:'long',year:'numeric',timeZone:'UTC'});
const alerts=()=>T==null?live.items||[]:past.items.filter(x=>{const d=T-mon(x.start);return d>=0&&d<3&&!own(x)});
// A past record of something this map covers in depth points to that marker instead of getting its own dot.
const SAME={'FL-2022-000254-PAK':'pakistan','TC-2025-000196-HTI':'jamaica'};
const own=x=>x.own!==undefined?x.own:EV.length?x.own=EV.find(e=>SAME[x.id]?e.id===SAME[x.id]:e.kind==='disaster'&&Math.abs(new Date(e.date)-new Date(x.start.slice(0,10)))<4*864e5&&kin(e.type)===kin(x.type)&&(Math.hypot(e.center[0]-x.c[0],e.center[1]-x.c[1])<3||x.wide&&x.title.includes(e.title)))||null:null;
const kin=t=>/quake/i.test(t)?'quake':/fire/i.test(t)?'fire':/cyclone|hurricane|typhoon|storm/i.test(t)?'storm':/flood|slide/i.test(t)?'flood':/volcan/i.test(t)?'volcano':t;
const toll=x=>{const t=x.toll,by=p=>`${p.asOf?` by ${day(p.asOf)}`:''}${p.by?`, according to ${esc(p.by)}`:''}`;if(!t)return x.deaths?`${num(x.deaths)} deaths recorded by ${esc(x.source)}`:'';
 return(t.parts?t.parts.map(p=>`${num(p.deaths)} deaths${p.asOf?'':' recorded'} in ${esc(p.country)}${by(p)}`).join('. '):`${num(x.deaths)} deaths${t.asOf?'':' recorded'}${t.area?` in ${esc(t.area)}`:''}${by(t)}`)+(t.early?'. This is a count from the first week, which is often far too low':'')+(t.noToll?.length?`. No figure found for ${t.noToll.map(esc).join(', ')}`:'')};
// What belongs on the globe at T: that year's disasters, and wars that had begun.
const then=e=>T==null||(e.kind==='war'?mon(e.date)<=T:e.date.slice(0,4)==yr(T));

const style=()=>({version:8,projection:{type:'globe'},sky:{'sky-color':'#061315','horizon-color':'#1d5159','sky-horizon-blend':.6,'atmosphere-blend':['interpolate',['linear'],['zoom'],0,.9,5,.5,8,0]},
 sources:{earth:{type:'image',url:new URL('img/earth.jpg',location.href).href,coordinates:[[-180,85.0511],[180,85.0511],[180,-85.0511],[-180,-85.0511]]},borders:{type:'geojson',data:new URL('data/borders.json',location.href).href}},
 layers:[{id:'bg',type:'background',paint:{'background-color':'#0a2226'}},{id:'earth',type:'raster',source:'earth',paint:{'raster-fade-duration':0,'raster-opacity':['interpolate',['linear'],['zoom'],7,1,10,.18]}},
 {id:'borders',type:'line',source:'borders',paint:{'line-color':'#eef4ef','line-width':.7,'line-opacity':['interpolate',['linear'],['zoom'],2,.28,6,.4,8,0]}}]});
const mk=id=>new maplibregl.Map({container:id,style:style(),center:[-40,14],zoom:phone()?1.1:2.35,minZoom:.4,maxZoom:18,maxPitch:70,attributionControl:false});
const home=()=>({center:[-30,16],zoom:phone()?1.1:2.35,pitch:0,bearing:0});

// The before map sits on top, clipped at the divider, and follows the main map.
function under(){if(H)return H;H=mk('under');G.on('move',()=>{if(cur?.images)H.jumpTo({center:G.getCenter(),zoom:G.getZoom(),pitch:G.getPitch(),bearing:G.getBearing()})});return H}
function slide(){const on=!!cur?.images,w=$('#globe').clientWidth;$('#cut').hidden=$('#wA').hidden=$('#wB').hidden=!on;$('#under').style.visibility=on?'visible':'hidden';if(!on)return;
 $('#under').style.clipPath=`inset(0 ${w-cut*w}px 0 0)`;$('#cut').style.left=cut*w+'px';$('#cut').setAttribute('aria-valuenow',Math.round(cut*100))}
const bar=$('#cut'),put=x=>{cut=Math.min(.98,Math.max(.02,x));slide()};
bar.onpointerdown=e=>{bar.setPointerCapture(e.pointerId);bar.onpointermove=e=>{const r=$('#globe').getBoundingClientRect();put((e.clientX-r.left)/r.width)}};
bar.onpointerup=bar.onpointercancel=()=>bar.onpointermove=null;
bar.onkeydown=e=>{const k={ArrowLeft:-.04,ArrowRight:.04}[e.key];if(k){put(cut+k);e.preventDefault()}};

const clear=m=>{for(const l of m.getStyle().layers)if(l.id.startsWith('x-'))m.removeLayer(l.id);for(const s of Object.keys(m.getStyle().sources))if(s.startsWith('x-'))m.removeSource(s)};
const photo=(m,id,url,corners,min=0)=>{m.addSource('x-'+id,{type:'image',url:new URL(url,location.href).href,coordinates:corners});m.addLayer({id:'x-'+id,type:'raster',source:'x-'+id,minzoom:min,paint:{'raster-fade-duration':0}})};
// MapLibre can't look up what was clicked on these layers while the map is a globe, so work it out here.
const inside=(p,g)=>(g.type==='Polygon'?[g.coordinates]:g.coordinates).some(P=>P.reduce((odd,r)=>{for(let i=0,j=r.length-1;i<r.length;j=i++)if(r[i][1]>p[1]!==r[j][1]>p[1]&&p[0]<(r[j][0]-r[i][0])*(p[1]-r[i][1])/(r[j][1]-r[i][1])+r[i][0])odd=!odd;return odd},false));
function hitArea(q){const c=G.getCenter(),a=G.project(c),b=G.project([c.lng+.1,c.lat]),px=Math.hypot(a.x-b.x,a.y-b.y)/(11132*Math.cos(c.lat*Math.PI/180))*Math.sin(G.getPitch()*Math.PI/180);
 // A column's side is drawn above its base, so look down the screen for the nearest base tall enough to reach this point.
 for(let d=Math.ceil(cur.tall*px/4)*4;d>=0;d-=4){const g=G.unproject([q.x,q.y+d]),f=cur.geo.features.find(f=>(+f.properties.value||0)/cur.max*cur.tall*px>=d-2&&inside([g.lng,g.lat],f.geometry));if(f)return f}}
function hitAlert(q){let best=null,far=14;for(const x of alerts()){if(x.type==='Wildfire'&&x.level==='green'&&!fires)continue;const p=G.project(x.c),d=Math.hypot(p.x-q.x,p.y-q.y);if(d<far){const u=G.unproject(p);if(Math.abs(u.lng-x.c[0])<2&&Math.abs(u.lat-x.c[1])<2){far=d;best=x}}}return best}
const ready=m=>new Promise(r=>m.isStyleLoaded()?r():m.once('load',r));
const box=g=>{const b=new maplibregl.LngLatBounds(),w=c=>typeof c[0]==='number'?b.extend(c):c.forEach(w);g.features.forEach(f=>w(f.geometry.coordinates));return b};

// Optional land heights: one picture holding every tile, plus the list of tile names in order.
const lands={};
maplibregl.addProtocol('relief',async q=>{const [,id,k]=q.url.match(/^relief:\/\/([^/]+)\/(.+)$/),[names,im]=await lands[id],i=names.indexOf(k),c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');
 if(i<0){g.fillStyle='rgb(128,0,0)';g.fillRect(0,0,256,256)}else g.drawImage(im,i%8*256,Math.floor(i/8)*256,256,256,0,0,256,256);return{data:await(await new Promise(r=>c.toBlob(r))).arrayBuffer()}});
const relief=(m,e)=>{const d=e.dem;lands[e.id]??=Promise.all([fetch(d.list).then(r=>r.json()),fetch(d.image).then(r=>r.blob()).then(b=>createImageBitmap(b,{colorSpaceConversion:'none',premultiplyAlpha:'none'}))]);
 m.addSource('x-dem',{type:'raster-dem',encoding:'terrarium',tileSize:256,minzoom:d.minzoom,maxzoom:d.maxzoom,bounds:d.bounds,tiles:[`relief://${e.id}/{z}/{x}/{y}`]});m.setTerrain({source:'x-dem',exaggeration:1.3})};
const snaps=e=>{if(!e.snaps){e.snaps=[...(e.past||[]),{measure:e.measure,areas:e.areas}];e.at=e.snaps.length-1}return e.snaps};
// Open a war at the last figures published by the month on the timeline.
const atTime=e=>{if(!e.areas)return;const S=snaps(e);e.at=S.length-1;if(T!=null&&T<LAST){const i=S.findLastIndex(x=>x.date&&mon(x.date)<=T);e.at=i<0?0:i}};
async function stage(e){for(const m of [G,H])m?.setTerrain(null);
 clear(G);if(H)clear(H);$('#wkey').hidden=$('#wload').hidden=true;pop?.remove();
 if(e.images){$('#wload').hidden=false;under();await ready(H);if(cur!==e)return;const im=e.images;photo(H,'main',im.pre,im.corners);photo(G,'main',im.post,im.corners);
  (e.spots||[]).forEach((s,i)=>{if(s.pre&&s.post&&s.corners){photo(H,'s'+i,s.pre,s.corners,(s.zoom||15)-1.5);photo(G,'s'+i,s.post,s.corners,(s.zoom||15)-1.5)}});
  $('#wB').textContent='Before, '+day(im.preDate).replace(/, 2026$/,'');$('#wA').textContent='After, '+day(im.postDate).replace(/, 2026$/,'');if(e.dem)for(const m of [G,H])relief(m,e);cut=.5;
  Promise.all([G,H].map(m=>new Promise(r=>m.once('idle',r)))).then(()=>{if(cur===e)$('#wload').hidden=true})}
 if(e.areas){const S=snaps(e),now=S[e.at];await Promise.all(S.map(async x=>x.geo??=await fetch(x.areas).then(r=>r.json())));if(cur!==e||S[e.at]!==now)return;
  // Years share one height scale only when they measure the same thing.
  const g=e.geo=now.geo,M=e.measure=now.measure,v=S.filter(x=>x.measure.label===M.label&&x.measure.unit===M.unit).flatMap(x=>x.geo.features.map(f=>+f.properties.value||0)),max=Math.max(...v),b=box(S.at(-1).geo),tall=(b.getNorth()-b.getSouth())*111000*.32;
  const t=['/',['to-number',['get','value'],0],max],c=['interpolate',['linear'],t,0,'#6d6a55',.25,css('--sand'),1,css('--coral')];
  G.addSource('x-a',{type:'geojson',data:g});G.addLayer({id:'x-col',type:'fill-extrusion',source:'x-a',paint:{'fill-extrusion-color':c,'fill-extrusion-height':['*',tall,t],'fill-extrusion-opacity':.9}});
  G.addLayer({id:'x-line',type:'line',source:'x-a',paint:{'line-color':'#071a1d','line-width':1}});
  $('#wkey').innerHTML=`${esc(e.measure.label)}, ${day(e.measure.date)}. Taller and redder means more.<i></i><span><b>0</b><b>${num(max)}</b></span>`;$('#wkey').hidden=false;
  Object.assign(e,{bounds:b,tall,max})}
 slide()}
const area=(p,at)=>{pop?.remove();const rows=typeof p.rows==='string'?JSON.parse(p.rows):p.rows||[];pop=new maplibregl.Popup({maxWidth:'270px'}).setLngLat(at).setHTML(`<b>${esc(p.name)}</b>${p.value==null?'These sources give no figure here.':rows.length?rows.map(r=>`${esc(r[0])}: <strong>${esc(typeof r[1]==='number'?num(r[1]):r[1])}</strong>`).join('<br>'):`${num(p.value)} ${esc(cur.measure.unit)}`}`).addTo(G)};

function fly(o,quick){spin=false;G.stop();calm||quick?G.jumpTo(o):G.flyTo({duration:3200,...o})}
function frame(e,quick){
 if(e.areas&&e.bounds){const c=G.cameraForBounds(e.bounds,{padding:phone()?30:70});fly({center:c.center,zoom:c.zoom-.15,pitch:50,bearing:-12},quick)}
 else if(e.images){const k=e.images.corners,c=G.cameraForBounds([k[3],k[1]],{padding:0});// Fill the screen with the photo rather than leaving bands beside it.
  const m=y=>Math.log(Math.tan(Math.PI/4+y*Math.PI/360))*180/Math.PI,g=$('#globe'),fill=e.dem?0:Math.min(.8,Math.abs(Math.log2(g.clientWidth/(k[1][0]-k[3][0])/(g.clientHeight/(m(k[1][1])-m(k[3][1]))))));
  fly({center:e.center,zoom:c.zoom+fill,pitch:e.dem?58:0,bearing:e.dem?.bearing||0},quick)}
 else fly({center:e.center,zoom:e.zoom||6,pitch:0,bearing:0},quick)}

function list(){
 const row=e=>`<button class="ev ${e.kind}" data-go="${esc(e.id)}" style="--k:var(${COL[e.kind]})"><i></i><b>${esc(e.title)}</b><span>${esc(e.type)}, ${e.kind==='war'&&!/^2026/.test(e.date)?'since '+day(e.date):day(e.date)}</span>${T!=null&&e.kind==='war'?'':`<span>${esc(e.headline)}</span>`}</button>`;
 const by=k=>EV.filter(e=>e.kind===k&&then(e)),I=live.items||[],P=(live.picks||[]).filter(p=>I.some(x=>x.id===p.id)),Q=I.filter(x=>x.type==='Earthquake').sort((a,b)=>a.start<b.start?1:-1),big=Q.slice(0,5);
 const clock=t=>new Date(t).toLocaleString('en-US',{month:'long',day:'numeric',hour:'numeric',minute:'2-digit'}),nf=I.filter(x=>x.type==='Wildfire').length;
 const from=(live.sources||[]).map(x=>`${x.live?'Live now':'Saved copy'}: ${esc(x.name)}, ${clock(x.updated)}`).join('<br>');
 const now=I.length?`<h2>Happening now</h2><p class="src">${from}</p>
 ${P.length?`<ul class="lv">${P.map(p=>{const x=I.find(x=>x.id===p.id);return`<li><button data-live="${esc(p.id)}" style="--k:${lv(x)}"><i></i>${esc(p.text)}</button></li>`}).join('')}</ul><p class="src">Picked and written by Cohere's Rerank 5 and Command A+ from the saved copy, then checked against the feed.</p>`:''}
 <h2>Latest earthquakes</h2><ul class="lv">${big.map(x=>`<li><button data-live="${esc(x.id)}" style="--k:${lv(x)}"><i></i>${esc(x.title)}<small>${clock(x.start)}</small></button></li>`).join('')}</ul>
 <p class="src">${Q.length} of magnitude 4.5 or more in the past week. Yellow and coral dots are orange and red alerts.</p>
 ${nf?`<label class="tick"><input type="checkbox" id="fires" ${fires?'checked':''}>Show ${nf} wildfire notices on the globe</label>`:''}`:'';
 if(T!=null)return listThen(row,by);
 const years=[...new Set(by('disaster').map(e=>e.date.slice(0,4)))];
 $('#panel').innerHTML=`${years.map((y,i)=>`<h2>Disasters in ${y}</h2>${by('disaster').filter(e=>e.date.startsWith(y)).map(row).join('')}`).join('')}${by('war').length?`<h2>Wars, by what people need</h2>${by('war').map(row).join('')}`:''}
 ${now}
 <p class="src" style="margin-top:28px">A demonstration built from public data. It is not for use in a live emergency. Alerts: <a href="https://earthquake.usgs.gov/earthquakes/feed/">USGS</a> and <a href="https://data.humdata.org/dataset/gdacs-rss-information">GDACS</a>, CC BY. Globe: Natural Earth.</p>`}

function listThen(row,by){const D=by('disaster'),W=by('war'),R={red:3,orange:2},seen=new Set,A=past.items.filter(x=>mon(x.start)===T).sort((a,b)=>(b.deaths||0)-(a.deaths||0)||(R[b.level]||0)-(R[a.level]||0)||(b.mag||0)-(a.mag||0)).filter(x=>!own(x)||!seen.has(own(x))&&seen.add(own(x))),top=A.slice(0,8);
 $('#panel').innerHTML=`<button class="plain" id="tonow">Back to today</button><h3 id="when">${named(T)}</h3>
 <h2>Began that month</h2>${top.length?`<ul class="lv">${top.map(x=>`<li><button ${own(x)?`data-go="${esc(own(x).id)}"`:`data-live="${esc(x.id)}"`} style="--k:${lv(x)}"><i></i>${esc(x.title)}<small>${day(x.start)}${own(x)?'. Open the close-up':x.deaths?`. ${num(x.deaths)} deaths ${x.toll?.early?'in an early count':x.toll?.asOf?`by ${day(x.toll.asOf)}`:'recorded'}`:''}</small></button></li>`).join('')}</ul>${A.length>top.length?`<p class="src">${top.length} of ${A.length}, by deaths recorded, then by alert level.</p>`:''}`:`<p class="src">${past.items.length?'Nothing in these sources began this month.':'Past alerts could not be loaded.'}</p>`}
 <h2>Disasters in ${yr(T)}</h2>${D.length?D.map(row).join(''):'<p class="src">None on this map yet.</p>'}
 ${W.length?`<h2>Wars under way</h2>${W.map(row).join('')}`:''}
 <p class="src" style="margin-top:28px">The globe shows events that began in the three months to ${named(T)}. ${esc(past.gaps||'')}${past.tollsBy?` ${esc(past.tollsBy)} read the death tolls from the source text; open an event to see its date and source.`:''} Sources: ${(past.sources||[]).map(x=>`${web(x.url)?`<a href="${web(x.url)}">${esc(x.name)}</a>`:esc(x.name)}, ${esc(x.licence)}`).join('; ')}.</p>`}

// "Homes destroyed, at least" with 240 reads better as "At least 240".
const LEAD=/, (at least|more than|over)$/,least=f=>{const m=f.label.match(LEAD);return m?m[1][0].toUpperCase()+m[1].slice(1)+' '+f.value:f.value};
// One national figure over time. A gap in the sources stays a gap, because bars sit at their own dates.
function chart(s,e){const P=s.points,a=Date.parse(P[0].date),z=Date.parse(P.at(-1).date),max=Math.max(...P.map(p=>p.value)),w=Math.min(9,70/P.length);
 return`<h2>${esc(s.label)}</h2><div class="ser" role="img" aria-label="${esc(P.map(p=>`${day(p.date)}: ${num(p.value)}`).join('. '))}">${P.map(p=>`<i style="left:${(Date.parse(p.date)-a)/(z-a)*(100-w)}%;width:${w}%;height:${p.value/max*100}%" title="${day(p.date)}: ${num(p.value)} ${esc(s.unit)}"></i>`).join('')}</div><p class="serx"><span>${day(P[0].date)}<b>${num(P[0].value)}</b></span><span>${day(P.at(-1).date)}<b>${num(P.at(-1).value)}</b></span></p>${s.note?`<p class="src">${esc(s.note)}</p>`:''}`}
const tag=(x,S)=>{if(!x.date)return'Latest';const y=x.date.slice(0,4);return S.filter(o=>o.date?.startsWith(y)).length>1?new Date(x.date.slice(0,10)+'T12:00').toLocaleDateString('en-US',{month:'short',year:'numeric'}):y};
function steps(e){const S=snaps(e),x=S[e.at],last=S.at(-1).measure;return S.length<2?'':`<div class="steps" role="group" aria-label="Choose a year">${S.map((o,i)=>`<button data-snap="${i}" aria-pressed="${i===e.at}">${tag(o,S)}</button>`).join('')}</div><p class="src">${day(x.measure.date)}. ${esc(x.note||'')}${x.measure.label!==last.label||x.measure.unit!==last.unit?' This is a different measure from the latest one, so heights can\'t be compared with it.':''}${x.sources?.length?` Source: ${x.sources.map(s=>web(s.url)?`<a href="${web(s.url)}">${esc(s.name)}</a>`:esc(s.name)).join(', ')}.`:''}</p>`}
function detail(e){const ids=[...new Set((e.claims||[]).map(c=>c.source))],n=id=>ids.indexOf(id)+1,rows=e.geo?e.geo.features.map(f=>f.properties).filter(p=>+p.value).sort((a,b)=>b.value-a.value):[];
 $('#panel').innerHTML=`<a class="home" href="#world">Back to the globe</a>${e.areas&&e.at<snaps(e).length-1?`<p class="then">The map shows figures for ${day(snaps(e)[e.at].measure.date||snaps(e)[e.at].date)}. The text below uses the latest ones.</p>`:''}<h3>${esc(e.headline)}</h3><p>${esc(e.summary)}</p>
 ${e.facts?`<dl class="facts">${e.facts.map(f=>`<div><dt>${esc(f.label.replace(LEAD,''))}<br><span class="src">${[day(f.date),esc((e.docs?.[f.source]?.t||'').replace(/ \(our summary.*/,''))].filter(Boolean).join(', ')}</span></dt><dd>${esc(least(f))}</dd></div>`).join('')}</dl>`:''}
 ${e.spots?.length?`<h2>Look closer</h2><div id="spots">${e.spots.map((s,i)=>`<button data-spot="${i}">${esc(s.name)}</button>`).join('')}</div><p id="note" class="src"></p>`:''}
 ${e.series?.points?.length>1?chart(e.series,e):''}
 ${rows.length?`<h2>${esc(e.measure.label)}</h2>${steps(e)}${rows.slice(0,10).map(p=>`<button class="war-row" data-area="${esc(p.name)}"><span>${esc(p.name)}</span><i style="--w:${p.value/rows[0].value*100}%"></i><b>${num(p.value)}</b></button>`).join('')}${rows.length>10?`<p class="src">The ten highest of ${rows.length}.</p>`:''}`:''}
 ${e.claims?.length?`<h2>Brief</h2><p class="src">Written by Cohere Command A+ from the sources below. Tap a number to see the passage behind each sentence.${Object.values(e.docs).some(d=>/our summary of its data/.test(d.t))?' Where the source is a table of figures, the passage is our summary of it.':''}</p><p>${e.claims.map((c,i)=>`${esc(c.text)} <button class="cite" data-claim="${i}" aria-expanded="false" aria-label="Source ${n(c.source)}">${n(c.source)}</button>`).join(' ')}</p><div class="proof" hidden></div>`:''}
 <details><summary>Sources and limits</summary>${(e.limits||[]).map(l=>`<p>${esc(l)}</p>`).join('')}<ul>${(e.sources||[]).map(s=>`<li>${web(s.url)?`<a href="${web(s.url)}">${esc(s.name)}</a>`:esc(s.name)}, ${esc(s.licence)}</li>`).join('')}</ul></details>`}
function proof(t){const c=cur.claims[+t.dataset.claim],d=cur.docs[c.source],box=$('#panel .proof'),was=t.getAttribute('aria-expanded')==='true';$('#panel').querySelectorAll('.cite').forEach(x=>x.setAttribute('aria-expanded','false'));box.hidden=was;if(was)return;t.setAttribute('aria-expanded','true');
 const q=c.quote.trim(),i=d.x.toLowerCase().indexOf(q.toLowerCase());box.innerHTML=`<b>${web(d.u)?`<a href="${web(d.u)}">${esc(d.t)}</a>`:esc(d.t)}</b>${i<0?esc(d.x):`${esc(d.x.slice(0,i))}<mark>${esc(d.x.slice(i,i+q.length))}</mark>${esc(d.x.slice(i+q.length))}`}`}

const alertPop=x=>{pop?.remove();const f=[x.place&&esc(x.place),toll(x),x.people&&`${num(x.people)} people ${esc(x.peopleIs)}`,x.area&&`${num(x.area)} ${esc(x.areaUnit)} affected`,x.wide&&(x.toll||x.source!=='GDACS'?'The dot marks the middle of the country, not the place hit':'The dot marks the middle of a large region')].filter(Boolean).map(t=>t+'. ').join('');
 pop=new maplibregl.Popup({maxWidth:'270px'}).setLngLat(x.c).setHTML(`<b>${esc(x.title)}</b>${x.type==='Earthquake'?'':'Since '}${day(x.start)}. ${f}${x.level?`Alert level ${esc(x.level)}. `:x.source==='GDACS'?'Not rated. ':''}${web(x.url)?`<a href="${web(x.url)}">${esc(x.source)}</a>`:esc(x.source)}${web(x.report?.url)?`. Also on <a href="${web(x.report.url)}">${esc(x.report.source)}</a>`:''}`).addTo(G)};
const paint=()=>G.getSource('live')?.setData({type:'FeatureCollection',features:[...alerts()].filter(x=>fires||x.type!=='Wildfire'||x.level!=='green').reverse().map(x=>({type:'Feature',properties:{id:x.id,l:x.level||'none',m:x.mag||5,a:T==null?1:[1,.55,.25][T-mon(x.start)]},geometry:{type:'Point',coordinates:x.c}}))});
$('#panel').onchange=e=>{if(e.target.id==='fires'){fires=e.target.checked;paint()}};
$('#panel').onclick=ev=>{const t=ev.target.closest('button');if(!t)return;const d=t.dataset;
 if(d.go)location.hash=d.go;
 else if(t.id==='tonow')seek(null);
 else if(d.snap){cur.at=+d.snap;detail(cur);stage(cur).then(()=>{detail(cur);$(`[data-snap="${cur.at}"]`)?.focus()})}
 else if(d.live){const x=[...(live.items||[]),...past.items].find(i=>i.id===d.live);fly({center:x.c,zoom:x.wide?2.2:3.6,duration:1600});if(phone())$('#globe').scrollIntoView({behavior:calm?'auto':'smooth'});alertPop(x)}
 else if(d.claim)proof(t);
 else if(d.spot){const s=cur.spots[+d.spot];fly({center:s.c,zoom:s.zoom||15,duration:1600});$('#note').textContent=s.note||''}
 else if(d.area){const f=cur.geo.features.find(f=>f.properties.name===d.area);area(f.properties,box({features:[f]}).getCenter())}};

// The timeline itself: one bar per month, as tall as the number of alerts that began then.
function rail(){const n=Array(LAST+1).fill(0),red=Array(LAST+1).fill(0);for(const x of past.items){const m=mon(x.start);if(m>=0&&m<=LAST){n[m]++;if(x.level==='red')red[m]++}}const max=Math.max(1,...n);
 $('#bars').innerHTML=n.map((v,i)=>`<i style="height:${v/max*100}%;--r:${v?red[i]/v*100:0}%"></i>`).join('');
 $('#stars').innerHTML=EV.filter(e=>e.kind==='disaster'&&mon(e.date)>=0).map(e=>`<i style="left:${(mon(e.date)+.5)/(LAST+1)*100}%"></i>`).join('');
 $('#years').innerHTML=Array.from({length:yr(LAST)-Y0+1},(_,i)=>{const w=Math.min(12,LAST+1-i*12);return`<span style="flex:${w} 1 0">${w>3?Y0+i:''}</span>`}).join('');$('#when0').max=LAST+1;tick()}
function tick(){const i=T??LAST+1;$('#when0').value=i;$('#when0').setAttribute('aria-valuetext',T==null?'Today':named(T));$('#when1').textContent=T==null?'Today':named(T);$('#line').style.setProperty('--x',T==null?'100%':(T+.5)/(LAST+1)*100+'%');[...$('#bars').children].forEach((b,k)=>b.className=T!=null&&T-k>=0&&T-k<3?'on':'');$('#play').setAttribute('aria-label',playing?'Pause':'Play from 2021');$('#play').classList.toggle('on',!!playing)}
function seek(m){T=m==null||m>LAST?null:Math.max(0,m);pop?.remove();tick();paint();show();if(!cur){list();$('#world aside').scrollTop=0}}
function halt(){clearInterval(playing);playing=0;tick()}
$('#when0').oninput=e=>{const m=+e.target.value;halt();seek(m)};
$('#play').onclick=()=>{if(playing)return halt();if(T==null)seek(0);playing=setInterval(()=>{if(cur||$('#world').hidden)return halt();seek(T+1);if(T==null)halt()},calm?1200:650);tick()};

function show(){$('#line').hidden=!!cur;const newest=EV.filter(e=>e.kind==='disaster').map(e=>e.date.slice(0,4)).sort().pop();marks.forEach((m,i)=>{const e=EV[i];m.getElement().classList.toggle('old',T==null&&e.kind==='disaster'&&!e.date.startsWith(newest));cur||!then(e)?m.remove():m.addTo(G)});G.setLayoutProperty('live','visibility',cur?'none':'visible')}
async function route(first){const h=location.hash.slice(1),ven=VEN.includes(h)||h.startsWith('desk');if(!first&&$('#ven').hidden===ven)scrollTo(0,0);
 if(!first&&!ven){scrollTo(0,0);$('#world aside').scrollTop=0}
 $('#world').hidden=ven;$('#ven').hidden=!ven;
 if(ven){document.title='Groundtruth, Venezuela';if(!started){started=true;startVenezuela()}else window.showVenezuela?.(h==='venezuela'||h==='coast'?null:h);return}
 document.title='Groundtruth';G.resize();const e=EV.find(x=>x.id===h&&!x.full)||null,was=cur;cur=e;$('#lead').hidden=!!e;show();
 if(!e){list();await stage({});if(was||!first)fly(home());spin=!calm;return}
 halt();atTime(e);detail(e);await stage(e);if(cur!==e)return;if(e.areas)detail(e);frame(e,first)}

try{G=mk('over')}catch(e){$('#panel').innerHTML='<p>This page needs 3D graphics (WebGL), and this browser has it turned off. Try another browser or device.</p>';throw e}
window.GTmap=G;
['mousedown','touchstart','wheel'].forEach(k=>G.on(k,()=>spin=false));
const turn=()=>{if(spin&&!cur&&!$('#world').hidden&&!G.isMoving())G.jumpTo({center:[G.getCenter().lng+.035,G.getCenter().lat]});requestAnimationFrame(turn)};
const get=u=>fetch(u).then(r=>{if(!r.ok)throw Error(u);return r.json()});
Promise.all([get('events/index.json').then(k=>Promise.all(k.map(i=>get(`events/${i}.json`).catch(e=>(console.error(e),null))))),ready(G)]).then(([e])=>{
 EV=e.filter(Boolean).sort((a,b)=>b.date>a.date?1:-1);
 G.addSource('live',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
 G.addLayer({id:'live',type:'circle',source:'live',paint:{'circle-radius':['match',['get','l'],'red',9,'orange',7,['interpolate',['linear'],['get','m'],4.5,3,7,9]],'circle-color':['match',['get','l'],'red',css('--coral'),'orange',css('--road'),'green',css('--mist'),'#4f8388'],'circle-opacity':['*',.9,['get','a']],'circle-stroke-width':['match',['get','l'],'red',6,'orange',5,1],'circle-stroke-color':['match',['get','l'],'red',css('--coral'),'orange',css('--road'),css('--foam')],'circle-stroke-opacity':['match',['get','l'],'red',.3,'orange',.3,.55]}});
 const found=e=>cur?.geo?hitArea(e.point):cur?null:hitAlert(e.point);
 G.on('click',ev=>{const h=found(ev);if(h)cur?area(h.properties,ev.lngLat):alertPop(h)});
 G.on('mousemove',ev=>{G.getCanvas().style.cursor=found(ev)?'pointer':''});
 marks=EV.map(e=>{const b=document.createElement('button');b.className=`mk ${e.kind} ${e.side||''}`;b.style.setProperty('--k',`var(${COL[e.kind]})`);b.innerHTML=`<i></i><span>${esc(e.title)}</span>`;b.onclick=()=>location.hash=e.id;const m=new maplibregl.Marker({element:b,opacityWhenCovered:'0'}).setLngLat(e.center);b.setAttribute('aria-label',`${e.title}, ${e.type}`);return m});
 if(EV.some(e=>e.kind==='war'))$('#lead').textContent='Disasters and wars, seen from above, with the evidence behind every sentence.';
 rail();route(true);turn();get('data/past.json').then(p=>{past=p;rail();if(T!=null)seek(T)}).catch(e=>console.warn('Past alerts:',e.message));window.GTLive?.watch(l=>{live=l;paint();if(!cur&&!$('#world').hidden){const y=$('#world aside').scrollTop,a=document.activeElement?.dataset?.live;list();$('#world aside').scrollTop=y;if(a)$(`[data-live="${CSS.escape(a)}"]`)?.focus()}},5);addEventListener('hashchange',()=>route())}).catch(e=>{$('#panel').innerHTML='<p>The globe could not load. Reload the page to try again.</p>';console.error(e)});
new ResizeObserver(()=>slide()).observe($('#globe'));
}
