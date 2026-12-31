// The decision desk: an agent compares options with sources, a person approves or rejects, and every choice is logged.
{
const $=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';'),calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const KEY='groundtruth-decisions',TIMES=['','once','twice'],times=n=>TIMES[n]||n+' times';
let D=null,V=null,q=null,pins=[],form=null,log=[],store=null,saved='';
const local={read(){try{return JSON.parse(localStorage.getItem(KEY))||[]}catch{return[]}},write(){try{localStorage.setItem(KEY,JSON.stringify(log));return true}catch{return false}}};
const clock=t=>new Date(t).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'});
const opt=(Q,id)=>Q.options.find(o=>o.id===id),find=id=>D.questions.find(x=>x.id===id);
// Where each option stands, worked out from the log alone. Nothing in the log is ever changed.
function stand(Q){const s={};let yes=null;for(const e of log)if(e.q===Q.id){if(e.act==='approved'){if(yes&&yes!==e.opt)s[yes]='replaced';yes=e.opt;s[e.opt]='approved'}else{if(yes===e.opt)yes=null;if(e.act==='rejected')s[e.opt]='rejected';else delete s[e.opt]}}return{s,yes}}
const merge=more=>{const m=new Map([...log,...more].filter(e=>e&&e.id&&e.at).map(e=>[e.id,e]));log=[...m.values()].sort((a,b)=>a.at<b.at?-1:a.at>b.at?1:a.id<b.id?-1:1)};

// Kept in this browser. On claude.ai it is also kept in the viewer's own private space, so it follows them between devices.
async function connect(){
 log=[];merge(local.read());saved=local.write()?'Kept in this browser.':'This browser won\'t keep the log after you close the page.';
 if(!window.claude?.use)return;
 const [db,user]=await Promise.all([claude.use('db'),claude.use('user')]).catch(()=>[]),id=await user?.id?.();if(!db||!id)return;
 const box=db.collection('data/users/'+id);let sent=false;
 box.onSnapshot(s=>{merge(s.docs.map(d=>d.data()));if(s.metadata.fromCache)return;store=box;saved='Kept privately in your account, with this page.';local.write();
  if(!sent){sent=true;const have=new Set(s.docs.map(d=>d.id));for(const e of log)if(!have.has(e.id))box.doc(e.id).set(e).catch(()=>{})}
  if(!form)refresh()},()=>{store=null;saved='Kept in this browser.';refresh()})}
async function record(e){e={id:Date.now().toString(36)+Math.random().toString(36).slice(2,7),at:new Date().toISOString(),...e};merge([e]);const ok=local.write();
 if(store)try{await store.doc(e.id).set(e)}catch{saved=ok?'Your last choice is kept only in this browser.':'Your last choice could not be saved.'}else if(!ok)saved='This browser won\'t keep the log after you close the page.'}

const said={approved:'Approved',rejected:'Rejected',replaced:'Replaced by a later approval'};
const steady=Q=>{const [a,b]=Q.picks,n=Q.runs;return a[1]===n?`Asked ${n} times, it picked ${esc(a[0])} every time.`:`Asked ${n} times, it picked ${Q.picks.map(p=>`${esc(p[0])} ${times(p[1])}`).join(', ').replace(/, ([^,]*)$/,' and $1')}.${a[1]/n<=.6?' <b>It is split, so weigh this one yourself.</b>':''}`};
const dots=Q=>`<span class="dots" aria-hidden="true">${Q.picks.map((p,i)=>`<i class="d${Math.min(i,2)}"></i>`.repeat(p[1])).join('')}</span>`;
const history=()=>log.length?`<ol id="log">${[...log].reverse().map(e=>{const Q=find(e.q),o=Q&&opt(Q,e.opt),was=e.agent;return`<li class="${esc(e.act)}"><b>${e.act==='approved'?'Approved':e.act==='rejected'?'Rejected':'Reopened'}: ${esc(e.name||o?.name)}</b><span>${esc(e.title||Q?.q)}</span><span>${clock(e.at)}${e.act==='reopened'?'':e.opt===was?', the agent\'s pick':e.act==='approved'?`. The agent picked ${esc(e.agentName||'another option')}`:''}</span>${e.note?`<q>${esc(e.note)}</q>`:''}</li>`}).join('')}</ol><p class="src">${saved} Nothing is removed, so a changed mind shows as a new line.</p><button class="plain" id="csv">Download the log</button><p class="src" id="csvsay" role="status"></p>`:'<p class="src">No decisions yet. Each approval and rejection will be listed here with its time and your reason.</p>';

