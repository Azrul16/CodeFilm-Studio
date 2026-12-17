import {bundle} from '@remotion/bundler';
import {selectComposition,renderMedia,renderStill,makeCancelSignal,openBrowser} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
import {validateStoryboard} from './validate.mjs';
const root=path.resolve(import.meta.dirname,'../..');
const [requestFile]=process.argv.slice(2);
const request=JSON.parse(fs.readFileSync(requestFile,'utf8').replace(/^\uFEFF/,''));
validateStoryboard(request.storyboard);
const config=JSON.parse(fs.readFileSync(path.join(root,'.runtime/chromium/browser.json'),'utf8'));
const browserExecutable=path.join(root,'.runtime/chromium',config.executable);
const emit=(event)=>console.log(JSON.stringify(event));
const {cancelSignal,cancel}=makeCancelSignal();
const check=setInterval(()=>{if(request.cancel_file&&fs.existsSync(request.cancel_file))cancel()},250);
let browser;
try{
 const serveUrl=await bundle({entryPoint:path.join(root,'renderer/src/index.ts'),publicDir:path.join(root,'renderer/public'),outDir:path.join(root,'renderer/.bundle'),onProgress:(p)=>emit({stage:'bundle',percent:p})});
 const compId={youtube:'YouTube',facebook:'Facebook',square:'Square',ultrawide:'Ultrawide'}[request.orientation]??'YouTube';
 const inputProps={storyboard:request.storyboard,portrait:request.orientation==='facebook',safeBottom:request.safe_bottom??.18,captionsEnabled:request.captions!==false,preflight:Boolean(request.frames||request.still),cameraIntensity:request.camera_intensity??1,qualityPreset:request.quality_preset??'standard',brollMotion:Boolean(request.broll_motion)};
 const composition=await selectComposition({serveUrl,id:compId,inputProps,browserExecutable});
 composition.durationInFrames=request.storyboard.duration_frames;composition.fps=request.storyboard.fps;
 browser=await openBrowser('chrome',{browserExecutable,chromiumOptions:{gl:'angle'},logLevel:'error'});
 const layoutErrors=[];
 const common={serveUrl,composition,inputProps,browserExecutable,puppeteerInstance:browser,logLevel:'error',timeoutInMilliseconds:120000,onBrowserLog:log=>{if(log.text.startsWith('TECHMOTION_LAYOUT ')){const report=JSON.parse(log.text.slice(18));if(report.errors.length)layoutErrors.push(report);emit({stage:'layout',...report})}}};
 const partial=request.output+'.partial.'+(request.still?'png':'mp4');
 if(request.segments){for(const item of request.segments){const part=item.output+'.partial.mp4';await renderStill({...common,inputProps:{...inputProps,preflight:true},output:item.output+'.preflight.png',frame:Math.min(item.end_frame-1,item.start_frame+35),imageFormat:'png',scale:.5,cancelSignal});await renderMedia({...common,outputLocation:part,frameRange:[item.start_frame,item.end_frame-1],codec:'h264',pixelFormat:'yuv420p',crf:19,concurrency:1,scale:request.scale??1,muted:true,cancelSignal,onProgress:p=>emit({stage:'frames',rendered:p.renderedFrames,total:item.end_frame-item.start_frame,percent:p.progress*100})});if(layoutErrors.length)throw new Error('Layout overflow: '+JSON.stringify(layoutErrors));fs.renameSync(part,item.output);emit({stage:'segment_complete',output:item.output})}}
 else if(request.frames){for(const item of request.frames){await renderStill({...common,output:item.output,frame:item.frame,imageFormat:'png',scale:request.scale??1,cancelSignal});emit({stage:'preview_frame',frame:item.frame,output:item.output})}emit({stage:'complete'});}
 else if(request.still){await renderStill({...common,output:partial,frame:Math.min(composition.durationInFrames-1,request.frame??30),imageFormat:'png',scale:request.scale??1,cancelSignal})}
 else {await renderMedia({...common,outputLocation:partial,codec:'h264',pixelFormat:'yuv420p',crf:19,concurrency:1,scale:request.scale??1,muted:true,cancelSignal,onProgress:p=>emit({stage:'frames',rendered:p.renderedFrames,encoded:p.encodedFrames,total:composition.durationInFrames,percent:p.progress*100})})}
 if(layoutErrors.length)throw new Error('Layout overflow: '+JSON.stringify(layoutErrors));
 if(!request.frames&&!request.segments){fs.renameSync(partial,request.output);emit({stage:'complete',output:request.output});}
}catch(error){console.error(error.stack??String(error));process.exitCode=1}finally{clearInterval(check);if(browser)await browser.close({silent:true})}
