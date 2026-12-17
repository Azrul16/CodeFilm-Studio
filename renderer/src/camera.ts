import type {Scene} from './types';
import {seeded} from './themes';

export type Waypoint = {id:string;x:number;y:number;label:string};
export type CameraPose = {scale:number;tx:number;ty:number;rotateY:number;rotateX:number};

const clamp01 = (v:number) => Math.max(0,Math.min(1,v));

/** Smooth Hermite easing with zero start/end velocity (C1 continuous). */
export const smoothstep = (t:number) => {
  const u = clamp01(t);
  return u*u*(3-2*u);
};

/** Quintic smootherstep with zero velocity and zero acceleration at endpoints (jerk-reduced). */
export const smootherstep = (t:number) => {
  const u = clamp01(t);
  return u*u*u*(u*(u*6-15)+10);
};

/** 1D Catmull-Rom spline evaluation for continuous camera world travel. */
export function catmullRom(p0:number,p1:number,p2:number,p3:number,t:number):number {
  const u = clamp01(t);
  const u2 = u*u;
  const u3 = u2*u;
  return 0.5*(
    (2*p1) +
    (-p0+p2)*u +
    (2*p0-5*p1+4*p2-p3)*u2 +
    (-p0+3*p1-3*p2+p3)*u3
  );
}

/** Deterministic spatial waypoints linking all scenes inside one persistent world. */
export function worldWaypoints(scenes:Scene[],seed:number):Waypoint[] {
  return scenes.map((scene,index)=>({
    id: scene.id,
    x: index*320 + (seeded(seed,index*2+1)-0.5)*70,
    y: Math.sin(index*0.9 + seeded(seed,index*2+2)*1.5)*110,
    label: scene.visual.props.title.slice(0,28),
  }));
}

/** Evaluate continuous camera position along the world spline at a global frame. */
export function worldCameraAt(scenes:Scene[],waypoints:Waypoint[],frame:number):{x:number;y:number;activeIndex:number} {
  if(!scenes.length||!waypoints.length) return {x:0,y:0,activeIndex:0};
  let index = scenes.findIndex(s=>frame>=s.start_frame&&frame<s.end_frame);
  if(index<0) index = frame<scenes[0].start_frame?0:scenes.length-1;
  const scene = scenes[index];
  const span = Math.max(1,scene.end_frame-scene.start_frame);
  const localT = clamp01((frame-scene.start_frame)/span);
  const nextIndex = Math.min(waypoints.length-1,index+1);
  const p0 = waypoints[Math.max(0,index-1)];
  const p1 = waypoints[index];
  const p2 = waypoints[nextIndex];
  const p3 = waypoints[Math.min(waypoints.length-1,nextIndex+1)];
  // Restrained world travel during beat + smooth anticipation into next waypoint.
  const travel = smootherstep(localT)*0.55;
  return {
    x: catmullRom(p0.x,p1.x,p2.x,p3.x,travel),
    y: catmullRom(p0.y,p1.y,p2.y,p3.y,travel),
    activeIndex: index,
  };
}

/** Bounded, jerk-reduced focal camera motion for the active scene stage. */
export function sceneCameraPose(camera:Scene['camera'],localFrame:number,duration:number,intensity=1):CameraPose {
  const k = Math.max(0,Math.min(2,intensity));
  const t = smootherstep(localFrame/Math.max(1,duration));
  const drift = Math.sin(t*Math.PI);
  switch(camera){
    case 'dolly_out':
      return {scale:1+(1-t)*0.024*k,tx:0,ty:0,rotateY:0,rotateX:0};
    case 'orbit':
      return {scale:1+0.014*k*drift,tx:(t-0.5)*10*k,ty:-2*k*drift,rotateY:(t-0.5)*2.2*k,rotateX:0.6*k*drift};
    case 'pan':
      return {scale:1+0.01*k,tx:(t-0.5)*14*k,ty:0,rotateY:0,rotateX:0};
    case 'static':
      return {scale:1+t*0.006*k,tx:0,ty:0,rotateY:0,rotateX:0};
    case 'push_in':
    default:
      return {scale:1+t*0.024*k,tx:0,ty:-2*k*t,rotateY:0,rotateX:0};
  }
}
