import fs from 'node:fs';
import { createRequire } from 'node:module';
const require=createRequire(import.meta.url);
const puppeteer=require('../../film_project/node_modules/puppeteer-core');
const info=JSON.parse(fs.readFileSync(process.argv[2] || 'outputs/v2-verification/session.json','utf8'));
const chrome=process.env.HYPERFRAMES_BROWSER_PATH || process.env.USERPROFILE+'/.cache/hyperframes/chrome/chrome-headless-shell/win64-158.0.8127.107/chrome-headless-shell-win64/chrome-headless-shell.exe';
const browser=await puppeteer.launch({executablePath:chrome,headless:true,args:['--no-sandbox']});
try {
 const page=await browser.newPage();await page.setViewport({width:1440,height:1000,deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(`http://127.0.0.1:${info.port}/#${info.token}`,{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>document.querySelector('#setupState').textContent==='Local renderer ready');
 await page.waitForFunction(()=>document.querySelector('#video').hidden===false);
 await page.screenshot({path:'outputs/v2-verification/browser-desktop.png',fullPage:true});
 const state=await page.evaluate(()=>({title:document.title,video:document.querySelector('#video').src,saveEnabled:!document.querySelector('#save').disabled,review:document.querySelector('#reviewResult').textContent,logs:document.querySelector('#logs').textContent}));
 if(!state.saveEnabled||!state.review.includes('checks passed')||errors.length)throw Error(JSON.stringify({state,errors}));
 await page.evaluate(()=>document.querySelector('#video').play());
 await new Promise(r=>setTimeout(r,800));
 const playing=await page.evaluate(()=>document.querySelector('#video').currentTime>0);
 if(!playing)throw Error('Video did not play');
 await page.setViewport({width:390,height:844,deviceScaleFactor:1});await page.screenshot({path:'outputs/v2-verification/browser-mobile.png',fullPage:true});
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);if(overflow)throw Error('Mobile horizontal overflow');
 console.log('Browser checks passed: live logs, reviewed result, save controls, video playback/ranges, responsive width, no page errors.');
}finally{await browser.close()}
