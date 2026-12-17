
'use strict';
const $=s=>document.getElementById(s), D=window.releaseMetadata,M=D.map;
const fmt=n=>n.toLocaleString('en-US'),pct=(v,n)=>n?(v*100/n).toFixed(1)+'%':'—',el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
if(!window.fullMapIndex||!window.fullMapPositions){$('sourceMsg').textContent='Keep all release files together in the same folder.';throw Error('Local map assets missing')}
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),I=window.fullMapIndex;
const P=bytes(I.platform),ref=bytes(I.ref),offset=new Uint32Array(bytes(I.offset).buffer),point=bytes(I.point),stance=bytes(I.stance),evidence=bytes(I.evidence),xy=new Float64Array(bytes(window.fullMapPositions).buffer);
const recordTypes=bytes(I.recordType),fileChecks=I.chunkHashes;
delete window.fullMapIndex;delete window.fullMapPositions;
for(const k of Object.keys(I))delete I[k];
const topicsOf=D.labels.map(r=>r[0]),colors=['#087461','#ab432a','#385e87'],polNames=['Positive','Negative','Neutral'],moods=['Unscored',...polNames],N=P.length;
const sel={p:-1,t:-1,j:-1},view={x:.5,y:.5,z:1},PAGE=20;
let allMatches=[],matches=[],masks=new Uint8Array(N),matchLinks=0,selection=-1,localIds=null,currentPage=0,readerToken=0,recordToken=0,tab='records',frame=0,bins,summary=[],pickedCell=null;
const scene=$('scene'),cv=$('map'),ctx=cv.getContext('2d'),$t=$('topic'),$j=$('point');
scene.style.aspectRatio=M.w+'/'+M.h;
const bg=new Image();bg.onload=queue;bg.src=M.url;
const regImg=new Image();let regMap;regImg.onload=()=>{const c=document.createElement('canvas');c.width=regImg.width;c.height=regImg.height;const g=c.getContext('2d');g.drawImage(regImg,0,0);regMap=g.getImageData(0,0,c.width,c.height).data};regImg.src=M.regions;
function opt(e,value,label){e.add(new Option(label,String(value)))}
opt($t,-1,'All eight topics');D.topics.forEach((s,k)=>opt($t,k,'T'+(k+1)+' · '+s));
const platformIds=D.platforms.map((_,i)=>i);
const languageGroups=[
 {id:-2,name:'Chinese-world',members:['Zhihu','Weibo','Bilibili']},
 {id:-3,name:'English-world',members:['Reddit','YouTube','Hacker News']}
].map(group=>({...group,platforms:group.members.map(name=>D.platforms.indexOf(name))}));
const scopes=[
 {id:-1,name:'All platforms',platforms:platformIds},...languageGroups,
 ...platformIds.map(p=>({id:p,name:D.platforms[p],platforms:[p]}))
];
const scopeById=new Map(scopes.map(scope=>[scope.id,scope]));
for(const scope of scopes){
 const b=el('button',scope.name);
 if(scope.members)b.title=scope.members.join(' · ');
 b.dataset.id=scope.id;b.onclick=()=>change(scope.id,sel.t,sel.j);$('platforms').append(b)
}
const tags=D.topics.map((s,k)=>{const a=el('div',null,'tag');a.style.setProperty('--tint',M.tints[k]);scene.append(a);return a});
function pickTopic(k){change(sel.p,k,-1)}
function pickPoint(k,j){change(sel.p,k,j)}
$t.onchange=()=>pickTopic(+$t.value);
$j.onchange=()=>{const id=+$j.value;change(sel.p,id<0?sel.t:topicsOf[id],id)};
function change(p,t,j){
 if(j!==sel.j){$('showPins').checked=j>=0;reset()}
 else if(j<0)$('showPins').checked=false;
 $('showPins').disabled=j<0;
 sel.p=p;sel.t=t;sel.j=j;
 if(unfiltered()){$('browseMode').value='top';$('rankScope').value='-1';$('showPins').checked=true}
 currentPage=0;selection=-1;localIds=null;pickedCell=null;refresh()}
