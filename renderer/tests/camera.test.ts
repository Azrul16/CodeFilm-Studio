import {describe,it,expect} from 'vitest';
import {catmullRom,sceneCameraPose,smootherstep,worldCameraAt,worldWaypoints} from '../src/camera';
import {sample} from '../src/sample';
import type {Scene} from '../src/types';

const multiScenes:Scene[] = [
  {...sample.scenes[0],id:'scene_001',start_frame:0,end_frame:30,camera:'push_in'},
  {...sample.scenes[0],id:'scene_002',start_frame:30,end_frame:60,camera:'orbit'},
  {...sample.scenes[0],id:'scene_003',start_frame:60,end_frame:90,camera:'dolly_out'},
];

describe('camera choreography and continuous world',()=>{
  it('catmull-rom passes through control points smoothly',()=>{
    expect(catmullRom(0,10,20,30,0)).toBeCloseTo(10,5);
    expect(catmullRom(0,10,20,30,1)).toBeCloseTo(20,5);
    expect(smootherstep(0)).toBe(0);
    expect(smootherstep(1)).toBe(1);
  });

  it('produces deterministic world waypoints and continuous camera positions',()=>{
    const wp1 = worldWaypoints(multiScenes,42);
    const wp2 = worldWaypoints(multiScenes,42);
    expect(wp1).toEqual(wp2);
    const posA = worldCameraAt(multiScenes,wp1,15);
    const posB = worldCameraAt(multiScenes,wp1,16);
    expect(Math.abs(posB.x-posA.x)).toBeLessThan(20);
    expect(posA.activeIndex).toBe(0);
  });

  it('bounds scene camera transforms to avoid clipping or abrupt jumps',()=>{
    for(const mode of ['push_in','dolly_out','orbit','pan','static'] as const){
      const start = sceneCameraPose(mode,0,60,1);
      const mid = sceneCameraPose(mode,30,60,1);
      const end = sceneCameraPose(mode,60,60,1);
      expect(start.scale).toBeGreaterThanOrEqual(1);
      expect(end.scale).toBeLessThanOrEqual(1.03);
      expect(Math.abs(mid.tx)).toBeLessThanOrEqual(10);
      expect(Math.abs(end.rotateY)).toBeLessThanOrEqual(2);
    }
  });
});
