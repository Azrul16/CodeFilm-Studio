import {Label as SafeLabel} from './expanded/common';
import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import type {Visual} from './types';
import type {Theme} from './themes';
import {Hardware3D} from './Hardware3D';
import {CodeLine} from './CodeLine';
import {GitGraph,CallStack,DatabaseTable,Cluster} from './Technical';

const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
const easeOut=(t:number)=>1-Math.pow(1-Math.max(0,Math.min(1,t)),3);
export {registry} from './registry';
import {ExpandedGraphic,expandedIds} from './expanded';
type GProps={visual:Visual;portrait:boolean;theme:Theme};
const defaults:Record<string,string[]>={dns:['Browser','DNS resolver','IP address'],api:['Client','API','Response'],network:['Device','Router','Server'],pipeline:['Build','Test','Deploy'],cluster:['Control plane','Worker A','Worker B'],cache:['Request','Cache','Database'],architecture:['Interface','Application','Storage'],flowchart:['Input','Decision','Output'],git:['main','commit','feature'],stack:['main()','function()','return'],database:['id','key','value'],neural:['Input','Hidden','Output'],attention:['Query','Key','Value'],hardware:['CPU','Memory','I/O']};

const Label=({x,y,text,theme,size=24,width=680}:{x:number;y:number;text:string;theme:Theme;size?:number;width?:number})=><SafeLabel x={x} y={y} text={text} theme={theme} size={size} width={width} height={y>580?46:100}/>;
function Diagram({visual,portrait,theme}:GProps){
 const f=useCurrentFrame();const id=visual.component;const labels=(visual.props.labels.length?visual.props.labels:defaults[id]??['Input','Process','Output']).slice(0,6);
 const vertical=portrait||id==='stack'||id==='architecture';
 const positions=labels.map((_,i)=>({x:vertical?400:120+i*560/Math.max(1,labels.length-1),y:vertical?90+i*440/Math.max(1,labels.length-1):300}));
 const boxWidth=vertical?230:Math.min(196,560/Math.max(1,labels.length-1)*.85);
 const boxHeight=vertical?Math.min(116,440/Math.max(1,labels.length-1)*.85):116;
 const activeNode=Math.floor(f/36)%Math.max(1,labels.length);
 return <svg viewBox="0 0 800 650" width="100%" height="100%"><defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill={theme.accent}/></marker></defs>
 {positions.slice(1).map((p,i)=>{const a=positions[i];const phase=((f-i*10)%54+54)%54/54;const trail=Math.max(0,phase-0.08);return <g key={i}><path d={`M${a.x} ${a.y} L${p.x} ${p.y}`} stroke={theme.muted} strokeWidth="2.5" strokeDasharray="10 6" strokeDashoffset={-f*1.6} markerEnd="url(#arrow)"/><circle cx={a.x+(p.x-a.x)*trail} cy={a.y+(p.y-a.y)*trail} r="10" fill={theme.accent} opacity=".22"/><circle cx={a.x+(p.x-a.x)*phase} cy={a.y+(p.y-a.y)*phase} r="7" fill={theme.secondary}/></g>})}
 {positions.map((p,i)=>{const reveal=easeOut(interpolate(f,[i*6,i*6+16],[0,1],clamp));const pulse=activeNode===i?1+0.025*Math.sin(f*0.25):1;return <g key={i} opacity={reveal} transform={`translate(${p.x},${p.y}) scale(${(.82+.18*reveal)*pulse})`}>
 {activeNode===i&&<rect x={-boxWidth/2-5} y={-boxHeight/2-5} width={boxWidth+10} height={boxHeight+10} rx={id==='database'?29:20} fill="none" stroke={theme.secondary} strokeWidth="1.5" opacity={.45+.25*Math.sin(f*0.2)}/>}
 <rect x={-boxWidth/2} y={-boxHeight/2} width={boxWidth} height={boxHeight} rx={id==='database'?25:16} fill={theme.panel} stroke={id==='cache'&&i===1||activeNode===i?theme.secondary:theme.accent} strokeWidth="2"/>
 {id==='database'&&<ellipse cy="-35" rx="90" ry="15" fill="none" stroke={theme.accent}/>}
 {(id==='dns'||id==='api'||id==='network')&&<><rect x="-74" y="-35" width="148" height="10" rx="3" fill={theme.muted} opacity=".3"/><circle cx="63" cy="-30" r="3" fill={activeNode===i?theme.accent:theme.secondary}/></>}
 <Label x={0} y={12} text={labels[i]} theme={theme} width={boxWidth-20} size={boxHeight<90?19:24}/>
 {id==='git'&&<circle cy="45" r="8" fill={theme.secondary}/>}
 </g>})}
 {id==='dns'&&<Label x={400} y={625} text={f>38?'Name resolved → route opened':'Resolving a human-readable name'} theme={theme} size={22}/>}
 {id==='cache'&&<Label x={400} y={625} text={f%150<75?'HIT · return cached result':'MISS · fetch and store'} theme={theme} size={24}/>}
 {id==='cluster'&&<rect x="22" y="28" width="756" height="560" rx="28" fill="none" stroke={theme.muted} strokeDasharray="8 8"/>}
 </svg>
}

