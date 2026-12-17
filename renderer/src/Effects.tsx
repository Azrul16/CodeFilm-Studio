import {AbsoluteFill,useCurrentFrame} from 'remotion';
import type {Theme} from './themes';
import {seeded} from './themes';
import type {QualityPreset} from './types';
export function Effects({theme,seed,quality='standard'}:{theme:Theme;seed:number;quality?:QualityPreset}){
 const f=useCurrentFrame();
 const count=quality==='draft'?6:quality==='cinematic'||quality==='ultra'?28:18;
 const sweepX=(f*0.7)%160-30;
 return <AbsoluteFill style={{pointerEvents:'none',overflow:'hidden'}}>
  <AbsoluteFill style={{background:`radial-gradient(ellipse at ${40+Math.sin(f/150)*18}% ${25+Math.cos(f/190)*10}%, ${theme.accent}${quality==='cinematic'||quality==='ultra'?'14':'0a'},transparent 62%)`}}/>
  {quality!=='draft'&&<AbsoluteFill style={{background:`linear-gradient(112deg, transparent ${sweepX}%, ${theme.accent}09 ${sweepX+10}%, transparent ${sweepX+22}%)`}}/>}
  {Array.from({length:count},(_,i)=>{
   const bokeh=i%6===0&&quality!=='draft';
   const sz=bokeh?10+(i%3)*4:i%4===0?3:1.5;
   return <div key={i} style={{position:'absolute',left:`${(seeded(seed,i)*100+Math.sin(f/90+i)*1.2+100)%100}%`,top:`${(seeded(seed,i+100)*100-f*(0.02+seeded(seed,i+50)*0.02)+10000)%100}%`,width:sz,height:sz,background:i%5===0?theme.secondary:theme.accent,opacity:bokeh?0.06:0.09+seeded(seed,i+200)*0.18,borderRadius:'50%',filter:bokeh?'blur(2px)':undefined}}/>;
  })}
  {quality!=='draft'&&Array.from({length:6},(_,i)=>{
   const y=(seeded(seed,i+400)*85)+7;
   const x=((f*(1.8+i*0.35)+seeded(seed,i+500)*1000)%130)-15;
   return <div key={`streak-${i}`} style={{position:'absolute',left:`${x}%`,top:`${y}%`,width:48+i*14,height:1,background:`linear-gradient(90deg, transparent, ${theme.accent}22, transparent)`}}/>;
  })}
  {quality!=='draft'&&<AbsoluteFill style={{backgroundImage:'repeating-linear-gradient(0deg,transparent,transparent 3px,#00000005 4px)',mixBlendMode:'multiply'}}/>}
 </AbsoluteFill>;
}
