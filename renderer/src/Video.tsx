import React,{useEffect,useMemo,useState} from 'react';
import {AbsoluteFill,Sequence,useCurrentFrame,useVideoConfig,interpolate,staticFile,delayRender,continueRender,cancelRender} from 'remotion';
import {loadFont} from '@remotion/fonts';
import {Graphics} from './Graphics';
import {EvidenceInset} from './Evidence';
import {PresenterOverlay} from './Presenter';
import {Effects} from './Effects';
import {LayoutGuard} from './LayoutGuard';
import {captionAt} from './timeline';
import {themes,seeded} from './themes';
import {sceneCameraPose,worldCameraAt,worldWaypoints} from './camera';
import type {VideoProps,Scene} from './types';
const clamped={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;

function ContinuousWorld({storyboard}:{storyboard:VideoProps['storyboard']}){
 const frame=useCurrentFrame();
 const {width,height}=useVideoConfig();
 const palette=themes[storyboard.theme]??themes['cinematic-tech'];
 const waypoints=useMemo(()=>worldWaypoints(storyboard.scenes,storyboard.seed),[storyboard.scenes,storyboard.seed]);
 const cam=worldCameraAt(storyboard.scenes,waypoints,frame);
 const ox=width*0.5-cam.x*0.35;
 const oy=height*0.5-cam.y*0.35;
 return <AbsoluteFill style={{pointerEvents:'none',overflow:'hidden'}}>
  <AbsoluteFill style={{backgroundImage:`linear-gradient(${palette.muted}09 1px, transparent 1px),linear-gradient(90deg,${palette.muted}09 1px,transparent 1px)`,backgroundSize:'60px 60px',backgroundPosition:`${-cam.x*0.2}px ${-cam.y*0.2}px`}}/>
  <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position:'absolute',inset:0,opacity:0.45}}>
   {waypoints.length>1&&<polyline fill="none" stroke={palette.accent+'28'} strokeWidth={2} strokeDasharray="6 8" points={waypoints.map(w=>`${ox+w.x*0.35},${oy+w.y*0.35}`).join(' ')}/>}
   {waypoints.map((w,i)=>{
    const active=i===cam.activeIndex;
    const cx=ox+w.x*0.35;const cy=oy+w.y*0.35;
    return <g key={w.id} opacity={active?0.55:0.18}>
     <circle cx={cx} cy={cy} r={active?18:8} fill="none" stroke={active?palette.accent:palette.muted} strokeWidth={active?1.5:1}/>
     <circle cx={cx} cy={cy} r={active?4:2.5} fill={active?palette.secondary:palette.muted}/>
    </g>;
   })}
  </svg>
 </AbsoluteFill>;
}