function Neural({visual,theme}:GProps){
 const f=useCurrentFrame();const attention=visual.component==='attention';
 const layers=[3,5,5,2];
 return <svg viewBox="0 0 800 650" width="100%" height="100%">
 {attention?Array.from({length:36},(_,i)=>{const v=(Math.sin(i*3.2)+1)/2;return <rect key={i} x={130+i%6*90} y={55+Math.floor(i/6)*90} width="76" height="76" rx="10" fill={theme.accent} opacity={.12+v*.7*interpolate(f,[0,45],[0,1],clamp)}/> }):layers.slice(1).flatMap((n,l)=>Array.from({length:n},(_,j)=>Array.from({length:layers[l]},(_,k)=><line key={`${l}-${j}-${k}`} x1={100+l*200} y1={100+k*430/(layers[l]-1)} x2={300+l*200} y2={100+j*430/(n-1)} stroke={theme.accent} strokeWidth="2" opacity={.15+.25*Math.max(0,Math.sin(f/12-l-j/3))}/>))) }
 {!attention&&layers.flatMap((n,l)=>Array.from({length:n},(_,j)=><g key={`${l}-${j}`}><circle cx={100+l*200} cy={100+j*430/(n-1)} r={18+3*Math.sin(f/12-l)} fill={theme.panel} stroke={theme.accent} strokeWidth="3"/><circle cx={100+l*200} cy={100+j*430/(n-1)} r="7" fill={theme.secondary} opacity={Math.max(.15,Math.sin(f/12-l))}/></g>))}
 <Label x={400} y={625} text={visual.props.note||(attention?'Pairwise relevance · illustrative weights':'Signal flows through weighted connections')} theme={theme} size={23}/></svg>
}

