import {spawn} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'../..');
const dir=path.join(root,'temp/browser-review');fs.mkdirSync(dir,{recursive:true});
const config=JSON.parse(fs.readFileSync(path.join(root,'.runtime/chromium/browser.json'),'utf8'));
const child=spawn(path.join(root,'.runtime/chromium',config.executable),['--headless','--disable-gpu','--remote-debugging-port=0',`--user-data-dir=${dir}`],{windowsHide:true});
const endpoint=await new Promise((resolve,reject)=>{let output='';child.stderr.on('data',d=>{output+=d;const match=output.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(match)resolve(match[1])});child.on('error',reject)});
const socket=new WebSocket(endpoint);await new Promise(r=>socket.addEventListener('open',r,{once:true}));
let serial=0;const pending=new Map();const errors=[];
socket.addEventListener('message',event=>{const data=JSON.parse(event.data);if(data.id){const p=pending.get(data.id);pending.delete(data.id);if(data.error)p.reject(new Error(JSON.stringify(data.error)));else p.resolve(data.result)}if(data.method==='Runtime.exceptionThrown')errors.push(data.params.exceptionDetails.text)});
function send(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++serial;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}))})}
try{
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
 const page=(method,params)=>send(method,params,sessionId);
 await page('Runtime.enable');await page('Page.enable');
 await page('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
 await page('Page.navigate',{url:'http://127.0.0.1:8000'});
 const evaluate=async expression=>{const result=await page('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true});if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails));return result.result.value};
 for(let i=0;i<50;i++){if(await evaluate("document.querySelector('#connection')?.textContent.includes('connected')"))break;await new Promise(r=>setTimeout(r,200))}
 const desktop=await page('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.mkdirSync(path.join(root,'output/review'),{recursive:true});fs.writeFileSync(path.join(root,'output/review/desktop.png'),Buffer.from(desktop.data,'base64'));
 const state=await evaluate("({title:document.title,connected:document.querySelector('#connection').textContent,projects:document.querySelectorAll('.project-card').length})");
 if(!state.connected.includes('connected'))throw new Error('UI failed to connect');
 const rendererControl=await evaluate("({engine:settings().render_engine,choices:document.querySelector('#render_engine')?.options.length,themes:document.querySelector('#theme')?.options.length,presets:document.querySelector('#quality_preset')?.options.length})");
 if(!['remotion','hyperframes'].includes(rendererControl.engine)||rendererControl.choices!==2||rendererControl.themes!==6||rendererControl.presets!==4)throw new Error('Production settings controls invalid: '+JSON.stringify(rendererControl));
 await page('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 if(await evaluate('document.documentElement.scrollWidth > innerWidth+1'))throw new Error('Mobile horizontal overflow');
 const mobile=await page('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(root,'output/review/mobile.png'),Buffer.from(mobile.data,'base64'));
 const savedCount=await evaluate("fetch('/api/v1/saved').then(r=>r.json()).then(rows=>rows.reduce((n,row)=>n+row.files.filter(f=>f.endsWith('.mp4')).length,0))");
 for(let retry=0;retry<30;retry++){if(await evaluate("document.querySelectorAll('#saved-videos video').length")==savedCount)break;await new Promise(r=>setTimeout(r,100))}
 if(await evaluate("document.querySelectorAll('#saved-videos video').length")!==savedCount)throw new Error('Saved video library failed to load');
 for(let index=0;index<savedCount;index++){
  const played=await evaluate(`(async()=>{const v=document.querySelectorAll('#saved-videos video')[${index}];v.muted=true;await v.play();for(let n=0;n<30&&v.currentTime<.1;n++)await new Promise(r=>setTimeout(r,100));v.pause();return v.currentTime>=.1&&!v.error})()`);
  if(!played)throw new Error('Saved video '+index+' failed playback after restart');
 }
 console.log(JSON.stringify({saved_videos_checked:savedCount}));
 const completed=process.argv[2]||await evaluate("fetch('/api/v1/projects').then(r=>r.json()).then(ps=>ps.find(p=>p.job?.state==='completed'&&!p.name.startsWith('Install model:'))?.id)");
 let playback=null;
 if(completed){
  await evaluate(`detail(${JSON.stringify(completed)})`);
  if(process.argv[2]){
   const layers=await evaluate("({tracks:document.querySelectorAll('.edit-track').length,credits:document.querySelectorAll('#image-credits a').length,graphics:document.querySelector('#scene-cards select')?.options.length,claims:document.querySelectorAll('.review-claim').length,overflow:document.documentElement.scrollWidth>innerWidth+1})");
   if(layers.tracks!==8||!layers.credits||!layers.claims||layers.graphics!==100||layers.overflow)throw new Error('Evidence timeline UI failed: '+JSON.stringify(layers));
   const audio=await evaluate("({players:document.querySelectorAll('#artifacts audio').length,podcast:document.querySelector('#voice_profile')?.value,music:document.querySelector('#music')?.checked})");
   if(audio.players<6||audio.podcast!=='podcast'||!audio.music)throw new Error('Enhanced audio UI failed: '+JSON.stringify(audio));
   for(let index=0;index<audio.players;index++){
    const played=await evaluate(`(async()=>{const a=document.querySelectorAll('#artifacts audio')[${index}];a.muted=true;await a.play();for(let n=0;n<30&&a.currentTime<.1;n++)await new Promise(r=>setTimeout(r,100));a.pause();return a.currentTime>=.1&&!a.error})()`);
    if(!played)throw new Error('Audio comparison player '+index+' failed playback');
   }
   console.log(JSON.stringify({audio_players_checked:audio.players}));
  }
  const count=await evaluate("document.querySelectorAll('#artifacts video').length");
  if(!count)throw new Error('No completed videos available');
  for(let index=0;index<count;index++){
   const selector=`document.querySelectorAll('#artifacts video')[${index}]`;
   await evaluate(selector+'.play()');
   playback=false;
   for(let i=0;i<40;i++){playback=await evaluate(selector+'.currentTime>.2');if(playback)break;await new Promise(r=>setTimeout(r,200))}
   if(!playback)console.error(await evaluate(`(()=>{const v=${selector};return {index:${index},time:v.currentTime,ready:v.readyState,network:v.networkState,paused:v.paused,error:v.error?.message,buffered:v.buffered.length?v.buffered.end(v.buffered.length-1):0}})()`));
   await evaluate(selector+'.pause()');
   if(!playback)throw new Error('Exported video '+index+' failed browser playback');
  }
  console.log(JSON.stringify({videos_checked:count}));
 }
 if(errors.length)throw new Error(JSON.stringify(errors));
 console.log(JSON.stringify({passed:true,state,mobile_overflow:false,export_playback:playback,page_errors:errors}));
}finally{await send('Browser.close').catch(()=>{});socket.close();if(child.exitCode===null)child.kill()}
