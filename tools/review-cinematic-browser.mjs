import fs from 'node:fs';
import {createRequire} from 'node:module';
const require=createRequire('D:/obs video/Evolution of app development/film_project/package.json');
const puppeteer=require('puppeteer-core'),folder='outputs/cinematic-revision-analysis';
const info=JSON.parse(fs.readFileSync(folder+'/session.json','utf8'));
const browser=await puppeteer.launch({executablePath:process.env.USERPROFILE+'/.cache/hyperframes/chrome/chrome-headless-shell/win64-158.0.8127.107/chrome-headless-shell-win64/chrome-headless-shell.exe',headless:true,args:['--no-sandbox']});
try{
 const page=await browser.newPage();await page.setViewport({width:1440,height:1000});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(`http://127.0.0.1:${info.port}/#${info.token}`,{waitUntil:'networkidle0'});
 await page.waitForFunction(()=>['plan_ready','failed'].includes(document.querySelector('#jobStatus').textContent),{timeout:180000});
 if(await page.$eval('#jobStatus',e=>e.textContent)==='failed')throw Error(await page.$eval('#logs',e=>e.textContent));
 const rows=await page.$$eval('#planTable tr',els=>els.length);if(rows!==52)throw Error('Missing narrative beats: '+rows);
 const names=await page.$$eval('#form input:not([type=file]),#form textarea,#form select',els=>els.map(e=>e.name).sort());
 if(JSON.stringify(names)!==JSON.stringify(['audio','noiseReduction','orientation','resolution','script']))throw Error('Extra input settings');
 const id=JSON.parse(fs.readFileSync(folder+'/full-job.json','utf8')).id;
 if(fs.existsSync(info.session+'/'+id+'/video.mp4'))throw Error('Rendering started before plan review');
 await page.screenshot({path:folder+'/browser-plan.png',fullPage:true});
 await page.setViewport({width:390,height:844});if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('Mobile page overflow');
 await page.screenshot({path:folder+'/browser-plan-mobile.png',fullPage:true});await page.setViewport({width:1440,height:1000});
 await page.click('#approvePlan');
 const result={fiveInputs:names,planBeats:rows,planGatePassed:true,mobileOverflow:false,browserErrors:errors,playbackLoaded:false};
 fs.writeFileSync(folder+'/browser-result.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}finally{await browser.close();}
