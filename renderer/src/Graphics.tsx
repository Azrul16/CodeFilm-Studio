import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import type {Visual} from './types';
import type {Theme} from './themes';
import {Hardware3D} from './Hardware3D';
import {CodeLine} from './CodeLine';
import {GitGraph,CallStack,DatabaseTable,Cluster} from './Technical';

const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
export const registry = ['title','network','dns','api','neural','tokens','attention','code','terminal','git','stack','pipeline','cluster','database','cache','timeline','bar','line','donut','comparison','hardware','architecture','flowchart','document'] as const;
type GProps={visual:Visual;portrait:boolean;theme:Theme};
const defaults:Record<string,string[]>={dns:['Browser','DNS resolver','IP address'],api:['Client','API','Response'],network:['Device','Router','Server'],pipeline:['Build','Test','Deploy'],cluster:['Control plane','Worker A','Worker B'],cache:['Request','Cache','Database'],architecture:['Interface','Application','Storage'],flowchart:['Input','Decision','Output'],git:['main','commit','feature'],stack:['main()','function()','return'],database:['id','key','value'],neural:['Input','Hidden','Output'],attention:['Query','Key','Value'],hardware:['CPU','Memory','I/O']};

const Label=({x,y,text,theme,size=24,width=680}:{x:number;y:number;text:string;theme:Theme;size?:number;width?:number})=>{
 const split=(font:number)=>{const limit=Math.max(5,Math.floor(width/(font*.58)));const words=text.split(/\s+/);const lines:string[]=[];let current='';for(const word of words){const next=current?current+' '+word:word;if(Array.from(next).length>limit&&current){lines.push(current);current=word}else current=next}if(current)lines.push(current);return lines};
 let font=size;let lines=split(font);while(lines.length>3&&font>12){font-=2;lines=split(font)}
 return <text x={x} y={y-(lines.length-1)*font*.55} fill={theme.text} textAnchor="middle" fontSize={font} fontFamily="Inter, Bengali, sans-serif">{lines.map((line,i)=><tspan key={i} x={x} dy={i?font*1.15:0}>{line}</tspan>)}</text>
};
function Diagram({visual,portrait,theme}:GProps){
 const f=useCurrentFrame();const id=visual.component;const labels=(visual.props.labels.length?visual.props.labels:defaults[id]??['Input','Process','Output']).slice(0,6);
 const vertical=portrait||id==='stack'||id==='architecture';
 const positions=labels.map((_,i)=>({x:vertical?400:120+i*560/Math.max(1,labels.length-1),y:vertical?90+i*440/Math.max(1,labels.length-1):300}));
 const boxWidth=vertical?230:Math.min(196,560/Math.max(1,labels.length-1)*.85);
 const boxHeight=vertical?Math.min(116,440/Math.max(1,labels.length-1)*.85):116;
 return <svg viewBox="0 0 800 650" width="100%" height="100%"><defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill={theme.accent}/></marker></defs>
 {positions.slice(1).map((p,i)=>{const a=positions[i];const phase=((f-i*12)%72+72)%72/72;return <g key={i}><path d={`M${a.x} ${a.y} L${p.x} ${p.y}`} stroke={theme.muted} strokeWidth="3" markerEnd="url(#arrow)"/><circle cx={a.x+(p.x-a.x)*phase} cy={a.y+(p.y-a.y)*phase} r="7" fill={theme.secondary}/></g>})}
 {positions.map((p,i)=>{const reveal=interpolate(f,[i*7,i*7+15],[0,1],clamp);return <g key={i} opacity={reveal} transform={`translate(${p.x},${p.y}) scale(${.85+.15*reveal})`}>
 <rect x={-boxWidth/2} y={-boxHeight/2} width={boxWidth} height={boxHeight} rx={id==='database'?25:16} fill={theme.panel} stroke={id==='cache'&&i===1?theme.secondary:theme.accent} strokeWidth="2"/>
 {id==='database'&&<ellipse cy="-35" rx="90" ry="15" fill="none" stroke={theme.accent}/>}
 {(id==='dns'||id==='api'||id==='network')&&<><rect x="-74" y="-35" width="148" height="10" rx="3" fill={theme.muted} opacity=".3"/><circle cx="63" cy="-30" r="3" fill={theme.secondary}/></>}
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
 const f=useCurrentFrame();const p=interpolate(f,[0,45],[0,1],clamp);const vals=visual.props.values.length?visual.props.values:[1,2,3];const max=Math.max(1,...vals.map(Math.abs));const labels=visual.props.labels;
 return <svg viewBox="0 0 800 650" width="100%" height="100%">
 {visual.component==='donut'?<><circle cx="400" cy="295" r="175" fill="none" stroke={theme.panel} strokeWidth="48"/><circle cx="400" cy="295" r="175" fill="none" stroke={theme.accent} strokeWidth="48" strokeDasharray={`${Math.min(1,Math.max(0,vals[0]/100))*1100*p} 1100`} transform="rotate(-90 400 295)"/><Label x={400} y={315} text={`${Math.round(vals[0]*p)}%`} theme={theme} size={70}/></>:visual.component==='line'?<><path d="M90 60 V530 H740" stroke={theme.muted} fill="none"/><polyline points={vals.map((v,i)=>`${100+i*620/Math.max(1,vals.length-1)},${530-v/max*400*p}`).join(' ')} stroke={theme.accent} strokeWidth="5" fill="none"/>{vals.map((v,i)=><circle key={i} cx={100+i*620/Math.max(1,vals.length-1)} cy={530-v/max*400*p} r="7" fill={theme.secondary}/>)}</>:vals.slice(0,6).map((v,i)=><g key={i}><Label x={140} y={90+i*80} text={labels[i]??`${i+1}`} theme={theme} size={24}/><rect x="270" y={63+i*80} width={Math.max(2,v/max*400*p)} height="40" rx="8" fill={i%2?theme.secondary:theme.accent}/><Label x={720} y={91+i*80} text={`${Math.round(v*p*10)/10}`} theme={theme} size={24}/></g>)}
 {!visual.props.values.length&&<Label x={400} y={620} text="Illustrative values · not measured data" theme={theme} size={21}/>}</svg>
}

function Editor({visual,theme}:GProps){
 const f=useCurrentFrame();const lines=(visual.props.code||visual.props.labels.join('\n')||'// No source code in narration\ninput → process → output').split('\n').slice(0,12);const terminal=visual.component==='terminal';
 return <div style={{height:'88%',margin:'4% 2%',background:theme.panel,border:`1px solid ${theme.muted}55`,borderRadius:24,overflow:'hidden',boxShadow:'0 30px 80px #0005'}}><div style={{padding:'20px 28px',borderBottom:`1px solid ${theme.muted}44`,color:theme.muted,fontSize:21}}>● ● ● <span style={{marginLeft:24}}>{terminal?'LOCAL TERMINAL':'SOURCE / EXECUTION'}</span></div><div style={{padding:28,fontFamily:'Mono, Bengali, monospace',fontSize:24,lineHeight:1.7,whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{lines.map((line,i)=><div key={i} style={{background:Math.floor(f/25)%lines.length===i?`${theme.accent}18`:undefined,color:line.trim().startsWith('//')?theme.muted:theme.text}}><span style={{color:theme.muted,marginRight:22}}>{terminal?'›':String(i+1).padStart(2,'0')}</span><CodeLine text={line} visible={Math.max(0,Math.floor(f*1.8)-lines.slice(0,i).join('').length)}/></div>)}</div></div>
}

function Timeline({visual,portrait,theme}:GProps){const f=useCurrentFrame();const labels=visual.props.labels.slice(0,6);return <svg viewBox="0 0 800 650" width="100%" height="100%"><path d={portrait?'M160 60 V560':'M75 310 H730'} stroke={theme.muted} strokeWidth="4"/>{labels.map((text,i)=>{const x=portrait?160:110+i*580/Math.max(1,labels.length-1);const y=portrait?90+i*440/Math.max(1,labels.length-1):310;return <g key={i} opacity={interpolate(f,[i*10,i*10+12],[0,1],clamp)}><circle cx={x} cy={y} r="12" fill={theme.secondary}/><Label x={portrait?440:x} y={portrait?y+8:y+(i%2?-60:65)} text={text} theme={theme} size={25}/></g>})}</svg>}

function Hardware({visual,theme}:GProps){const f=useCurrentFrame();return <svg viewBox="0 0 800 650" width="100%" height="100%"><g transform={`translate(400 300) rotate(${Math.sin(f/90)*5})`}><path d="M-210 -110 L0 -220 L210 -110 L0 0Z" fill={theme.panel} stroke={theme.accent} strokeWidth="3"/><path d="M-210 -110 V80 L0 190 V0Z" fill={theme.panel} stroke={theme.muted}/><path d="M0 0 L210 -110 V80 L0 190Z" fill={theme.panel} stroke={theme.accent}/>{Array.from({length:12},(_,i)=><g key={i}><line x1={-195+i*17} y1={-90+i*9} x2={-240+i*17} y2={-65+i*9} stroke={theme.secondary} strokeWidth="5"/><line x1={25+i*15} y1={-13-i*8} x2={65+i*15} y2={10-i*8} stroke={theme.accent} strokeWidth="5"/></g>)}<path d="M-120 -110 L0 -175 L120 -110 L0 -45Z" fill={theme.accent} opacity={.2+.15*Math.sin(f/12)}/><Label x={0} y={85} text={visual.props.labels[0]||'PROCESSOR'} theme={theme} size={26}/></g><Label x={400} y={590} text={visual.props.note||'Compute · memory · interconnect'} theme={theme}/></svg>}

function Cards({visual,portrait,theme}:GProps){const f=useCurrentFrame();const tokens=visual.component==='tokens';const labels=visual.props.labels.length?visual.props.labels:visual.props.title.split(/\s+/).slice(0,8);return <div style={{display:'flex',flexDirection:portrait&&!tokens?'column':'row',flexWrap:'wrap',gap:24,alignContent:'center',justifyContent:'center',height:'100%',padding:'5%'}}>{labels.map((label,i)=><div key={i} style={{opacity:interpolate(f,[i*6,i*6+16],[0,1],clamp),translate:`0 ${interpolate(f,[i*6,i*6+16],[25,0],clamp)}px`,padding:tokens?'22px 30px':'40px',border:`1px solid ${i%2?theme.secondary:theme.accent}88`,borderRadius:18,background:theme.panel,fontSize:tokens?27:34,maxWidth:'95%',overflowWrap:'anywhere'}}>{label}{tokens&&<div style={{fontSize:14,color:theme.muted,marginTop:12}}>TOKEN {i+1}</div>}</div>)}</div>}

export function Graphics(props:GProps){const id=props.visual.component;if(id==='git')return <GitGraph {...props}/>;if(id==='stack')return <CallStack {...props}/>;if(id==='database')return <DatabaseTable {...props}/>;if(id==='cluster')return <Cluster {...props}/>;if(id==='neural'||id==='attention')return <Neural {...props}/>;if(id==='bar'||id==='line'||id==='donut')return <Chart {...props}/>;if(id==='code'||id==='terminal')return <Editor {...props}/>;if(id==='timeline')return <Timeline {...props}/>;if(id==='hardware')return <div style={{position:'relative',width:'100%',height:'100%'}}><Hardware {...props}/><Hardware3D theme={props.theme} label={props.visual.props.note}/></div>;if(id==='title'||id==='tokens'||id==='comparison'||id==='document')return <Cards {...props}/>;return <Diagram {...props}/>}
