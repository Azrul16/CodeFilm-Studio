import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire('D:/obs video/Evolution of app development/film_project/package.json'),puppeteer=require('puppeteer-core');
const folder='outputs/cinematic-revision-analysis',info=JSON.parse(fs.readFileSync(folder+'/session.json','utf8'));
const browser=await puppeteer.launch({executablePath:process.env.USERPROFILE+'/.cache/hyperframes/chrome/chrome-headless-shell/win64-158.0.8127.107/chrome-headless-shell-win64/chrome-headless-shell.exe',headless:true,args:['--no-sandbox']});
try{
 const page=await browser.newPage();await page.setViewport({width:1440,height:1000});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(`http://127.0.0.1:${info.port}/#${info.token}`,{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>document.querySelector('#jobStatus').textContent==='ready'&&document.querySelector('#video').readyState>=2,{timeout:30000});
 for(const t of [41.3,42.6,157,170,225]){
  await page.evaluate(t=>{const v=document.querySelector('#video');v.currentTime=t;},t);
  await page.waitForFunction(t=>{const v=document.querySelector('#video');return !v.seeking&&Math.abs(v.currentTime-t)<.1;},{timeout:10000},t);
  await page.screenshot({path:`${folder}/playback-${t}.png`,fullPage:true});
 }
 await page.setViewport({width:390,height:844});if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('Mobile overflow');
 await page.screenshot({path:folder+'/playback-mobile.png',fullPage:true});
 const r=JSON.parse(fs.readFileSync(folder+'/browser-result.json','utf8'));r.playbackLoaded=true;r.seekChecks=[41.3,42.6,157,170,225];r.browserErrors=errors;if(errors.length)throw Error(errors.join(';'));
 fs.writeFileSync(folder+'/browser-result.json',JSON.stringify(r,null,2));console.log(JSON.stringify(r));
}finally{await browser.close();}