function home(){return`<a class="home" href="#venezuela">Back to the map</a><h3>Decision desk</h3><p>An AI agent looked through the records and compared three options for each question. You approve or reject them.</p>
 <div id="asks">${D.questions.map(Q=>{const {yes,s}=stand(Q),n=Object.keys(s).length;return`<a href="#desk-${Q.id}" class="${yes?'done':''}"><small>${Q.asof}</small><b>${esc(Q.q)}</b><span>${yes?`You approved ${esc(opt(Q,yes)?.name)}`:`${n?`${n} rejected so far. `:''}The agent's pick is ${esc(opt(Q,Q.recommended).name)}`}</span>${dots(Q)}</a>`}).join('')}</div>
 <p class="src">Each dot is one of ten separate tries by the agent. Matching dots are the same answer.</p>
 <h2>Decision log</h2>${history()}
 <details><summary>How this works, and its limits</summary>
 <p>This is a demonstration on a past event. Approving something here changes only this page.</p>
 <p>The agent is Cohere Command A+. It lists records, reads them and measures distances with tools, then picks three options. It sees only records dated on or before each question's date.</p>
 <p>Every sentence points to exact words in a record. Code checks the numbers, a second pass by the model checks that the words support the sentence, and a third checks that the fact belongs on its side. Mistakes can still get through.</p>
 <p>We chose the questions, and what counts for and against, for this demonstration. Different priorities could give different picks.</p>
 <p>The health centre visits were on June 25, so stock and access may have changed since. The damage signals were calculated later, and are treated here as if they were available on July 13.</p></details>`}

