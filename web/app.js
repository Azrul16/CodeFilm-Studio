const $ = id => document.getElementById(id);
const token = location.hash.slice(1) || sessionStorage.getItem('codefilm-session') || '';
sessionStorage.setItem('codefilm-session', token);
let active = null, busy = false, logCount = 0, connected = true;
async function api(route, data) {
 const response = await fetch('/api/' + route, {method:data === undefined?'GET':'POST', headers:{Authorization:'Bearer '+token,...(data===undefined?{}:{'Content-Type':'application/json'})},body:data===undefined?undefined:JSON.stringify(data)});
 const result = await response.json();if(!response.ok)throw new Error(result.error || 'The local operation failed.');return result;
}
function notice(message){$('notice').textContent=message;$('notice').hidden=!message;}
function media(id,file){return '/media/'+id+'/'+file+'?token='+encodeURIComponent(token);}
function updateSize(){let [w,h]=$('resolution').value==='1080p'?[1920,1080]:[2560,1440];if($('orientation').value==='portrait')[w,h]=[h,w];$('sizeSummary').textContent=w+' x '+h+' · '+$('orientation').value+' · 30 FPS';}
function setBusy(value){busy=value;$('render').disabled=value;$('sample').disabled=value;$('cancel').disabled=!value;$('save').disabled=value||!active||active.status!=='ready';}
function appendEvents(job){
 if(job.events.length<logCount)logCount=0;
 const box=$('logs'),sticky=box.scrollTop+box.clientHeight>=box.scrollHeight-35;if(!logCount)box.replaceChildren();
 for(const event of job.events.slice(logCount)){
  if(event.event==='progress')continue;
  const line=document.createElement('div');if(event.event==='error')line.className='error';
  const clock=document.createElement('span');clock.className='time';clock.textContent=event.time;
  const text=document.createElement('span');text.textContent=event.message||(event.event==='start'?`${event.encoder} encoder · ${event.frames.toLocaleString()} frames`:event.event==='project'?`${event.width} x ${event.height} · 30 FPS · ${event.duration.toFixed(2)}s`:event.event==='validated'?'Project inputs validated.':event.event==='complete'?'Encoding complete. Starting technical review.':event.event==='review_complete'?`Technical review: ${event.passed?'checks passed':'issues found'}`:event.event);
  line.append(clock,text);box.append(line);
  for(const warning of event.warnings||[]){const p=document.createElement('div');p.textContent='Note: '+warning;box.append(p);}
 }
 logCount=job.events.length;if(sticky)box.scrollTop=box.scrollHeight;
}
function updateJob(job){
 if(active?.id!==job.id){logCount=0;$('video').hidden=true;$('emptyPreview').hidden=false;$('reviewResult').hidden=true;$('contact').hidden=true;}
 active=job;appendEvents(job);$('jobStatus').textContent=job.status;$('progressBar').style.width=Math.min(100,job.progress||0)+'%';
 $('progressText').textContent=job.status==='ready'?'Render and review complete':job.status==='rendering'?`Rendering ${(job.progress||0).toFixed(1)}%`:job.status[0].toUpperCase()+job.status.slice(1);
 const progress=job.events.findLast(e=>e.event==='progress');$('eta').textContent=job.status==='rendering'&&progress?.eta?`About ${Math.ceil(progress.eta/60)} min remaining`:'';
 setBusy(['preparing','plan_ready','rendering','reviewing'].includes(job.status));$('saveState').textContent=job.saved?'Saved: '+job.saved:job.status==='ready'?'Temporary preview · not saved':'No video saved';
 $('planPanel').hidden=job.status!=='plan_ready';
 if(job.status==='plan_ready' && $('planTable').dataset.job!==job.id){
  const table=document.createElement('table');table.style.cssText='width:100%;border-collapse:collapse;font-size:13px';
  for(const beat of job.plan?.beats||[]){const row=document.createElement('tr');for(const value of [`${beat.start.toFixed(2)}–${beat.end.toFixed(2)}s`,beat.narration,beat.visual,beat.text||'—',beat.camera]){const cell=document.createElement('td');cell.textContent=value;cell.style.cssText='padding:8px;border-bottom:1px solid #d9e2ed;min-width:130px;vertical-align:top';row.append(cell);}table.append(row);}
  $('planTable').replaceChildren(table);$('planTable').dataset.job=job.id;
 }
 $('approvePlan').disabled=job.status!=='plan_ready';
 if(job.status==='ready'){
  const url=media(job.id,'video.mp4');if($('video').getAttribute('src')!==url)$('video').src=url;
  $('video').hidden=false;$('emptyPreview').hidden=true;
  const review=job.review;$('reviewResult').replaceChildren();$('reviewResult').className=review.warnings.length||!review.passed?'warning':'';
  const title=document.createElement('strong');title.textContent=review.passed?'Technical checks passed':'Review found issues';$('reviewResult').append(title);
  const specs=document.createElement('p');specs.textContent=`${review.width} x ${review.height} · ${review.fps} FPS · ${review.duration.toFixed(2)}s · ${review.audio?'Audio present':'Audio missing'}`;$('reviewResult').append(specs);
  for(const note of [...review.errors,...review.warnings]){const p=document.createElement('p');p.textContent=note;$('reviewResult').append(p);}
  const scope=document.createElement('p');scope.textContent='Watch and listen before saving. Technical checks cannot judge storytelling or subtitle accuracy.';$('reviewResult').append(scope);$('reviewResult').hidden=false;
  const contact=media(job.id,'contact.jpg');if($('contact').getAttribute('src')!==contact)$('contact').src=contact;$('contact').hidden=false;
 }
}
async function start(sample){
 if(busy||!$('form').reportValidity())return;notice('');
 try{setBusy(true);const result=await api('start',{...Object.fromEntries(new FormData($('form'))),sample});const state=await api('state');updateJob(state.jobs.find(j=>j.id===result.id));}catch(error){notice(error.message);setBusy(false);}
}
async function poll(){
 try{const state=await api('state');if(!connected){connected=true;notice('');}const job=state.jobs.find(j=>j.id===active?.id)||state.jobs.at(-1);if(job)updateJob(job);}
 catch{connected=false;setBusy(false);$('save').disabled=true;notice('The local app has stopped. Unsaved previews are deleted when the console closes. Open CodeFilm Studio.exe to start again.');}
}
$('browseAudio').addEventListener('click',async()=>{const button=$('browseAudio');button.disabled=true;try{const result=await api('pick',{kind:'audio'});if(result.path)$('audio').value=result.path;}catch(e){notice(e.message);}finally{button.disabled=false;}});
$('form').addEventListener('submit',e=>{e.preventDefault();start(false);});$('sample').addEventListener('click',()=>start(true));
$('resolution').addEventListener('change',updateSize);$('orientation').addEventListener('change',updateSize);
$('loadScript').addEventListener('click',()=>$('scriptFile').click());$('scriptFile').addEventListener('change',async e=>{const file=e.target.files[0];if(file)$('script').value=await file.text();});
$('uploadAudio').addEventListener('click',()=>$('audioFile').click());$('audioFile').addEventListener('change',async e=>{
 const file=e.target.files[0];if(!file)return;
 try{$('uploadAudio').disabled=true;notice('Uploading into this temporary session...');const response=await fetch('/api/upload?name='+encodeURIComponent(file.name),{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/octet-stream'},body:file});const result=await response.json();if(!response.ok)throw new Error(result.error);$('audio').value=result.path;notice('');}catch(error){notice(error.message);}finally{$('uploadAudio').disabled=false;}
});
$('cancel').addEventListener('click',async()=>{if(active)try{await api('cancel',{id:active.id});}catch(e){notice(e.message);}});
$('approvePlan').addEventListener('click',async()=>{if(active?.status!=='plan_ready')return;$('approvePlan').disabled=true;try{await api('approve-plan',{id:active.id});}catch(e){notice(e.message);$('approvePlan').disabled=false;}});
$('save').addEventListener('click',async()=>{if(!active||active.status!=='ready')return;$('save').disabled=true;try{const result=await api('save',{id:active.id});if(result.path){active.saved=result.path;$('saveState').textContent='Saved: '+result.path;}}catch(e){notice(e.message);}finally{$('save').disabled=false;}});
$('contact').addEventListener('click',()=>{if(active)window.open(media(active.id,'contact.jpg'),'_blank','noopener');});
$('closeApp').addEventListener('click',async()=>{if(!confirm('Close CodeFilm Studio? Unsaved previews will be deleted. Saved videos and original files remain.'))return;try{await api('shutdown',{});}catch{}});
async function init(){
 updateSize();if(!token){notice('Open CodeFilm Studio.exe to start your local browser session.');return;}
 try{const state=await api('state');$('setupState').textContent=state.nodeReady&&state.ffmpegReady&&state.speechReady?'Local renderer ready':'Setup needs attention';if(!state.nodeReady||!state.ffmpegReady||!state.speechReady)notice('Check local setup: Node, FFmpeg, and the speech model/runtime are required.');const job=state.jobs.at(-1);if(job)updateJob(job);setInterval(poll,1000);}catch(e){notice(e.message);}
}
init();