function Shot({scene,portrait,theme,seed,safeBottom,cameraIntensity,brollMotion}:{scene:Scene;portrait:boolean;theme:string;seed:number;safeBottom:number;cameraIntensity:number;brollMotion:boolean}){
 const f=useCurrentFrame();const palette=themes[theme]??themes['cinematic-tech'];const duration=scene.end_frame-scene.start_frame;
 const enter=scene.transition==='cut'?1:Math.min(interpolate(f,[0,Math.min(10,duration/3)],[0,1],clamped),interpolate(f,[Math.max(1,duration-8),duration],[1,0],clamped));
 const pose=sceneCameraPose(scene.camera,f,duration,cameraIntensity);
 const stageTransform=`perspective(1200px) translate3d(${pose.tx.toFixed(2)}px, ${pose.ty.toFixed(2)}px, 0px) scale(${pose.scale.toFixed(4)}) rotateY(${pose.rotateY.toFixed(2)}deg) rotateX(${pose.rotateX.toFixed(2)}deg)`;
 return <AbsoluteFill style={{color:palette.text,opacity:enter,translate:scene.transition==='slide'?`${(1-enter)*50}px 0`:undefined,clipPath:scene.transition==='wipe'?`inset(0 ${(1-enter)*100}% 0 0)`:undefined}}>
 <AbsoluteFill style={{background:`radial-gradient(ellipse at ${20+seeded(seed,1)*60}% 35%, ${palette.accent}12, transparent 65%)`}}/>
 <div style={{position:'absolute',inset:portrait?`8% 7% ${(safeBottom+.14)*100}%`:'8% 7% 17%',display:'flex',flexDirection:portrait?'column':'row',alignItems:'center',gap:portrait?24:45}}>
 <div style={{width:portrait?'100%':'32%',flexShrink:0}}><h1 style={{fontSize:portrait?(scene.visual.props.title.length>65?40:53):(scene.visual.props.title.length>90?39:52),lineHeight:1.16,margin:0,overflowWrap:'anywhere'}}>{scene.visual.props.title}</h1>{scene.visual.props.note&&<p style={{color:palette.muted,fontSize:portrait?23:24,lineHeight:1.6}}>{scene.visual.props.note}</p>}<div style={{height:3,width:64,background:palette.secondary,marginTop:30}}/></div>
 <div style={{width:scene.evidence?.length?(portrait?'62%':'35%'):(portrait?'100%':'65%'),height:portrait?undefined:'100%',flex:scene.evidence?.length?'0 1 auto':1,alignSelf:scene.evidence?.length?'flex-start':undefined,minHeight:0,position:'relative',transform:stageTransform,transformOrigin:'center center'}}><Graphics visual={scene.visual} portrait={portrait} theme={palette}/>{scene.overlays.map((v,i)=><div key={i} style={{position:'absolute',width:'32%',height:'32%',right:0,top:i*34+'%'}}><Graphics visual={v} portrait={portrait} theme={palette}/></div>)}</div>
 </div><PresenterOverlay scene={scene} portrait={portrait} theme={palette}/><EvidenceInset scene={scene} portrait={portrait} theme={palette} motion={brollMotion}/></AbsoluteFill>
}
function StoryRail({storyboard}:{storyboard:VideoProps['storyboard']}){const frame=useCurrentFrame();const palette=themes[storyboard.theme]??themes['cinematic-tech'];return <div style={{position:'absolute',left:'7%',right:'7%',top:'4%',height:2,background:palette.muted+'30'}}><div style={{width:`${100*frame/storyboard.duration_frames}%`,height:'100%',background:palette.accent}}/>{storyboard.scenes.map(scene=><span key={scene.id} style={{position:'absolute',left:`${100*scene.start_frame/storyboard.duration_frames}%`,top:-2,width:6,height:6,borderRadius:'50%',background:frame>=scene.start_frame?palette.accent:palette.muted}}/>)}</div>}
function Captions({storyboard,portrait,safeBottom}:VideoProps){const frame=useCurrentFrame();const {fps}=useVideoConfig();const t=frame/fps;const caption=captionAt(storyboard.captions,t*1000);if(!caption)return null;return <div data-caption style={{position:'absolute',bottom:`${portrait?safeBottom*100:6}%`,left:'8%',width:'84%',textAlign:'center',overflowWrap:'anywhere',fontSize:portrait?34:31,lineHeight:1.5}}><span style={{background:'#07101bea',color:'#f8fafc',padding:'10px 22px',borderRadius:12,boxDecorationBreak:'clone',WebkitBoxDecorationBreak:'clone'}}>{caption.words.length>0&&(caption.confidence??0)>=.7?caption.words.map((w,i)=><span key={i} style={{color:t>=w.start&&t<w.end?'#f5bb45':undefined}}>{w.text} </span>):caption.text}</span></div>}
export function Video(props:VideoProps){const {storyboard,portrait}=props;const [handle]=useState(()=>delayRender('Loading project-local fonts'));useEffect(()=>{Promise.all([loadFont({family:'Inter',url:staticFile('fonts/inter-latin-700-normal.ttf'),weight:'700'}),loadFont({family:'Bengali',url:staticFile('fonts/noto-sans-bengali.ttf')}),loadFont({family:'Mono',url:staticFile('fonts/jetbrains-mono-latin-600-normal.ttf')})]).then(()=>continueRender(handle)).catch(cancelRender)},[handle]);const palette=themes[storyboard.theme]??themes['cinematic-tech'];const multiEvidence=storyboard.scenes.reduce((n,s)=>n+(s.evidence?.length?1:0),0)>1;return <AbsoluteFill data-techmotion-root style={{background:palette.bg,fontFamily:'Inter, Bengali, sans-serif',fontWeight:700}}><ContinuousWorld storyboard={storyboard}/><Effects theme={palette} seed={storyboard.seed} quality={props.qualityPreset??'standard'}/>{storyboard.scenes.map(s=><Sequence key={s.id} name={`${s.id} / ${s.visual.component}`} from={s.start_frame} durationInFrames={s.end_frame-s.start_frame}><Shot scene={s} portrait={portrait} theme={storyboard.theme} seed={storyboard.seed} safeBottom={props.safeBottom} cameraIntensity={props.cameraIntensity??1} brollMotion={Boolean(props.brollMotion??multiEvidence)}/></Sequence>)}<StoryRail storyboard={storyboard}/>{props.preflight&&<LayoutGuard/>}<AbsoluteFill style={{pointerEvents:'none',boxShadow:'inset 0 0 160px #0005'}}/>{props.captionsEnabled&&<Captions {...props}/>}</AbsoluteFill>}