let nums=[];const cite=c=>c.evidence.map((v,i)=>{let n=nums.indexOf(v.record);if(n<0)n=nums.push(v.record)-1;return c.evidence.findIndex(x=>x.record===v.record)===i?`<button class="cite" data-r="${esc(v.record)}" data-q="${esc(JSON.stringify(c.evidence.filter(x=>x.record===v.record).map(x=>x.quote)))}" aria-expanded="false" aria-label="Source ${n+1}">${n+1}</button>`:''}).join(' ');
const lines=(L,none)=>L.length?`<ul>${L.map(c=>`<li>${esc(c.text)} ${cite(c)}<div class="proof" hidden></div></li>`).join('')}</ul>`:`<p class="src">${none}</p>`;
function ask(Q){nums=[];const {s,yes}=stand(Q),i=D.questions.indexOf(Q),next=D.questions[(i+1)%D.questions.length],top=opt(Q,Q.recommended),keys=Object.keys(top.facts);
 return`<a class="home" href="#desk">All questions</a><p class="when">${Q.asof}, 2026</p><h3>${esc(Q.q)}</h3><p>${esc(Q.aim)}</p>
 <div class="pick"><h4>The agent's pick</h4><p class="big">${esc(top.name)}</p>${lines(Q.why,'')}<p class="steady">${dots(Q)}<span>${steady(Q)}</span></p></div>
 <h2>Side by side</h2><table><thead><tr><td></td>${Q.options.map((o,n)=>`<th scope="col"><i>${n+1}</i>${esc(o.name)}</th>`).join('')}</tr></thead><tbody>${keys.map(k=>`<tr><th scope="row">${esc(k)}</th>${Q.options.map(o=>`<td>${esc(o.facts[k])}</td>`).join('')}</tr>`).join('')}</tbody></table>
 <p class="src">Taken straight from the records, not written by AI.</p>
 ${Q.options.map((o,n)=>`<article id="o-${o.id}" class="opt ${s[o.id]||''}"><header><i>${n+1}</i><h3>${esc(o.name)}</h3>${s[o.id]?`<em>${said[s[o.id]]}</em>`:o.id===Q.recommended?'<em>Agent\'s pick</em>':''}</header>
  <div class="sides"><div><h4>For</h4>${lines(o.for,'No strong reason found in these records.')}</div><div><h4>Against</h4>${lines(o.against,'No drawback found in these records.')}</div></div>
  ${form?.opt===o.id?`<form novalidate><label for="note">${form.act==='approved'?o.id===Q.recommended?'Why? Optional':`Why this and not ${esc(top.name)}?`:'Why not? Optional'}</label><textarea id="note" rows="2" maxlength="400" ${form.act==='approved'&&o.id!==Q.recommended?'required aria-describedby="need"':''}></textarea><p id="need" class="warn" role="alert"></p><button class="go">${form.act==='approved'?'Confirm approval':'Confirm rejection'}</button><button type="button" class="plain" data-cancel>Cancel</button></form>`
  :`<div class="acts">${s[o.id]==='approved'||s[o.id]==='rejected'?`<button class="plain" data-act="reopened" data-o="${o.id}">Reopen</button>`:`<button class="go" data-act="approved" data-o="${o.id}">Approve</button><button class="plain" data-act="rejected" data-o="${o.id}">Reject</button>`}${o.c?`<button class="plain" data-fly="${o.id}">Show on the map</button>`:''}</div>`}</article>`).join('')}
 <details><summary>What the agent did</summary><ol class="trace">${Q.trace.map(t=>`<li>${esc(t)}</li>`).join('')}</ol><p><b>Told to count in favour:</b> ${esc(Q.pro)}.</p><p><b>Told to count against:</b> ${esc(Q.con)}.</p></details>
 <a class="nextq" href="#desk-${next.id}"><small>Next question</small>${esc(next.q)}</a>`}

function refresh(){if($('#desk').hidden)return count();const y=$('#ven aside').scrollTop;$('#desk').innerHTML=q?ask(q):home();$('#ven aside').scrollTop=y;mark();count()}
function count(){const n=D.questions.filter(Q=>!stand(Q).yes).length;$('#deskgo span').textContent=n?`${n===D.questions.length?n:n+' of '+D.questions.length} decisions are waiting for you`:'All decisions made'}
function mark(){if(!q)return;const {s}=stand(q);for(const p of pins)p.getElement().className='maplibregl-marker maplibregl-marker-anchor-center opin '+(s[p.id]||'')+(p.id===q.recommended?' top':'')+(p.left?' l':'')}
function place(){pins.forEach(p=>p.remove());pins=[];if(!q)return;const b=new maplibregl.LngLatBounds(),P=q.options.filter(o=>o.c);P.forEach(o=>b.extend(o.c));
 // Pins that would overlap are lifted on a stem.
 const span=b.isEmpty()?1:Math.max(b.getEast()-b.getWest(),.02),up={};P.forEach((o,i)=>up[o.id]=P.slice(0,i).filter(x=>Math.abs(x.c[0]-o.c[0])/span*$('#stage').clientWidth*.6<150).length);
 pins=q.options.map((o,n)=>[o,n]).filter(([o])=>o.c).map(([o,n])=>{const e=document.createElement('button');e.innerHTML=`<i>${n+1}</i><span>${esc(o.name)}</span>`;e.style.setProperty('--up',up[o.id]*64+'px');
  const m=new maplibregl.Marker({element:e,opacityWhenCovered:'1',offset:[0,-64*up[o.id]]}).setLngLat(o.c).addTo(V.map(q.step));m.id=o.id;m.left=!b.isEmpty()&&o.c[0]>b.getCenter().lng;e.setAttribute('aria-label',`Option ${n+1}, ${o.name}`);e.onclick=()=>$('#o-'+o.id).scrollIntoView({behavior:calm?'auto':'smooth',block:'start'});return m});
 mark();if(!b.isEmpty())V.frame(b)}

