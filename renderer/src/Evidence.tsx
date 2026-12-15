import {AbsoluteFill,Img,staticFile,useCurrentFrame,useVideoConfig,interpolate} from 'remotion';
import type {Scene} from './types';
import {Graphics} from './Graphics';
import {themes} from './themes';
export function EvidenceShot({scene,portrait,theme,safeBottom=.18}:{scene:Scene;portrait:boolean;theme:string;safeBottom?:number}){
 const frame=useCurrentFrame();const {fps}=useVideoConfig();const images=scene.evidence??[];
 const shot=Math.floor(frame/(fps*4));const image=images[shot%images.length];
 const local=frame%(fps*4);const palette=themes[theme]??themes['cinematic-tech'];
 const explain=frame/fps%10>=7;
 if(!image)return null;
 return <AbsoluteFill style={{background:palette.bg,color:palette.text}}>
  <AbsoluteFill style={{background:`radial-gradient(ellipse at 65% 30%,${palette.accent}18,transparent 70%)`}}/>
  <div style={{position:'absolute',inset:portrait?`7% 7% ${(safeBottom+.13)*100}%`:'7% 6% 17%',display:'flex',flexDirection:'column',gap:18}}>
   <div style={{fontSize:17,color:palette.accent,letterSpacing:4}}>DOCUMENTARY / SOURCE REFERENCE</div>
   <h1 style={{fontSize:portrait?40:42,lineHeight:1.15,margin:0}}>{scene.visual.props.title}</h1>
   <div style={{position:'relative',flex:1,minHeight:0,overflow:'hidden',borderRadius:18,border:`1px solid ${palette.muted}66`,background:'#f5f4ef'}}>
    <Img src={staticFile(image.asset)} style={{width:'100%',height:'100%',objectFit:'contain',opacity:interpolate(local,[0,8],[.35,1],{extrapolateRight:'clamp'}),scale:interpolate(local,[0,fps*4],[1,1.035]),translate:`${interpolate(local,[0,fps*4],[-3,3])}px 0`}}/>
    {explain&&<div style={{position:'absolute',inset:portrait?'28% 6% 5%':'10% 5% 10% 48%',background:`${palette.bg}f5`,borderRadius:14,padding:12}}><Graphics visual={scene.visual} portrait={portrait} theme={palette}/></div>}
   </div>
   {image.reference_excerpt&&<div style={{borderLeft:`3px solid ${palette.secondary}`,padding:'6px 16px',fontSize:portrait?20:19,color:palette.text,lineHeight:1.45}}>“{image.reference_excerpt}”</div>}
   <div style={{fontSize:portrait?16:15,color:palette.muted,lineHeight:1.4,overflowWrap:'anywhere'}}>
    <div>{image.reference_url?new URL(image.reference_url).hostname:image.source_title} · {image.source_title}</div>
    <div>Image: {image.author.slice(0,70)||'Wikimedia Commons contributor'} · {image.license}</div>
   </div>
  </div>
 </AbsoluteFill>
}