function summarize(k){
 const groups=new Map();let total=0;
 for(const [t,p,j,n,b,c,u,pos,neg,neu] of D.stat){
  if(t!==k||!scopeById.get(sel.p).platforms.includes(p))continue;total+=n;
  let q=groups.get(j);if(!q){q={id:j,n:0,scores:[0,0,0]};groups.set(j,q)}q.n+=n;q.scores[0]+=pos;q.scores[1]+=neg;q.scores[2]+=neu
 }
 const all=[...groups.values()].filter(q=>q.n>0).sort((a,b)=>b.n-a.n||a.id-b.id);
 return {total,all,named:all.filter(q=>!D.labels[q.id][2])}
}
function refresh(){
 $t.value=sel.t;$j.replaceChildren();opt($j,-1,'All discussion points');
 summary=D.topics.map((_,k)=>summarize(k));
 for(let k=0;k<8;k++){if(sel.t>=0&&sel.t!==k)continue;const group=document.createElement('optgroup');group.label='T'+(k+1)+' · '+D.topics[k];const ids=new Set(summary[k].all.map(q=>q.id));if(sel.j>=0&&topicsOf[sel.j]===k)ids.add(sel.j);
 for(const id of ids){group.append(new Option(D.labels[id][1],id))}$j.append(group)}
 $j.value=sel.j;document.querySelectorAll('#platforms button').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.id===sel.p));
 matches=[];allMatches=[];matchLinks=0;masks.fill(0);
 const platforms=scopeById.get(sel.p).platforms;
 let corpusRecords=0,corpusLinks=0;
 for(let i=0;i<N;i++){
  if(!platforms.includes(P[i]))continue;
  let h=0,mask=0,recordLinks=0;
  for(let a=offset[i];a<offset[i+1];a++){
   const j=point[a];
   if((sel.t>=0&&topicsOf[j]!==sel.t)||(sel.j>=0&&sel.j!==j))continue;
   recordLinks++;
   if(stance[a]){h++;mask|=1<<(stance[a]-1)}
  }
  if(recordLinks){allMatches.push(i);corpusRecords++;corpusLinks+=recordLinks}
  if(sel.t<0&&sel.j<0)mask|=reviewMasks[i];
  if(mask){matches.push(i);masks[i]=mask}
  matchLinks+=h;
 }
 $('counts').textContent=fmt(corpusRecords)+' records · '+fmt(corpusLinks)+' record–topic links · '+fmt(matches.length)+' scored records · '+fmt(matchLinks)+' scored record–topic links';
 tags.forEach((a,k)=>{const info=summary[k],b=el('button','T'+(k+1)+' · '+D.topics[k],'topicname');b.onclick=()=>{pickTopic(sel.t===k&&sel.j<0?-1:k);if(sel.t>=0&&scene.classList.contains('compact'))openTab('points')};a.classList.toggle('active',k===sel.t);a.replaceChildren(b);
 for(const q of info.named.slice(0,3)){const r=el('button',null,'rank');r.setAttribute('aria-pressed',q.id===sel.j);r.append(el('span',D.labels[q.id][1]),el('span',pct(q.n,info.total)));const bar=el('span',null,'mini');const scored=q.scores.reduce((sum,v)=>sum+v,0);
 if(scored){q.scores.forEach((v,c)=>{const part=el('i');part.style.width=100*v/scored+'%';part.style.background=colors[c];bar.append(part)});r.title=polNames.map((name,c)=>name+' '+pct(q.scores[c],scored)).join(' · ')}else r.title='No scored passages';
 r.append(bar);r.onclick=()=>pickPoint(k,sel.j===q.id?-1:q.id);a.append(r)}
 const more=el('button','View all '+info.named.length+' discussion points','all');more.onclick=()=>{pickTopic(k);openTab('points')};a.append(more)});
 syncBrowse();renderPlatformComparison();renderRanking();openTab(tab);queue();
}
function renderPlatformComparison(){
 const t=sel.t,j=sel.j,group=t<0?'All eight STM topics':'T'+(t+1)+' · '+D.topics[t];
 $('compareTitle').textContent=group+' — '+(j>=0?D.labels[j][1]+' by platform':'leading discussion point by platform');
 const scope=t<0?'across all eight topics':'in this STM topic';
 $('compareNote').textContent='Share = discussion-point links / all links '+scope+' on that platform or in that group. Group percentages use pooled counts. Select a linked point to browse the scored records used for the stance percentages.';
 const rows=$('compareRows');
 rows.replaceChildren();
 const active=scopeById.get(sel.p);
 const comparisons=active.members?[active,...scopes.filter(s=>active.platforms.includes(s.id))]:scopes.slice(1);
 comparisons.forEach(({id:p,name,platforms})=>{
  let denominator=0;
  const points=new Map();
  for(const [topicId,platformId,pointId,count,,,,pos,neg,neu] of D.stat){
   if(!platforms.includes(platformId)||(t>=0&&topicId!==t))continue;
   denominator+=count;
   if(j>=0&&j!==pointId)continue;
   const item=points.get(pointId)||{id:pointId,n:0,scores:[0,0,0]};
   item.n+=count;item.scores[0]+=pos;item.scores[1]+=neg;item.scores[2]+=neu;points.set(pointId,item);
  }
  const selected=j>=0?points.get(j):[...points.values()].filter(q=>!D.labels[q.id][2]&&q.n>0).sort((a,b)=>b.n-a.n||a.id-b.id)[0];
  const pointId=j>=0?j:selected?.id,links=selected?.n||0;
  const scores=selected?.scores||[0,0,0],scored=scores.reduce((total,value)=>total+value,0);
  const row=el('tr'),platform=el('th',name),pointCell=el('td');
  platform.scope='row';row.dataset.active=String(p===sel.p);
  if(pointId===undefined){pointCell.textContent='—'}else{
   const label=(t<0?'T'+(topicsOf[pointId]+1)+' · ':'')+D.labels[pointId][1];
   if(scored){const link=el('button',label);link.setAttribute('aria-label','Read '+fmt(scored)+' scored '+name+' records: '+label);
    link.onclick=()=>{$('browseMode').value='all';change(p,topicsOf[pointId],pointId);openTab('records');$('reader').scrollIntoView({block:'nearest'})};pointCell.append(link)}
   else pointCell.textContent=label;
  }
  const share=el('td',links>0&&denominator&&100*links/denominator<.05?'<0.1%':pct(links,denominator));
  share.title=fmt(links)+' / '+fmt(denominator)+(denominator?' = '+(100*links/denominator).toFixed(4)+'%':'');
  row.append(platform,pointCell,el('td',fmt(links)),share,el('td',fmt(scored)));
  scores.forEach(v=>{const cell=el('td',pct(v,scored));cell.title=fmt(v)+' / '+fmt(scored)+' scored';row.append(cell)});
  rows.append(row)
 });
}
function renderRanking(){const box=$('pointlist');box.replaceChildren();
 if(sel.t<0){$('pointSummary').textContent='Choose a topic to see its discussion points and stance shares.';summary.forEach((s,k)=>{const b=el('button','T'+(k+1)+' · '+D.topics[k]+' ('+s.named.length+')','ranked');b.onclick=()=>pickTopic(k);box.append(b)});return}
 const s=summary[sel.t];$('pointSummary').textContent=fmt(s.total)+' topic links · '+s.named.length+' named discussion points';
 for(const q of s.all){const b=el('button',null,'ranked');b.setAttribute('aria-pressed',q.id===sel.j);b.append(el('strong',D.labels[q.id][1]),el('small',fmt(q.n)+' links · '+pct(q.n,s.total)+' of this topic'));
 const n=q.scores.reduce((a,b)=>a+b,0),bar=el('span',null,'mixbar');q.scores.forEach((v,k)=>{const c=el('i');c.style.background=colors[k];c.style.width=n?v*100/n+'%':'0%';bar.append(c)});
 b.append(bar,el('small',n?polNames.map((m,k)=>m+' '+pct(q.scores[k],n)).join(' · ')+' ('+fmt(n)+' scored)':'No scored links','ratio'));b.onclick=()=>{pickPoint(sel.t,q.id);openTab('records')};box.append(b)}
}
function openTab(name){tab=name;$('recordsTab').setAttribute('aria-pressed',name==='records');$('pointsTab').setAttribute('aria-pressed',name==='points');$('reader').hidden=name!=='records';$('ranking').hidden=name!=='points';if(name==='records'){list();inspect()}}
$('recordsTab').onclick=()=>openTab('records');$('pointsTab').onclick=()=>openTab('points');
// Public records have new release IDs. Local text is optional and only available on file://.
const recordId = i => 'R' + String(i + 1).padStart(6,'0');
const typeNames = ['Comment','Timed comment','Featured comment'];
const privateFiles = new Map(), batches = new Map();
let epoch = 0;
function labelFor(i) {
  const lines = [];
  for(let a = offset[i]; a < offset[i+1]; a++) {
    const j = point[a], k = topicsOf[j];
    lines.push('T' + (k+1) + ' · ' + (D.labels[j][2] ? D.topics[k] : D.labels[j][1]));
  }
  return lines.join('   /   ');
}