window.GTDesk={
 async start(v){V=v;D=await fetch('data/desk.json').then(r=>r.json());connect();count();$('#deskgo').hidden=false},
 open(id){const was=q;q=find(id)||null;form=null;$('#desk').hidden=false;document.body.classList.add('desking');V.resize();$('#desk').innerHTML=q?ask(q):home();$('#ven aside').scrollTop=0;if(innerWidth<860)$(q?'#stage':'#desk').scrollIntoView();
  if(q)V.step(q.step);else if(was){V.free();V.whole()}place();count()},
 close(){if(!D||$('#desk').hidden)return;q=null;form=null;$('#desk').hidden=true;$('#desk').innerHTML='';document.body.classList.remove('desking');place();V.free();V.resize();count()}};

$('#desk').onclick=async e=>{const t=e.target.closest('button');if(!t)return;const d=t.dataset;
 if(d.r){const box=t.closest('li').querySelector('.proof'),was=t.getAttribute('aria-expanded')==='true';t.closest('li').querySelectorAll('.cite').forEach(x=>x.setAttribute('aria-expanded','false'));box.hidden=was;if(was)return;t.setAttribute('aria-expanded','true');
  const r=D.docs[d.r];let x=esc(r.x);for(const k of JSON.parse(d.q))x=x.replace(esc(k),m=>`<mark>${m}</mark>`);box.innerHTML=`<b>${r.u?`<a href="${esc(r.u)}">${esc(r.t)}</a>`:esc(r.t)}</b>${x}`}
 else if(d.act==='reopened'){const o=opt(q,d.o);await record({q:q.id,title:q.q,opt:o.id,name:o.name,act:'reopened',agent:q.recommended,agentName:opt(q,q.recommended).name,note:''});refresh();$(`#o-${o.id} .go`)?.focus()}
 else if(d.act){form={opt:d.o,act:d.act};refresh();$('#note').focus()}
 else if('cancel'in d){const o=form.opt;form=null;refresh();$(`#o-${o} .go`)?.focus()}
 else if(d.fly){V.fly(opt(q,d.fly).c);if(innerWidth<860)$('#stage').scrollIntoView({behavior:calm?'auto':'smooth'})}
 else if(t.id==='csv')save()};
$('#desk').addEventListener('submit',async e=>{e.preventDefault();const note=$('#note').value.trim(),o=opt(q,form.opt);if(form.act==='approved'&&o.id!==q.recommended&&!note){$('#need').textContent='Give a short reason, because this differs from the agent\'s pick.';$('#note').focus();return}
 const f=form;form=null;await record({q:q.id,title:q.q,opt:o.id,name:o.name,act:f.act,agent:q.recommended,agentName:opt(q,q.recommended).name,note});refresh();$(`#o-${o.id} .acts button`)?.focus()});
async function save(){
 // A leading =, +, - or @ would run as a formula in a spreadsheet.
 const cell=v=>`"${String(v??'').replace(/^[=+\-@\t]/,"'$&").replace(/"/g,'""')}"`,rows=[['Time','Question','Option','Decision','Agent\'s pick','Reason'],...log.map(e=>[e.at,e.title,e.name,e.act,e.agentName,e.note])],csv=rows.map(r=>r.map(cell).join(',')).join('\r\n'),filename='groundtruth-decisions.csv';
 try{const dl=window.claude?.use?await claude.use('downloads'):null;if(dl){await dl.save({filename,data:csv});return}
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv'}));a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
 catch{$('#csvsay').textContent='The file was not saved. You can try again.'}}
}