function Chart({visual,portrait,theme}:GProps){
 const f=useCurrentFrame();const p=easeOut(interpolate(f,[0,36],[0,1],clamp));const vals=visual.props.values.length?visual.props.values:[1,2,3];const max=Math.max(1,...vals.map(Math.abs));const labels=visual.props.labels;const minimum=Math.min(0,...vals);const span=Math.max(1,Math.max(...vals)-minimum);
 const activeIdx=Math.floor(f/30)%Math.max(1,vals.length);
 const linePts=vals.map((v,i)=>({x:100+i*620/Math.max(1,vals.length-1),y:530-(v-minimum)/span*400*p}));
 return <svg viewBox="0 0 800 650" width="100%" height="100%">
 {visual.component==='donut'?<><circle cx="400" cy="295" r="205" fill="none" stroke={theme.accent} strokeWidth="2" strokeDasharray="18 24" opacity=".35" transform={`rotate(${(f*1.4)%360} 400 295)`}/><circle cx="400" cy="295" r="175" fill="none" stroke={theme.panel} strokeWidth="48"/><circle cx="400" cy="295" r="175" fill="none" stroke={theme.accent} strokeWidth="48" strokeDasharray={`${Math.min(1,Math.max(0,vals[0]/100))*1100*p} 1100`} transform="rotate(-90 400 295)"/><Label x={400} y={315} text={`${Math.round(vals[0]*p)}%`} theme={theme} size={70}/></>:visual.component==='line'?<><path d="M90 60 V530 H740" stroke={theme.muted} fill="none"/><polygon points={`100,530 ${linePts.map(pt=>`${pt.x},${pt.y}`).join(' ')} ${linePts.at(-1)?.x??100},530`} fill={theme.accent} opacity=".12"/><polyline points={linePts.map(pt=>`${pt.x},${pt.y}`).join(' ')} stroke={theme.accent} strokeWidth="5" fill="none"/>{linePts.map((pt,i)=><g key={i}>{activeIdx===i&&<circle cx={pt.x} cy={pt.y} r={13+3*Math.sin(f*0.25)} fill="none" stroke={theme.secondary} strokeWidth="2" opacity=".6"/>}<circle cx={pt.x} cy={pt.y} r={activeIdx===i?9:7} fill={theme.secondary}/></g>)}</>:vals.slice(0,6).map((v,i)=><g key={i}><Label x={140} y={90+i*80} text={labels[i]??`${i+1}`} theme={theme} size={24} width={220}/><rect x="270" y={63+i*80} width={Math.max(2,v/max*400*p)} height="40" rx="8" fill={i%2?theme.secondary:theme.accent} opacity={activeIdx===i?1:0.78}/><Label x={720} y={91+i*80} text={`${Math.round(v*p*10)/10}`} theme={theme} size={24} width={100}/></g>)}
 {!visual.props.values.length&&<Label x={400} y={620} text="Illustrative values · not measured data" theme={theme} size={21}/>}</svg>
}