async function readBatch(file, n) {
  const buf = await file.arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',buf));
  const hex = Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('');
  if (hex !== fileChecks[n]) throw Error('This local file does not match the release.');
  const s = new TextDecoder().decode(buf).trim();
  const head = 'window.fullMapChunk(' + n + ',';
  if (!s.startsWith(head) || !s.endsWith(');')) throw Error('Invalid data wrapper.');
  // JSON only. A user-selected file is never run as a script.
  const rows = JSON.parse(s.slice(head.length,-2));
  if (rows.length !== Math.min(D.chunk,N-n*D.chunk)) throw Error('Wrong row count.');
  return rows.map(row => row[2]);
}

async function raw(i) {
  const n = Math.floor(i/D.chunk), file = privateFiles.get(n), stamp = epoch;
  const base = [typeNames[recordTypes[i]],recordId(i)];
  if (file) {
    try {
      if (!batches.has(n)) {
        batches.set(n,readBatch(file,n));
        if (batches.size > 32) batches.delete(batches.keys().next().value);
      }
      const text = (await batches.get(n))[i%D.chunk];
      if (stamp === epoch && typeof text === 'string' && text.trim()) return [...base,text,true];
    } catch {
      if (stamp === epoch) {
        privateFiles.delete(n);
        batches.delete(n);
        $('localStatus').textContent='A file did not match this release. Showing public labels for that batch.';
      }
    }
  }
  return [...base,labelFor(i),false];
}

