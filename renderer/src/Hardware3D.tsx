import React,{useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {useCurrentFrame,delayRender,continueRender} from 'remotion';
import type {Theme} from './themes';

/** Small, frame-addressable Three scene. Failure leaves the authored SVG visible. */
export function Hardware3D({theme,label}:{theme:Theme;label:string}){
 const frame=useCurrentFrame();const canvas=useRef<HTMLCanvasElement>(null);const resources=useRef<{renderer:THREE.WebGLRenderer;scene:THREE.Scene;camera:THREE.PerspectiveCamera;group:THREE.Group}|null>(null);
 const [ready,setReady]=useState(false);const [handle]=useState(()=>delayRender('Preparing procedural hardware'));
 useEffect(()=>{
  let current:typeof resources.current=null;
  try{
   const renderer=new THREE.WebGLRenderer({canvas:canvas.current!,alpha:true,antialias:true,powerPreference:'low-power'});renderer.setSize(800,650,false);renderer.setPixelRatio(1);renderer.outputColorSpace=THREE.SRGBColorSpace;
   const scene=new THREE.Scene();const camera=new THREE.PerspectiveCamera(35,800/650,.1,100);camera.position.set(6,5,7);camera.lookAt(0,0,0);
   const group=new THREE.Group();scene.add(group);
   const add=(w:number,h:number,d:number,x:number,y:number,z:number,color:string,metal=.5)=>{const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),new THREE.MeshStandardMaterial({color,metalness:metal,roughness:.38}));mesh.position.set(x,y,z);group.add(mesh);return mesh};
   add(4,.16,3,0,-.4,0,'#163641');add(1.8,.4,1.8,0,-.12,0,theme.muted,.8);add(1.45,.14,1.45,0,.16,0,theme.accent,.7);
   for(let i=0;i<12;i++){const p=-1.55+i*.28;add(.12,.1,.3,p,-.22,1.58,theme.secondary,.85);add(.12,.1,.3,p,-.22,-1.58,theme.secondary,.85)}
   for(let i=0;i<6;i++){add(.25,.22,.55,-1.5,-.21,-.9+i*.36,theme.panel);add(.25,.22,.55,1.5,-.21,-.9+i*.36,theme.panel)}
   const grid=new THREE.GridHelper(14,20,theme.accent,theme.muted);grid.position.y=-.65;scene.add(grid);
   scene.add(new THREE.AmbientLight('#ffffff',1.5));const key=new THREE.DirectionalLight('#c3e7ff',4);key.position.set(3,6,4);scene.add(key);const rim=new THREE.PointLight(theme.accent,60,20);rim.position.set(-3,2,-3);scene.add(rim);
   resources.current={renderer,scene,camera,group};current=resources.current;setReady(true);
  }catch(error){console.warn('WebGL unavailable; procedural SVG fallback retained',String(error));}
  continueRender(handle);
  return ()=>{if(current){current.scene.traverse(object=>{if(object instanceof THREE.Mesh){object.geometry.dispose();const mats=Array.isArray(object.material)?object.material:[object.material];mats.forEach(m=>m.dispose())}});current.renderer.dispose()}resources.current=null}
 },[handle,theme]);
 useEffect(()=>{const r=resources.current;if(!r)return;r.group.rotation.y=frame/180;r.group.rotation.z=Math.sin(frame/80)*.04;r.renderer.render(r.scene,r.camera)},[frame,ready]);
 return <div style={{position:'absolute',inset:0,opacity:ready?1:0,background:ready?theme.bg:undefined}}><canvas ref={canvas} width={800} height={650} style={{width:'100%',height:'100%',objectFit:'contain'}}/><div style={{position:'absolute',bottom:10,width:'100%',textAlign:'center',color:theme.muted,fontSize:21}}>{label||'Compute · memory · interconnect'}</div></div>
}
