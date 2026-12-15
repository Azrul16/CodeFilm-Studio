import React,{useEffect,useState} from 'react';
import {AbsoluteFill,Sequence,useCurrentFrame,useVideoConfig,interpolate,staticFile,delayRender,continueRender,cancelRender} from 'remotion';
import {loadFont} from '@remotion/fonts';
import {Graphics} from './Graphics';
import {EvidenceShot} from './Evidence';
import {Effects} from './Effects';
import {LayoutGuard} from './LayoutGuard';
import {captionAt} from './timeline';
import {themes,seeded} from './themes';
import type {VideoProps,Scene} from './types';
const clamped={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
function Shot({scene,portrait,theme,seed,safeBottom}:{scene:Scene;portrait:boolean;theme:string;seed:number;safeBottom:number}){
 const f=useCurrentFrame();const palette=themes[theme]??themes['cinematic-tech'];const duration=scene.end_frame-scene.start_frame;
 const enter=scene.transition==='cut'?1:Math.min(interpolate(f,[0,Math.min(10,duration/3)],[0,1],clamped),interpolate(f,[Math.max(1,duration-8),duration],[1,0],clamped));
 const scale=scene.camera==='static'?1:1+Math.min(.035,f/Math.max(1,duration)*.035);
 if(scene.evidence?.length)return <EvidenceShot scene={scene} portrait={portrait} theme={theme} safeBottom={safeBottom}/>;
 return <AbsoluteFill style={{color:palette.text,opacity:enter,scale,translate:scene.transition==='slide'?`${(1-enter)*50}px 0`:undefined,clipPath:scene.transition==='wipe'?`inset(0 ${(1-enter)*100}% 0 0)`:undefined}}>
 <AbsoluteFill style={{background:`radial-gradient(ellipse at ${20+seeded(seed,1)*60}% 35%, ${palette.accent}12, transparent 65%)`}}/>
 <div style={{position:'absolute',inset:portrait?`8% 7% ${(safeBottom+.14)*100}%`:'8% 7% 17%',display:'flex',flexDirection:portrait?'column':'row',alignItems:'center',gap:portrait?24:45}}>
 <div style={{width:portrait?'100%':'32%',flexShrink:0}}><div style={{fontFamily:'Mono',fontSize:portrait?21:18,letterSpacing:5,color:palette.accent,marginBottom:24}}>{scene.purpose.toUpperCase()} / {scene.id.slice(-3)}</div><h1 style={{fontSize:portrait?(scene.visual.props.title.length>65?40:53):(scene.visual.props.title.length>90?39:52),lineHeight:1.16,margin:0,overflowWrap:'anywhere'}}>{scene.visual.props.title}</h1>{scene.visual.props.note&&<p style={{color:palette.muted,fontSize:portrait?23:24,lineHeight:1.6}}>{scene.visual.props.note}</p>}<div style={{height:3,width:64,background:palette.secondary,marginTop:30}}/></div>
 <div style={{width:portrait?'100%':'65%',height:portrait?undefined:'100%',flex:1,minHeight:0,position:'relative'}}><Graphics visual={scene.visual} portrait={portrait} theme={palette}/>{scene.overlays.map((v,i)=><div key={i} style={{position:'absolute',width:'32%',height:'32%',right:0,top:i*34+'%'}}><Graphics visual={v} portrait={portrait} theme={palette}/></div>)}</div>
 </div></AbsoluteFill>
}
function Captions({storyboard,portrait,safeBottom}:VideoProps){const frame=useCurrentFrame();const {fps}=useVideoConfig();const t=frame/fps;const caption=captionAt(storyboard.captions,t*1000);if(!caption)return null;return <div data-caption style={{position:'absolute',bottom:`${portrait?safeBottom*100:6}%`,left:'8%',width:'84%',textAlign:'center',overflowWrap:'anywhere',fontSize:portrait?34:31,lineHeight:1.5}}><span style={{background:'#07101bea',color:'#f8fafc',padding:'10px 22px',borderRadius:12,boxDecorationBreak:'clone',WebkitBoxDecorationBreak:'clone'}}>{caption.words.length>0&&(caption.confidence??0)>=.7?caption.words.map((w,i)=><span key={i} style={{color:t>=w.start&&t<w.end?'#f5bb45':undefined}}>{w.text} </span>):caption.text}</span></div>}
export function Video(props:VideoProps){const {storyboard,portrait}=props;const [handle]=useState(()=>delayRender('Loading project-local fonts'));useEffect(()=>{Promise.all([loadFont({family:'Inter',url:staticFile('fonts/inter-latin-700-normal.ttf'),weight:'700'}),loadFont({family:'Bengali',url:staticFile('fonts/noto-sans-bengali.ttf')}),loadFont({family:'Mono',url:staticFile('fonts/jetbrains-mono-latin-600-normal.ttf')})]).then(()=>continueRender(handle)).catch(cancelRender)},[handle]);const palette=themes[storyboard.theme]??themes['cinematic-tech'];return <AbsoluteFill data-techmotion-root style={{background:palette.bg,fontFamily:'Inter, Bengali, sans-serif',fontWeight:700}}><AbsoluteFill style={{backgroundImage:`linear-gradient(${palette.muted}09 1px, transparent 1px),linear-gradient(90deg,${palette.muted}09 1px,transparent 1px)`,backgroundSize:'60px 60px'}}/>{storyboard.scenes.map(s=><Sequence key={s.id} name={`${s.id} / ${s.visual.component}`} from={s.start_frame} durationInFrames={s.end_frame-s.start_frame}><Shot scene={s} portrait={portrait} theme={storyboard.theme} seed={storyboard.seed} safeBottom={props.safeBottom}/></Sequence>)}<LayoutGuard/><Effects theme={palette} seed={storyboard.seed}/><AbsoluteFill style={{pointerEvents:'none',boxShadow:'inset 0 0 160px #0005'}}/>{props.captionsEnabled&&<Captions {...props}/>}</AbsoluteFill>}