function clearText() {
  epoch++;
  privateFiles.clear();
  batches.clear();
  $('pickLocal').value = '';
  $('forgetText').hidden = true;
  $('localStatus').textContent = 'No private files connected.';
  if (selection >= 0) inspect();
  list();
}
if (location.protocol === 'file:' && window.crypto?.subtle) {
  $('offline').hidden = false;
  $('online').hidden = true;
  $('forgetText').onclick = clearText;
  $('pickLocal').onchange = function () {
    const files = Array.from(this.files);
    clearText();
    for (const f of files) {
      const found = /^r(\d{4})\.js$/.exec(f.name);
      if (found && +found[1] < fileChecks.length) privateFiles.set(+found[1], f);
    }
    $('forgetText').hidden = !privateFiles.size;
    $('localStatus').textContent = privateFiles.size
      ? privateFiles.size + ' local batches selected. Files are checked before display.'
      : 'Select the matching Full corpus map files folder.';
    if (selection >= 0) inspect();
    list();
  };
}
function err(e){$('sourceMsg').textContent=e.message}
const threadData=window.layer3Threads;
if(!threadData||!threadData.reviews||threadData.size!==N){$('sourceMsg').textContent='The source-thread index is missing or outdated. Reopen the HTML with its matching threads.js file.';throw Error('Thread index unavailable')}
const threads=threadData.threads,threadOf=new Int32Array(N).fill(-1),rankInfo=new Map();
threads.forEach((thread,k)=>{for(const i of thread[3])threadOf[i]=k});
const reviewMasks=new Uint8Array(N);
for(const [record,judgments] of Object.entries(threadData.reviews)){
 for(const {stance:label} of judgments){
  const k=polNames.indexOf(label);
  if(k<0)throw Error('Unknown comment stance: '+label);
  reviewMasks[Number(record)]|=1<<k;
 }
}
const sampleIds=[];
for(let rank=0;rank<10;rank++){
 for(let p=0;p<D.platforms.length;p++){
  const i=threadData.top[p][rank];
  rankInfo.set(i,{rank:rank+1});sampleIds.push(i);
 }
}
const unfiltered=()=>sel.p===-1&&sel.t===-1&&sel.j===-1;
const sampleMode=()=>unfiltered()&&$('browseMode').value==='top';
const sampleList=()=>Number($('rankScope').value)<0?sampleIds:sampleIds.filter(i=>P[i]===Number($('rankScope').value));
const ids=()=>localIds||(sampleMode()?sampleList():$('browseMode').value==='corpus'?allMatches:matches);
D.platforms.forEach((name,p)=>opt($('rankScope'),p,name));
function syncBrowse(){
 const top=sampleMode();
 if(top){$('mapGrid').after($('comparison'))}else{$('mapLegend').before($('comparison'))}
 $('sampleTools').hidden=false;
 $('browseMode').options[0].disabled=!unfiltered();
 if (!unfiltered() && $('browseMode').value==='top') $('browseMode').value='all';
 $('rankScopeLabel').hidden=!top;
 $('browseHeading').textContent=top?'Top 10 per platform':$('browseMode').value==='corpus'?'All records':'Scored records';
 $('sampleNote').textContent=top?'Ranked by each platform’s archived metric. Select a record for topic labels, stance and conversation links.':'';
 const enabled=top||sel.j>=0;
 $('showPins').disabled=!enabled;
}
function changeSample(){
 selection=-1;currentPage=0;localIds=null;
 $('showPins').checked=sampleMode()||sel.j>=0;
 syncBrowse();openTab('records');queue();
}
$('browseMode').onchange=changeSample;$('rankScope').onchange=changeSample;
function shortType(typ){return typ}
function rankText(i){
 const rank=rankInfo.get(i);
 return '#'+rank.rank+' · by '+threadData.metrics[P[i]];
}
function pick(i,showPage=true){selection=i;if(showPage){const n=ids().indexOf(i);if(n>=0)currentPage=Math.floor(n/PAGE)}openTab('records');queue()}
async function list(){
 const token=++readerToken,arr=ids(),pages=Math.ceil(arr.length/PAGE);currentPage=Math.max(0,Math.min(currentPage,pages-1));const start=currentPage*PAGE,end=Math.min(arr.length,start+PAGE);
 $('page').value=pages?currentPage+1:0;$('page').max=pages;$('page').disabled=!pages;$('pageCount').textContent='of '+fmt(pages);$('prev').disabled=currentPage===0;$('next').disabled=currentPage+1>=pages;
 $('range').textContent=arr.length?fmt(start+1)+'–'+fmt(end)+' of '+fmt(arr.length)+(sampleMode()?' ranked samples':' matching records'):'No matching records.';
 $('cluster').replaceChildren();if(localIds){const c=el('button','Clear cell selection · browse all '+fmt(matches.length),'ghost');c.onclick=()=>{localIds=null;pickedCell=null;selection=-1;currentPage=0;openTab('records');queue()};$('cluster').append(c)}
 const box=$('rows');box.replaceChildren();if(selection>=0)return;try{const group=arr.slice(start,end),data=await Promise.all(group.map(raw));if(token!==readerToken)return;
 group.forEach((i,j)=>{
   const [type,id,body]=data[j],b=el('button',null,'entry'),t=threads[threadOf[i]];
   b.setAttribute('aria-pressed',i===selection);
   if(sampleMode()){
    b.append(el('span',D.platforms[P[i]]+' · '+rankText(i),'sourceRank'),
     el('strong',body.slice(0,115)),
     el('span',t?id+' · '+fmt(t[3].length)+' linked records':shortType(type)+' · '+id,'preview'));
   }else b.append(el('strong',D.platforms[P[i]]+' · '+shortType(type)+' · '+id),el('span',body.slice(0,175),'preview'));
   b.onclick=()=>pick(i,false);box.append(b)
  });box.scrollTop=0;
 }catch(e){if(token===readerToken)err(e)}
}
function pageTo(n){currentPage=Math.max(0,Math.min(Math.ceil(ids().length/PAGE)-1,n));list()}
$('prev').onclick=()=>pageTo(currentPage-1);$('next').onclick=()=>pageTo(currentPage+1);$('page').onchange=()=>pageTo(Math.trunc(Number($('page').value)||1)-1);
function backToList(){
 selection=-1;openTab('records');queue();
}
function recordCollection(container,label,items,isCurrent){
 if(!items.length)return;
 const details=el('details',null,'threadList'),rows=el('div'),nav=el('div',null,'navpage');
 details.append(el('summary',label+' ('+fmt(items.length)+')'),rows,nav);container.append(details);
 let start=0,version=0;
 async function render(){
  const v=++version,part=items.slice(start,start+5);
  try{
   const values=await Promise.all(part.map(raw));
   if(v!==version||!isCurrent())return;
   rows.replaceChildren();nav.replaceChildren();
   values.forEach(([type,id,body],j)=>{
    const i=part[j],button=el('button',null,'entry');
    button.append(el('strong',shortType(type)+' · '+id),el('span',body.slice(0,140),'preview'));
    button.onclick=()=>pick(i,false);rows.append(button)
   });
   if(items.length>5){
    const prev=el('button','Previous 5'),next=el('button','Next 5');
    prev.disabled=start===0;next.disabled=start+5>=items.length;
    prev.onclick=()=>{start-=5;render()};next.onclick=()=>{start+=5;render()};
    nav.append(prev,el('span',(start+1)+'–'+Math.min(start+5,items.length),'fine'),next)
   }
  }catch(e){if(isCurrent())err(e)}
 }
 details.ontoggle=()=>{if(details.open)render()};
}
async function drawThread(box,i,type,id,isCurrent){
 const area=el('section',null,'threadPane');box.append(area);
 area.append(el('h3','Source and conversation'));
 const thread=threads[threadOf[i]];
 if(!thread){
  area.append(el('p','No source group is available for this record.','fine'));
  return;
 }
 const [p,key,kind,members]=thread;
 const root=el('div',null,'threadRoot');
 root.append(el('strong',D.platforms[p]+' · '+kind+' '+key),el('small',fmt(members.length)+' records in this source group'));
 area.append(root);
 let branch=el('div',null,'threadBranch');area.append(branch);
 const parent=threadData.parents[i];
 if(parent!==undefined){
  let parentId=parent,excerpt='';
  if(typeof parent==='number'){
   const row=await raw(parent);if(!isCurrent())return;
   parentId=row[1];excerpt=row[2];
  }
  const middle=el(typeof parent==='number'?'button':'div',null,'threadParent');
  middle.append(el('strong',parentId===null?'Reply to an external comment':'Reply to comment · '+parentId),el('span',excerpt.slice(0,170)||'Parent outside this release.'));
  if(typeof parent==='number')middle.onclick=()=>pick(parent,false);
  branch.append(middle);const next=el('div',null,'threadBranch');branch.append(next);branch=next;
 }
 const selected=el('div',null,'threadSelected');
 selected.append(el('strong','Selected '+shortType(type).toLowerCase()),el('small',id,'metadata'));
 branch.append(selected);
 const others=members.filter(n=>n!==i),children=others.filter(n=>threadData.parents[n]===i);
 recordCollection(area,'Direct replies in Layer 3',children,isCurrent);
 recordCollection(area,'Other Layer 3 records on this source',others,isCurrent);
}
async function inspect(){
 const token=++recordToken,box=$('original'),i=selection,isCurrent=()=>token===recordToken;
 box.replaceChildren();box.hidden=i<0;$('browsePane').hidden=i>=0;if(i<0)return;
 const back=el('button','← Back to '+(sampleMode()?'ranked samples':'records'),'ghost');back.onclick=backToList;box.append(back);
 try{
  const [type,id,body,privateText]=await raw(i);if(!isCurrent())return;
  box.append(el('h3',D.platforms[P[i]]+' · '+shortType(type)+' · '+id));
  if(sampleMode()&&rankInfo.has(i))box.append(el('span',rankText(i),'sourceRank'));
  await drawThread(box,i,type,id,isCurrent);if(!isCurrent())return;
  box.append(el('strong',privateText?'Original text · local only':'Topic labels','metadata'),el('div',body,'raw'));
  for(const judgment of threadData.reviews[i]||[]){
   box.append(el('p','Reviewed comment · '+judgment.stance,'reviewTarget'))
  }
  for(let a=offset[i];a<offset[i+1];a++){
   if(!stance[a])continue;
   const j=point[a],k=topicsOf[j];box.append(el('p','T'+(k+1)+' · '+D.labels[j][1]+' · '+moods[stance[a]]+' · '+D.evidence[evidence[a]],'fine'))
  }
  box.append(el('p',ref[i]?'Original t-SNE position':'Estimated position · nearest reference texts','fine'));
  const controls=el('div',null,'row'),arr=ids(),pos=arr.indexOf(i);
  const before=el('button','Previous record','ghost'),after=el('button','Next record','ghost'),locate=el('button','Locate on map','ghost');
  before.disabled=pos<=0;after.disabled=pos<0||pos+1>=arr.length;
  before.onclick=()=>pick(arr[pos-1]);after.onclick=()=>pick(arr[pos+1]);
  locate.onclick=()=>{view.x=xy[2*i];view.y=xy[2*i+1];view.z=Math.max(6,view.z);constrain();queue();scene.scrollIntoView({block:'nearest'})};
  controls.append(before,after);if(masks[i])controls.append(locate);box.append(controls);
 }catch(e){if(isCurrent())err(e)}
}
function queue(){if(!frame)frame=requestAnimationFrame(draw)}
function constrain(){const v=.5/view.z;view.x=Math.max(v,Math.min(1-v,view.x));view.y=Math.max(v,Math.min(1-v,view.y))}
function zoom(f,ax=.5,ay=.5){const old=view.z;view.z=Math.max(1,Math.min(512,old*f));view.x+=(ax-.5)*(1/old-1/view.z);view.y+=(ay-.5)*(1/old-1/view.z);constrain();queue()}
function reset(){Object.assign(view,{x:.5,y:.5,z:1});queue()}
$('plus').onclick=()=>zoom(2);$('minus').onclick=()=>zoom(.5);$('reset').onclick=reset;$('labels').onchange=queue;$('showPins').onchange=queue;
function pin(x,y,r,mask){
 ctx.beginPath();ctx.moveTo(x,y);ctx.bezierCurveTo(x-r*.85,y-r*.85,x-r*.6,y-r*1.55,x,y-r*1.55);ctx.bezierCurveTo(x+r*.6,y-r*1.55,x+r*.85,y-r*.85,x,y);ctx.closePath();
 if(!mask)return;
 if(!(mask&(mask-1))){ctx.fillStyle=colors[mask===1?0:mask===2?1:2];ctx.fill();return}
 ctx.save();ctx.clip();const used=colors.filter((_,k)=>mask&(1<<k));used.forEach((c,k)=>{ctx.fillStyle=c;ctx.fillRect(x-r+2*r*k/used.length,y-1.6*r,2*r/used.length+.1,1.7*r)});ctx.restore()
}
// Keep the original positions. The lookup grid only accelerates distance tests.
function overviewMarkers(visible,w,h,z,ox,oy,limit,covered){
 const gap=28, cols=Math.ceil(w/gap), buckets=new Map(), result=[];
 const order=visible.slice();let seed=14797;
 for(let j=order.length-1;j>0;j--){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  const k=Math.floor((seed/4294967296)*(j+1));
  [order[j],order[k]]=[order[k],order[j]];
 }
 const selPos=selection<0?-1:order.indexOf(selection);
 if(selPos>0)[order[0],order[selPos]]=[order[selPos],order[0]];
 for(const i of order){
  const x=(xy[2*i]*z+ox)*w,y=(xy[2*i+1]*z+oy)*h,c=Math.floor(x/gap),r=Math.floor(y/gap);
  if(covered.some(rect=>x>=rect.left-4&&x<=rect.right+4&&y>=rect.top-3&&y<=rect.bottom+7))continue;
  let clear=true;
  for(let dr=-1;clear&&dr<=1;dr++)for(let dc=-1;clear&&dc<=1;dc++){
   const col=c+dc;if(col<0||col>=cols)continue;
   const nearby=buckets.get((r+dr)*cols+col);
   if(nearby&&nearby.some(q=>(x-q.x)**2+(y-q.y)**2<gap*gap))clear=false;
  }
  if(!clear)continue;
  const marker={x,y,i},key=r*cols+c;
  result.push(marker);if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push(marker);if(result.length>=limit)break;
 }
 return result;
}
function draw(){
 frame=0;const w=cv.clientWidth,h=cv.clientHeight,dpr=Math.min(2,devicePixelRatio||1);if(!w||!h)return;
 if(cv.width!==Math.round(w*dpr)||cv.height!==Math.round(h*dpr)){cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr)}
 const z=view.z,ox=.5-view.x*z,oy=.5-view.y*z;ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
 if(bg.naturalWidth)ctx.drawImage(bg,ox*w,oy*h,z*w,z*h);
 positionLabels(w,h,z,ox,oy);
 const top=sampleMode(),markersEnabled=(top||sel.j>=0)&&$('showPins').checked;
 const limit=Math.min(120,40+Math.floor(20*Math.log2(z)));
 const visible=[];
 if(markersEnabled){
  for(const i of (top?sampleList():matches)){
   const x=(xy[2*i]*z+ox)*w,y=(xy[2*i+1]*z+oy)*h;
   if(masks[i]&&x>=0&&x<w&&y>=0&&y<h)visible.push(i);
  }
 }
 const region=cv.getBoundingClientRect();
 const covered=tags.filter(a=>!a.hidden).map(a=>{
  const r=a.getBoundingClientRect();
  return {left:r.left-region.left,right:r.right-region.left,top:r.top-region.top,bottom:r.bottom-region.top};
 });
 const markers=markersEnabled?overviewMarkers(visible,w,h,z,ox,oy,limit,covered):[];
 if(selection>=0&&masks[selection]&&!markers.some(m=>m.i===selection)){
  const x=(xy[2*selection]*z+ox)*w,y=(xy[2*selection+1]*z+oy)*h;
  if(x>=0&&x<w&&y>=0&&y<h)markers.push({i:selection,x,y})
 }
 bins={w,h,z,ox,oy,markers};
 for(const m of markers){
  pin(m.x,m.y,5,masks[m.i]);
  if(m.i===selection){ctx.beginPath();ctx.arc(m.x,m.y-3,8,0,2*Math.PI);ctx.strokeStyle='#183739';ctx.lineWidth=1.35;ctx.stroke()}
 }
 $('zoomval').textContent=Number(z.toFixed(1))+'×';
 $('mode').textContent=top?fmt(sampleList().length)+' ranked samples · '+fmt(markers.length)+' visible pins':sel.j<0?'Topic overview · choose a discussion point':!markersEnabled?'Comment pins hidden · '+fmt(matches.length)+' matching scored records':fmt(markers.length)+' pins shown · '+fmt(visible.length)+' in view · '+fmt(matches.length)+' matching scored records';
}
const shifts=[[0,0]];
for(let d=6;d<=210;d+=6){for(let dx=-d;dx<=d;dx+=6){shifts.push([dx,-d],[dx,d]);if(Math.abs(dx)<d)shifts.push([-d,dx],[d,dx])}}
shifts.sort((a,b)=>(a[0]*a[0]*1.8+a[1]*a[1])-(b[0]*b[0]*1.8+b[1]*b[1]));
function positionLabels(w,h,z,ox,oy){
 scene.classList.toggle('compact',w<780);
 const occupied=[];
 for(const [k,a] of tags.map((a,k)=>[k,a]).sort((a,b)=>M.anchors[a[0]][1]-M.anchors[b[0]][1])){
  const center=M.anchors[k],ax=(center[0]*z+ox)*w,ay=(center[1]*z+oy)*h;
  a.hidden=!$('labels').checked||z>1.6||ax<0||ax>w||ay<0||ay>h;if(a.hidden)continue;
  const hw=a.offsetWidth/2,hh=a.offsetHeight/2,cx=Math.min(w-hw-3,Math.max(hw+3,ax)),cy=Math.min(h-hh-3,Math.max(hh+3,ay));
  let x=cx,y=cy;
  for(const [dx,dy] of shifts){const u=cx+dx,v=cy+dy;if(u-hw<1||u+hw>w-1||v-hh<1||v+hh>h-1)continue;
   if(occupied.every(q=>Math.abs(u-q.x)>=hw+q.hw+3||Math.abs(v-q.y)>=hh+q.hh+3)){x=u;y=v;break}}
  occupied.push({x,y,hw,hh});a.style.left=x+'px';a.style.top=y+'px';
  if(Math.abs(x-ax)>hw||Math.abs(y-ay)>hh){ctx.strokeStyle='#667a79';ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(ax,ay);ctx.lineTo(x,y);ctx.stroke()}
 }
}
function act(x,y){
 const b=bins;if(!b)return;
 let nearest=52,chosen=null;
 for(const m of b.markers){const d=(m.x-x)**2+(m.y-y-3)**2;if(d<nearest){nearest=d;chosen=m}}
 if(chosen){pick(chosen.i);if(matchMedia('(max-width:960px)').matches)$('reader').scrollIntoView({block:'start'});return}
 const u=(x/b.w-b.ox)/b.z,v=(y/b.h-b.oy)/b.z;if(regMap&&u>=0&&v>=0&&u<1&&v<1){const key=regMap[(Math.floor(v*regImg.height)*regImg.width+Math.floor(u*regImg.width))*4]-1;if(key>=0)pickTopic(key)}
}
let drag=null;
cv.onpointerdown=e=>{cv.focus({preventScroll:true});cv.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,vx:view.x,vy:view.y,moved:false}};
cv.onpointermove=e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.moved=true;if(drag.moved){view.x=drag.vx-dx/cv.clientWidth/view.z;view.y=drag.vy-dy/cv.clientHeight/view.z;constrain();queue()}};
cv.onpointerup=e=>{if(!drag)return;const r=cv.getBoundingClientRect();if(!drag.moved)act(e.clientX-r.left,e.clientY-r.top);drag=null};cv.onpointercancel=()=>drag=null;
cv.addEventListener('wheel',e=>{e.preventDefault();const b=cv.getBoundingClientRect();zoom(e.deltaY<0?1.35:1/1.35,(e.clientX-b.left)/b.width,(e.clientY-b.top)/b.height)},{passive:false});
cv.onkeydown=e=>{if(['+','=','-','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();if(e.key==='-')zoom(.5);else if(e.key==='+'||e.key==='=')zoom(2);else{view.x+=.12/view.z*((e.key==='ArrowRight')-(e.key==='ArrowLeft'));view.y+=.12/view.z*((e.key==='ArrowDown')-(e.key==='ArrowUp'));constrain();queue()}}};
function readComparisonLink(){
 const h=new URLSearchParams(location.hash.slice(1)),n=Number(h.get('topic'));
 if(!Number.isInteger(n)||n<1||n>8)return;
 const slug=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
 const j=D.labels.findIndex(([t,label])=>t===n-1&&slug(label)===h.get('point'));
 change(-1,n-1,j);
}
new ResizeObserver(queue).observe(cv);
$('showPins').checked=true;
if(location.hash){refresh();readComparisonLink()}else refresh();
window.addEventListener('hashchange',readComparisonLink);

