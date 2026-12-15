import {ensureBrowser} from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
const existing=path.resolve('../.runtime/chromium/browser.json');
if(fs.existsSync(existing)){
 const saved=JSON.parse(fs.readFileSync(existing,'utf8'));
 if(fs.existsSync(path.join(path.dirname(existing),saved.executable))){console.log('Project-local rendering browser already installed');process.exit(0)}
}
let previous=-1;
const browser = await ensureBrowser({chromeMode:'headless-shell', onBrowserDownload:()=>({version:null,onProgress:({percent})=>{const value=Math.floor(percent*10)*10;if(value!==previous){previous=value;console.log(`Browser ${value}%`)}}})});
if(browser.type==='no-browser')throw new Error('Browser download failed');
const target=path.resolve('../.runtime/chromium');
fs.mkdirSync(target,{recursive:true});
fs.cpSync(path.dirname(browser.path),target,{recursive:true});
fs.writeFileSync(path.join(target,'browser.json'),JSON.stringify({executable:path.basename(browser.path)}));
console.log(`Browser installed: ${target}`);
