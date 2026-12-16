import {Img,staticFile,useCurrentFrame,useVideoConfig,interpolate} from 'remotion';
import type {Scene} from './types';
import type {Theme} from './themes';
/** Fixed-position inset: opacity fades only, no zoom, panning or camera motion. */
export function EvidenceInset({scene,portrait,theme}:{scene:Scene;portrait:boolean;theme:Theme}){
 const frame=useCurrentFrame();const {fps}=useVideoConfig();const image=scene.evidence?.[0];
 const start=Math.round(fps*.65),end=Math.min(scene.end_frame-scene.start_frame-Math.round(fps*.4),start+fps*4);
 if(!image||end<=start||frame<start||frame>=end)return null;
 const opacity=Math.min(interpolate(frame,[start,start+Math.min(8,(end-start)/3)],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'}),interpolate(frame,[end-Math.min(8,(end-start)/3),end],[1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'}));
 return <div data-context-inset style={{position:'absolute',right:'7%',top:portrait?'43%':'31%',width:portrait?'32%':'24%',height:portrait?'18%':'30%',opacity,border:`1px solid ${theme.accent}80`,borderRadius:14,padding:8,background:theme.panel,boxShadow:'0 12px 28px #0004'}}>
  <div style={{position:'absolute',width:30,height:1,background:theme.accent,left:-30,top:'50%'}}/>
  <Img src={staticFile(image.asset)} style={{width:'100%',height:'100%',objectFit:'contain',borderRadius:8}}/>
 </div>;
}
