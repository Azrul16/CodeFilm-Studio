import {Img,staticFile,useCurrentFrame,useVideoConfig,interpolate} from 'remotion';
import type {Scene} from './types';
import type {Theme} from './themes';

const clamp = {extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;

/** Voice-synced animated presenter overlay, positioned in a safe non-overlapping frame. */
export function PresenterOverlay({scene,portrait,theme}:{scene:Scene;portrait:boolean;theme:Theme}){
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const track = scene.presenter;
  if(!track||!track.visemes.length||scene.evidence?.length) return null;
  const duration = Math.max(1,scene.end_frame-scene.start_frame);
  const idx = Math.min(track.visemes.length-1,Math.max(0,Math.floor((frame/fps)*track.fps)));
  const viseme = track.visemes[idx];
  const sprite = track.sprites[viseme] ?? Object.values(track.sprites)[0];
  if(!sprite) return null;

  const enter = interpolate(frame,[0,Math.min(12,duration/3)],[0,1],clamp);
  const exit = interpolate(frame,[Math.max(1,duration-10),duration],[1,0],clamp);
  const opacity = Math.min(enter,exit);
  const bob = Math.sin(frame/14)*2.5;
  const driftX = (1-enter)*(portrait?0:-18);

  return (
    <div
      data-presenter-overlay
      style={{
        position:'absolute',
        left:portrait?'6%':'6%',
        bottom:portrait?'24%':'12%',
        width:portrait?'28%':'17%',
        height:portrait?'22%':'36%',
        opacity,
        transform:`translate3d(${driftX}px, ${bob}px, 0)`,
        pointerEvents:'none',
        display:'flex',
        alignItems:'flex-end',
        justifyContent:'center',
        filter:`drop-shadow(0 12px 28px ${theme.accent}35)`,
      }}
    >
      <div
        style={{
          position:'absolute',
          inset:'15% 12% 4% 12%',
          borderRadius:'50%',
          background:`radial-gradient(circle, ${theme.accent}24 0%, transparent 72%)`,
        }}
      />
      <Img
        src={staticFile(sprite)}
        style={{width:'100%',height:'100%',objectFit:'contain',position:'relative'}}
      />
    </div>
  );
}