function Editor({visual,theme}:GProps){
 const f=useCurrentFrame();const lines=(visual.props.code||visual.props.labels.join('\n')||'// No source code in narration\ninput → process → output').split('\n').slice(0,12);const terminal=visual.component==='terminal';
 return <div style={{height:'88%',margin:'4% 2%',background:theme.panel,border:`1px solid ${theme.muted}55`,borderRadius:24,overflow:'hidden',boxShadow:'0 30px 80px #0005'}}><div style={{padding:'20px 28px',borderBottom:`1px solid ${theme.muted}44`,color:theme.muted,fontSize:21}}>● ● ● <span style={{marginLeft:24}}>{terminal?'LOCAL TERMINAL':'SOURCE / EXECUTION'}</span></div><div style={{padding:28,fontFamily:'Mono, Bengali, monospace',fontSize:24,lineHeight:1.7,whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{lines.map((line,i)=><div key={i} style={{background:Math.floor(f/25)%lines.length===i?`${theme.accent}18`:undefined,color:line.trim().startsWith('//')?theme.muted:theme.text}}><span style={{color:theme.muted,marginRight:22}}>{terminal?'›':String(i+1).padStart(2,'0')}</span><CodeLine text={line} visible={Math.max(0,Math.floor(f*1.8)-lines.slice(0,i).join('').length)}/></div>)}</div></div>
}

function Timeline({visual,portrait,theme}:GProps){
 const f=useCurrentFrame();const labels=visual.props.labels.slice(0,6);
 const loopT=(f%120)/120;
 const activeIdx=Math.floor(loopT*Math.max(1,labels.length));
 const sweep=portrait?90+440*loopT:110+580*loopT;
 return <svg viewBox="0 0 800 650" width="100%" height="100%"><path d={portrait?'M160 60 V560':'M75 310 H730'} stroke={theme.muted} strokeWidth="4"/>{labels.length>1&&<circle cx={portrait?160:sweep} cy={portrait?sweep:310} r="6" fill={theme.accent} opacity=".85"/>}{labels.map((text,i)=>{const x=portrait?160:110+i*580/Math.max(1,labels.length-1);const y=portrait?90+i*440/Math.max(1,labels.length-1):310;const reveal=easeOut(interpolate(f,[i*8,i*8+14],[0,1],clamp));return <g key={i} opacity={reveal}>{activeIdx===i&&<circle cx={x} cy={y} r={20+4*Math.sin(f*0.25)} fill="none" stroke={theme.accent} strokeWidth="2" opacity=".5"/>}<circle cx={x} cy={y} r="12" fill={activeIdx===i?theme.accent:theme.secondary}/><Label x={portrait?440:x} y={portrait?y+8:y+(i%2?-60:65)} text={text} theme={theme} size={25} width={portrait?510:Math.max(95,580/Math.max(1,labels.length))}/></g>})}</svg>;
}

function Hardware({visual,theme}:GProps){const f=useCurrentFrame();return <svg viewBox="0 0 800 650" width="100%" height="100%"><g transform={`translate(400 300) rotate(${Math.sin(f/90)*5})`}><path d="M-210 -110 L0 -220 L210 -110 L0 0Z" fill={theme.panel} stroke={theme.accent} strokeWidth="3"/><path d="M-210 -110 V80 L0 190 V0Z" fill={theme.panel} stroke={theme.muted}/><path d="M0 0 L210 -110 V80 L0 190Z" fill={theme.panel} stroke={theme.accent}/>{Array.from({length:12},(_,i)=><g key={i}><line x1={-195+i*17} y1={-90+i*9} x2={-240+i*17} y2={-65+i*9} stroke={theme.secondary} strokeWidth="5"/><line x1={25+i*15} y1={-13-i*8} x2={65+i*15} y2={10-i*8} stroke={theme.accent} strokeWidth="5"/></g>)}<path d="M-120 -110 L0 -175 L120 -110 L0 -45Z" fill={theme.accent} opacity={.2+.15*Math.sin(f/12)}/><Label x={0} y={85} text={visual.props.labels[0]||'PROCESSOR'} theme={theme} size={26}/></g><Label x={400} y={590} text={visual.props.note||'Compute · memory · interconnect'} theme={theme}/></svg>}

function Cards({visual,portrait,theme}:GProps){const f=useCurrentFrame();const tokens=visual.component==='tokens';const labels=(visual.props.labels.length?visual.props.labels:visual.props.title.split(/\s+/)).slice(0,6);return <svg viewBox="0 0 800 650" width="100%" height="100%">{labels.map((label,i)=>{const x=portrait?400:210+i%2*380,y=portrait?75+i*100:130+Math.floor(i/2)*195,w=portrait?660:340,h=portrait?85:165;return <g key={i} opacity={interpolate(f,[i*6,i*6+16],[0,1],clamp)}><rect x={x-w/2} y={y-h/2} width={w} height={h} rx="16" fill={theme.panel} stroke={i%2?theme.secondary:theme.accent}/><SafeLabel x={x} y={y} width={w-25} height={h-20} size={tokens?26:30} text={label} theme={theme}/></g>})}</svg>}

export function Graphics(props:GProps){const id=props.visual.component;if(expandedIds.has(id))return <ExpandedGraphic {...props}/>;if(id==='git')return <GitGraph {...props}/>;if(id==='stack')return <CallStack {...props}/>;if(id==='database')return <DatabaseTable {...props}/>;if(id==='cluster')return <Cluster {...props}/>;if(id==='neural'||id==='attention')return <Neural {...props}/>;if(id==='bar'||id==='line'||id==='donut')return <Chart {...props}/>;if(id==='code'||id==='terminal')return <Editor {...props}/>;if(id==='timeline')return <Timeline {...props}/>;if(id==='hardware')return <div style={{position:'relative',width:'100%',height:'100%'}}><Hardware {...props}/><Hardware3D theme={props.theme} label={props.visual.props.note}/></div>;if(id==='title'||id==='tokens'||id==='comparison'||id==='document')return <Cards {...props}/>;return <Diagram {...props}/>}
