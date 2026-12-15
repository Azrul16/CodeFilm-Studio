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
 await page('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 if(await evaluate('document.documentElement.scrollWidth > innerWidth+1'))throw new Error('Mobile horizontal overflow');
 const mobile=await page('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(root,'output/review/mobile.png'),Buffer.from(mobile.data,'base64'));
 const completed=process.argv[2]||await evaluate("fetch('/api/v1/projects').then(r=>r.json()).then(ps=>ps.find(p=>p.job?.state==='completed'&&!p.name.startsWith('Install model:'))?.id)");
 let playback=null;
 if(completed){
  await evaluate(`detail(${JSON.stringify(completed)})`);
  if(process.argv[2]){
   const layers=await evaluate("({tracks:document.querySelectorAll('.edit-track').length,credits:document.querySelectorAll('#image-credits a').length,overflow:document.documentElement.scrollWidth>innerWidth+1})");
   if(layers.tracks!==8||!layers.credits||layers.overflow)throw new Error('Evidence timeline UI failed: '+JSON.stringify(layers));
  }
  for(let i=0;i<50;i++){if(await evaluate("document.querySelector('#artifacts video')?.readyState>=2"))break;await new Promise(r=>setTimeout(r,200))}
  await evaluate("document.querySelector('#artifacts video').play()");await new Promise(r=>setTimeout(r,700));
  playback=await evaluate("document.querySelector('#artifacts video').currentTime>0");
  await evaluate("document.querySelector('#artifacts video').pause()");
  if(!playback)throw new Error('Exported video failed browser playback');
 }
 if(errors.length)throw new Error(JSON.stringify(errors));
 console.log(JSON.stringify({passed:true,state,mobile_overflow:false,export_playback:playback,page_errors:errors}));
}finally{await send('Browser.close').catch(()=>{});socket.close();if(child.exitCode===null)child.kill()}
