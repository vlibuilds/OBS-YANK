"use strict";
const $=s=>document.getElementById(s),all=s=>Array.from(document.querySelectorAll(s));
const video=$('feed'),replay=$('replay'),modal=$('modal');
let state=null,user=false,sample=false,tab='live',sel='',chosen='',source=null,waiting=false,sessionNo=0,limit=30,focusTime=null,only=false,allNames='',mediaWatch=null;
const newEl=(t,cl,txt)=>{let e=document.createElement(t);if(cl)e.className=cl;if(txt!=null)e.textContent=txt;return e};
const utcTime=new Intl.DateTimeFormat('en-US',{timeZone:'UTC',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}),utcDate=new Intl.DateTimeFormat('en-US',{timeZone:'UTC',month:'short',day:'numeric',year:'numeric'}),utcExact=new Intl.DateTimeFormat('en-CA',{timeZone:'UTC',month:'2-digit',day:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
const wall=n=>utcTime.format(n*1000),date=n=>utcDate.format(n*1000);
function parts(n){let p=Object.fromEntries(utcExact.formatToParts(n*1000).map(a=>[a.type,a.value]));return {day:p.year+'-'+p.month+'-'+p.day,seconds:+p.hour*3600+(+p.minute)*60+Number(p.second)}}
const on=s=>s&&['recording','receiving'].includes(s.state);
const timeLen=t=>Math.floor(Math.round(t)/60)+':'+String(Math.round(t)%60).padStart(2,'0');
const position=t=>timeLen(Math.floor(t));
const name=id=>state?.stations.find(s=>s.id===id)?.label||id;
async function api(path,data){
 const r=await fetch('/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{cache:'no-store'});
 if(r.status===401&&path!=='login')signScreen();
 if(!r.ok)throw Error(String(r.status));return r.json()
}
let catalogue=[],revision=-1,fetching=false;
let speech={}, playing='', version=0, transcriptKey='', lookup=0;
function signScreen(){
 ++version; ++lookup; speech={}; playing=transcriptKey=$('phrase').value=$('voiceInfo').textContent='';
 $('day').value=$('when').value=$('stationSearch').value='';focusTime=null;limit=30;
 $('matches').dataset.key=''; $('matches').replaceChildren(); $('scriptLines').replaceChildren(); $('archives').hidden=false;
 catalogue=[];revision=-1;
 user=false;state=null;sel='';allNames='';stopLive();if(modal.open)modal.close();
 for(const id of ['stations','events','archives','recent','filterStation'])$(id).replaceChildren();
 $('main').hidden=true;$('gate').hidden=false;$('signout').hidden=true;document.querySelector('nav').hidden=true;
 $('codeField').hidden=sample;$('gateText').textContent=sample?'Practice with three fictional OBS feeds.':'Use the viewer code in your local terminal.';
 $('submit').textContent=sample?'Open demo':'Sign in';$('loginError').textContent=''
}
async function openUI(){
 user=true;$('main').hidden=false;$('gate').hidden=true;$('signout').hidden=false;document.querySelector('nav').hidden=false;
 $('code').value='';switchTo('live');await refresh()
}
async function boot(){
 try{
  const a=await api('session');sample=a.demo;
  $('mode').textContent=sample?'Demo':'Recording enabled';
  if(!a.signed&&!sample){signScreen();return}
  if(!a.signed)await api('login',{});
  await openUI()
 }catch{signScreen();$('loginError').textContent='Console unavailable. Check the local launcher.'}
}
$('auth').onsubmit=async e=>{e.preventDefault();try{await api('login',{code:$('code').value});await openUI()}catch(e){$('loginError').textContent=e.message==='429'?'Wait a minute before trying again.':'Check the access code and try again.'}};
$('signout').onclick=async()=>{try{await api('logout',{});signScreen()}catch{$('alert').hidden=false;$('alert').textContent='Unable to confirm sign-out. Close this browser session.'}};
const msg=text=>{$('cover').textContent=text;$('cover').hidden=!text};
function stopLive(){
 sessionNo++;chosen='';clearTimeout(mediaWatch);if(source){source.destroy();source=null}
 video.pause();video.removeAttribute('src');video.load();video.muted=true;soundState()
}
function soundState(){
 $('muted').textContent=video.muted?'Muted':'Audio on';$('audio').setAttribute('aria-label',video.muted?'Enable audio':'Mute');
 $('vol').setAttribute('d',video.muted?'M16 9l6 6m0-6-6 6':'M16 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14')
}
$('audio').onclick=()=>{video.muted=!video.muted;soundState();if(video.paused)video.play().catch(()=>{})};
$('expand').onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else $('surface').requestFullscreen?.().catch(()=>{})};
function setView(v){for(let b of all('[data-view]'))b.classList.toggle('sel',v===b.dataset.view);document.querySelector('.screen').className='screen'+(v==='both'?'':' half '+v)}
for(let b of all('[data-view]'))b.onclick=()=>setView(b.dataset.view);
$('retry').onclick=()=>{stopLive();renderLive()};
function stream(id){
 stopLive();chosen=id;const mark=sessionNo;
 const url='/live/'+id+'/index.m3u8';msg('Connecting to '+name(id)+'…');
 const play=()=>{if(mark===sessionNo)video.play().catch(()=>msg('Select the video to play.'))};
 if(window.Hls&&Hls.isSupported()){
  const h=source=new Hls({enableWorker:false,lowLatencyMode:false,maxBufferLength:12,backBufferLength:5,liveSyncDurationCount:3,liveMaxLatencyDurationCount:6});
  h.on(Hls.Events.ERROR,(_,e)=>{if(mark===sessionNo&&e.fatal){msg('Live view interrupted. Use reconnect.');h.destroy();source=null}});
  h.on(Hls.Events.MANIFEST_PARSED,play);h.loadSource(url);h.attachMedia(video)
 }else if(video.canPlayType('application/vnd.apple.mpegurl')){video.src=url;play()}
 else msg('Install the local HLS player from SETUP.md or use a browser with native HLS.')
}
video.onplaying=()=>{if(chosen){clearTimeout(mediaWatch);msg('')}};
video.onwaiting=()=>{clearTimeout(mediaWatch);let mark=sessionNo;mediaWatch=setTimeout(()=>{if(chosen&&sessionNo===mark&&video.readyState<3)msg('Buffering…')},2500)};
$('cover').onclick=()=>{if(chosen)video.play().catch(()=>{})};
function renderStations(){
 const q=$('stationSearch').value.trim().toLowerCase(),list=$('stations');
 const s=state.stations.filter(k=>(k.id+' '+k.label).toLowerCase().includes(q)&&(!only||on(k)));
 const key=JSON.stringify([s.map(k=>[k.id,k.label,k.state]),sel,state.ok]);
 if(list.dataset.key===key&&list.children.length)return;
 list.dataset.key=key;list.replaceChildren();
 for(const k of s){
  const b=newEl('button','station '+(state.ok?k.state:'offline')+(k.id===sel?' sel':''));
  const icon=newEl('span','ico');icon.innerHTML='<svg viewBox="0 0 24 24"><rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/></svg>';
  const label=newEl('span'),sub=newEl('span','label');sub.append(newEl('i'),document.createTextNode(state.ok?({recording:'Recording',receiving:'Receiving',offline:'Offline',stalled:'No recent data'})[k.state]:'Unknown'));
  label.append(newEl('b','',k.label),sub);b.append(icon,label,newEl('span','next','›'));
  b.setAttribute('aria-pressed',String(k.id===sel));b.onclick=()=>{if(sel!==k.id){sel=k.id;setView('both')}renderLive()};list.append(b)
 }
 if(!s.length)list.append(newEl('div','empty','No matching stations.'));
}
function renderLive(){
 if(!state||tab!=='live')return;
 const stations=state.stations;
 if(!sel&&stations.length)sel=(stations.find(on)||stations[0]).id;
 const s=stations.find(a=>a.id===sel);
 $('num').textContent=stations.length;
 $('summary').textContent=state.ok?stations.filter(on).length+' live   ·   '+stations.filter(k=>k.state==='recording').length+' recording on server   ·   '+stations.filter(k=>k.state==='offline').length+' offline':'Checking station status…';
 $('health').className=state.ok&&!state.warnings&&!state.error?'ok':'warn';$('health').lastElementChild.textContent=state.ok?'Server connected':'Server unavailable';
 $('countNote').textContent=sample?'Three simulated feeds and one offline station.':'A workstation appears live when OBS publishes its feed.';
 renderStations();if(!s)return;
 const live=state.ok&&on(s),files=state.segments.filter(f=>f.station===s.id);
 $('stationName').textContent=s.label;$('liveFlag').textContent=live?'LIVE':!state.ok?'UNKNOWN':s.state==='stalled'?'STALLED':'OFFLINE';$('liveFlag').classList.toggle('dim',!live);
 $('rate').textContent=live?s.rate.toFixed(2)+' Mbps':'—';$('capture').textContent=!state.ok?'Unknown':({recording:'Writing to disk',offline:'No feed',receiving:'Awaiting write',stalled:'Check feed'})[s.state];$('capture').className=state.ok&&s.state==='recording'?'green':'';
 $('write').textContent=s.lastWrite&&state.ok?wall(s.lastWrite):'—';$('clipped').textContent=state.counts[s.id];
 $('detail').textContent=live?(video.videoWidth&&sel===chosen?video.videoWidth+' × '+video.videoHeight+'   ·   ':'')+'OBS program':'';
 $('muted').hidden=!live;for(const id of ['audio','expand','retry'])$(id).disabled=!live;
 if(live){if(chosen!==sel)stream(sel)}
 else{if(chosen)stopLive();msg(!state.ok?'Status unavailable. Check the server.':s.state==='stalled'?'No recent data. Check the station feed.':'No stream from this station.')}
 renderFiles('recent',files.slice(0,2),live?'Waiting for the first '+state.seconds+'-second segment to close.':'No completed recordings for this station.')
}
$('only').onclick=()=>{only=!only;$('only').setAttribute('aria-pressed',String(only));renderStations()};
$('stationSearch').oninput=renderStations;
function replayInfo(f,at,match){
 const cue=match!==null?'   ·   Match at '+position(match)+' in this file · '+date(f.time+match)+' · '+wall(f.time+match)+' UTC':at?'   ·   Start at '+position(at):'';
 $('rInfo').textContent=timeLen(f.duration)+'   ·   '+(f.size/1e6).toFixed(1)+' MB'+cue
}
function watch(f,at=0,match=null){
 playing=f; transcriptKey=''; $('scriptLines').replaceChildren(); updateTranscript();
 stopLive();$('instructions').hidden=true;$('replayBox').hidden=false;
 $('mTitle').textContent=name(f.station)+' · '+date(f.time)+' · '+wall(f.time)+' UTC';
 replayInfo(f,at,match);
 $('dl').hidden=!state.canExport;
 if(state.canExport)$('dl').href='/download/'+f.id+'.mp4';else $('dl').removeAttribute('href');replay.src='/watch/'+f.id+'.mp4';
 replay.onloadedmetadata=()=>{if(at)replay.currentTime=Math.min(at,f.duration-.05);replay.play().catch(()=>{})};
 modal.showModal()
}
$('close').onclick=()=>modal.close();
modal.onclose=()=>{playing="";replay.pause();replay.onloadedmetadata=null;replay.removeAttribute('src');replay.load();if(user&&tab==='live')renderLive()};
$('setup').onclick=()=>{
 $('mTitle').textContent='Connect a workstation';$('instructions').hidden=false;$('replayBox').hidden=true;
 $('tip').textContent=sample?'This demo uses generated signals. To test a local OBS feed, stop the demo and run python yank.py --obs.':'Authorized tests only. Your local relay saves every feed you start. Keep your terminal private.';modal.showModal()
};
function renderFiles(id,files,empty){
 let wrap=$(id);const sig=JSON.stringify([files.map(e=>[e.id,speech[e.id]]),focusTime,empty]);
 if(wrap.dataset.sig===sig&&wrap.children.length)return;
 wrap.dataset.sig=sig;wrap.replaceChildren();
 if(!files.length){wrap.append(newEl('div','empty',empty));return}
 for(const f of files){
  const line=newEl('div','archive'),btn=newEl('button','','▶  Play');
  const at=id==='archives'&&focusTime!=null?seekOffset(f,focusTime):0;
  if(at>0)btn.textContent='▶  At '+timeLen(at);
  btn.onclick=()=>watch(f,Math.max(0,at));
  if(id==='archives')line.append(newEl('span','badge',name(f.station)));
  line.append(newEl('b','',date(f.time)+' · '+wall(f.time)+' UTC'),newEl('small','',timeLen(f.duration)+(speech[f.id]?' · VLIP '+speech[f.id]:'')),newEl('small','push',(f.size/1e6).toFixed(1)+' MB'),btn);
  wrap.append(line)
 }
}
function seekOffset(f,t){
 // Find the next occurrence of this UTC time, including a midnight crossing.
 const p=parts(f.time),diff=(t-p.seconds+86400)%86400;
 return diff<f.duration?diff:-1
}
async function archives(){
 if(!state||!user||tab!=='recordings'||fetching)return;
 const epoch=version;
 fetching=true;
 try{
  const result=await api('vlip').catch(()=>({}));
  if(epoch!==version||!user||!state)return;
  speech=result;
  if(state.revision!==revision){
   const batch=await api('catalog?after='+Math.max(0,revision));
   if(!user||epoch!==version)return;
   catalogue=(batch.reset?batch.rows:catalogue.concat(batch.rows)).sort((a,b)=>b.time-a.time);
   revision=batch.revision
  }
 }catch{
  $('found').textContent='Could not load the recordings. Retrying…';return
 }finally{fetching=false}
 if(tab!=='recordings')return;
 let list=catalogue.slice();const which=$('filterStation').value,dateWanted=$('day').value;
 if(which)list=list.filter(f=>f.station===which);
 if(focusTime!==null)list=list.filter(f=>{
  const delta=seekOffset(f,focusTime);return delta>=0&&(!dateWanted||parts(f.time+delta).day===dateWanted)
 });
 else if(dateWanted)list=list.filter(f=>parts(f.time).day===dateWanted||parts(f.time+f.duration-.1).day===dateWanted);
 searchLines(list,dateWanted);
 $('found').textContent=list.length+' completed segment'+(list.length===1?'':'s')+(focusTime!=null?' covering the selected time. Confirm the date and playback.':'');
 renderFiles('archives',list.slice(0,limit),'No saved segment covers this selection. Check the date and allow the current segment to finish.');
 $('more').hidden=!!$('phrase').value.trim()||list.length<=limit
}
function applyTime(){
 const v=$('when').value;focusTime=v?v.split(':').reduce((s,k)=>s*60+Number(k),0)*(v.split(':').length===2?60:1):null;
 ++lookup;limit=30;archives()
}
$('find').onclick=applyTime;$('filterStation').onchange=applyTime;$('day').onchange=applyTime;$('when').onchange=applyTime;
$('when').onkeydown=e=>{if(e.key==='Enter')applyTime()};
$('browse').onclick=()=>{$('phrase').value='';applyTime()};
$('clear').onclick=()=>{$('phrase').value='';$('filterStation').value=$('day').value=$('when').value='';applyTime()};
$('more').onclick=()=>{limit+=30;archives()};
$('see').onclick=()=>{$('filterStation').value=sel;$('phrase').value=$('day').value=$('when').value='';focusTime=null;limit=30;switchTo('recordings')};
$('goLive').onclick=()=>switchTo('live');
function events(){
 $('events').replaceChildren();
 for(const e of state.events){
  let row=newEl('div','archive');row.append(newEl('small','',date(e.at)+' · '+wall(e.at)),newEl('b','',e.what),newEl('span','',e.station?name(e.station):''),newEl('small','push',e.who));$('events').append(row)
 }
}
function capacity(){
 const a=['n','b','hours','days','v','over'].map(k=>$(k)),[n,b,h,d,v,o]=a.map(e=>Number(e.value)),pane=$('cost');pane.replaceChildren();
 if(a.some(e=>e.value===''||!e.validity.valid)){pane.textContent='Enter valid numbers in each field.';return}
 // Decimal units: 1 Mbps for one hour is 0.45 GB.
 const scale=1+o/100,lan=n*b,remote=v*b,cloud=n*b;
 const digits=v=>Number(v.toFixed(2)).toLocaleString('en-US');
 for(let [l,num,cl] of [['Selected feeds',remote,'private'],['All feeds',cloud,'']]){
  let row=newEl('div','barlabel'),meter=newEl('div','meter '+cl),bar=newEl('div');
  row.append(newEl('span','',l),newEl('b','',digits(num)+' Mbps'));
  bar.style.width=100*num/Math.max(remote,cloud)+'%';meter.append(bar);pane.append(row,meter)
 }
 let s=newEl('div','stat');
 for(const note of ['Total input  ·  '+digits(lan)+' Mbps','Upload target with '+o+'% spare  ·  '+digits(scale*remote)+' vs '+digits(scale*cloud)+' Mbps','Stored per day  ·  '+digits(lan*h*.45)+' GB','Disk for '+d+' days with reserve  ·  '+digits(lan*h*.45*d*scale/1000)+' TB'])s.append(newEl('div','',note));
 pane.append(s)
}
for(let e of document.querySelectorAll('.inputs input'))e.oninput=capacity;
$('measured').onclick=()=>{$('b').value='2';capacity()};
$('how').onclick=()=>$('setup').click();
$('calc').onclick=()=>switchTo('planning');
function settings(){
 const r=state;
 $('cfgstations').textContent=r.stations.length+(r.demo?' · simulated':'');
 $('cfgip').textContent=r.localOnly?'This computer only':'Private network interface';
 $('cfgport').textContent='RTMP · TCP '+r.ingestPort;
 $('cfgtime').textContent=r.seconds%60?r.seconds+' seconds':r.seconds/60+' minutes';
 $('cfgpolicy').textContent=r.demo?'Temporary · 8-minute history':'Manual retention';
 $('cfgsummary').textContent=r.demo?'Sample files clear when the demo closes normally. Saved downloads remain.':'Check free space and verify completed files. Remove expired recordings from this computer manually.';
 $('cfglocal').textContent='127.0.0.1 · TCP '+r.webPort;
 $('cfgviewer').textContent='Off';
 $('cfgsave').textContent=r.canExport?'Enabled locally':'Disabled remotely';
 $('cfglabel').textContent=r.demo?'Demo mode':'Recording enabled';
 $('cfgmessage').textContent=r.demo?'Generated color patterns only. See SETUP.md for the optional OBS test.':'The local archive remains after you stop. Stop streaming in OBS before shutting down YANK.';
}
function switchTo(t){
 tab=t;all('[data-panel]').forEach(e=>e.hidden=e.id!==t);all('[data-tab]').forEach(e=>e.classList.toggle('sel',e.dataset.tab===t));
 if(tab!=='live')stopLive();
 if(t==='planning')capacity();
 if(state){if(t==='settings')settings();if(t==='live')renderLive();if(t==='recordings')archives();if(t==='access')events()}
}
all('[data-tab]').forEach(e=>e.onclick=()=>switchTo(e.dataset.tab));
async function refresh(){
 if(waiting||!user)return;waiting=true;
 try{
  const r=await api('status');if(!user)return;state=r;
  const warn=!r.ok?'Relay unavailable. Live status cannot be confirmed.':r.error|| (r.warnings?'Some segments need review in Incoming.':'');
  $('alert').hidden=!warn;$('alert').textContent=warn;
  $('foot').textContent=sample?'Demo only · Simulated station video · Temporary recordings':'OBS mode · Published feeds are saved locally until removed';
  $('space').textContent=r.free+' GB free on server';
  let ns=JSON.stringify(r.stations.map(s=>s.id));
  if(allNames!==ns){allNames=ns;$('filterStation').replaceChildren(new Option('All stations',''));for(let s of r.stations)$('filterStation').append(new Option(s.label,s.id))}
  if(playing)updateTranscript();if(tab==='settings')settings();if(tab==='live'&&!modal.open)renderLive();if(tab==='recordings')archives();if(tab==='access')events()
 }catch{if(user){$('alert').hidden=false;$('alert').textContent='Lost connection to the console. Status unavailable.';if(state){state.ok=false;if(tab==='live')renderLive()}}}
 finally{waiting=false}
}
init();
function init(){boot();setInterval(refresh,3000)}


async function updateTranscript(){
 const file=playing, box=$('scriptLines');
 if(!file||transcriptKey===file.id)return;
 const ref=file.id;
 try{
  const {status,lines}=await api('transcript/'+ref);
  if(file!==playing||!user)return;
  const label=sample?'Silent practice feed':'VLIP · '+status+(lines.length?' · Select a line to start up to two seconds earlier. Check the original audio.':'');
  box.replaceChildren(newEl('small','',label));
  if(['Ready','Failed','Disabled','No audio track','No speech detected'].includes(status))transcriptKey=ref;
  for(const [at,line] of lines){
   const b=newEl('button','phrase',position(at)+' · '+line);
   b.onclick=()=>{replayInfo(file,0,at);replay.currentTime=Math.max(0,at-2);replay.play().catch(()=>{})};
   box.append(b)
  }
 }catch{if(file===playing)box.textContent='Transcript unavailable. Replay is still available.'}
}
async function searchLines(files,day){
 const term=$('phrase').value.trim(), seq=++lookup, box=$('matches'), note=$('voiceInfo');
 $('archives').hidden=!!term;
 $('browse').hidden=!term;
 const ready=files.filter(f=>speech[f.id]==='Ready').length;
 const summary=sample?'These practice feeds are silent. Use the time filters or try the fictional transcripts in index.html.':
  files.length&&files.every(f=>speech[f.id]==='Disabled')?'VLIP is off. See SETUP.md to enable local transcription.':
  ready+' of '+files.length+' selected recordings have searchable speech.';
 if(!term){box.dataset.key="";box.replaceChildren();note.textContent=summary;return}
 try{
  const hits=await api('search',{term});
  if(seq!==lookup||!user||term!==$('phrase').value.trim())return;
  const rows=[];
  for(const f of files)for(const [at,line] of hits[f.id]||[]){
   if(day&&parts(f.time+at).day!==day)continue;
   const b=newEl('button','phrase',name(f.station)+' · '+date(f.time+at)+' · '+wall(f.time+at)+' UTC — '+line);
   b.onclick=()=>watch(f,Math.max(0,at-2),at); rows.push(b)
  }
  if(box.dataset.key!==JSON.stringify([term,rows.map(b=>b.textContent)]))box.replaceChildren(...rows);
  box.dataset.key=JSON.stringify([term,rows.map(b=>b.textContent)]);
  note.textContent=rows.length+(rows.length===1?' match. ':' matches. ')+summary+(rows.length?' Verify the original audio.':'')
 }catch{if(seq===lookup){box.dataset.key='';box.replaceChildren();note.textContent='Search unavailable. Clear the phrase to browse recordings.'}}
}
let typing;
$('phrase').oninput=()=>{++lookup;$("matches").dataset.key="";clearTimeout(typing);$('matches').replaceChildren();typing=setTimeout(archives,220)};
