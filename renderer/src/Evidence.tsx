import {Img,staticFile,useCurrentFrame,useVideoConfig,interpolate} from 'remotion';
import type {Scene} from './types';
import type {Theme} from './themes';
/** Documentary B-roll inset: smooth Ken Burns motion in multi-shot B-roll mode, static in single mode. */
export function EvidenceInset({scene,portrait,theme,motion=false}:{scene:Scene;portrait:boolean;theme:Theme;motion?:boolean}){
 const frame=useCurrentFrame();const {fps}=useVideoConfig();const image=scene.evidence?.[0];
 const start=Math.round(fps*.4),end=Math.min(scene.end_frame-scene.start_frame-Math.round(fps*.3),start+fps*4.5);
 if(!image||end<=start||frame<start||frame>=end)return null;
 const opacity=Math.min(interpolate(frame,[start,start+Math.min(8,(end-start)/3)],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'}),interpolate(frame,[end-Math.min(8,(end-start)/3),end],[1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'}));
 const progress=(frame-start)/Math.max(1,end-start);
 const kbScale=motion?1+0.07*progress:1;
 const kbPan=motion?(progress-0.5)*10:0;
 return <div data-context-inset style={{position:'absolute',right:'7%',top:portrait?'43%':'31%',width:portrait?'32%':'24%',height:portrait?'18%':'30%',opacity,border:`1px solid ${theme.accent}80`,borderRadius:14,padding:8,background:theme.panel,boxShadow:'0 12px 28px #0004'}}>
  <div style={{position:'absolute',width:30,height:1,background:theme.accent,left:-30,top:'50%'}}/>
  <div style={{width:'100%',height:'100%',overflow:'hidden',borderRadius:8}}>
   <Img src={staticFile(image.asset)} style={{width:'100%',height:'100%',objectFit:motion?'cover':'contain',transform:`scale(${kbScale.toFixed(4)}) translateX(${kbPan.toFixed(2)}px)`,transformOrigin:'center center'}}/>
  </div>
 </div>;
}
