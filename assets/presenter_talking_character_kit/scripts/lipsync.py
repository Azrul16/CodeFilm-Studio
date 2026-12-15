#!/usr/bin/env python3
"""Presenter character talking overlays (Pillow/OpenCV + FFmpeg).

Examples:
  python scripts/lipsync.py --pose 11 --viseme O --output test.png
  python scripts/lipsync.py --pose 11 --output presenter_talking.mov --audio narration.wav
  python scripts/lipsync.py --pose 11 --output presenter_talking.webm --duration 5
  python scripts/lipsync.py --pose 11 --output presenter.mp4 --audio narration.wav --background '#172232'

Audio amplitude provides approximate lip timing. A phoneme/forced alignment model
would be required for accurate word-by-word articulation; this is not included.
"""
import json, argparse, os, math, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
BASE=Path(__file__).resolve().parents[1]
DATA=json.loads((BASE/'data/pose_metadata.json').read_text())
V=['REST','M','A','E','I','O','U','F','L','W']

# All poses are 480x650 with transparent background. Face boxes are in canvas coordinates.
def generate_viseme(pose_id:int, name:str='A') -> Image.Image:
    r=DATA[pose_id-1]
    im=Image.open(BASE/'poses_png'/r['pose']).convert('RGBA')
    x,y,w,h=r['face_bbox']
    # Generated face bounds can differ slightly from anatomical mouth locations.
    cx=int(x+w*.50); cy=int(y+h*.695)
    if name.upper() in ['REST','ORIGINAL']:
        return im
    rgba=np.array(im)
    rgb=rgba[:,:,:3].copy()
    mask=np.zeros(rgb.shape[:2],np.uint8)
    # Hide original mouth and teeth, using neighboring facial colors for reconstruction.
    sx=max(8,int(w*.25)); sy=max(4,int(w*.095))
    cv2.ellipse(mask,(cx,cy),(sx,sy),0,0,360,255,-1)
    inpainted=cv2.inpaint(cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR), mask, 4, cv2.INPAINT_TELEA)
    fixed=cv2.cvtColor(inpainted,cv2.COLOR_BGR2RGB)
    # Feather boundary so the replacement does not look like a pasted sticker.
    blend=cv2.GaussianBlur(mask,(0,0),2.2).astype('float32')[:,:,None]/255
    rgb=(fixed*blend+rgb*(1-blend)).astype('uint8')
    base=Image.fromarray(np.dstack([rgb,rgba[:,:,3]]),'RGBA')
    # Draw dark inner mouth, lips and tongue in a restrained hand-drawn cartoon style.
    mul=3
    layer=Image.new('RGBA',(base.width*mul,base.height*mul))
    dr=ImageDraw.Draw(layer)
    X=cx*mul;Y=cy*mul
    dark=(42,25,25,255); shade=(95,36,37,255); teeth=(251,236,215,255); tongue=(200,84,76,255)
    def ellipse(wfrac,hfrac,fill,outline=dark,ow=2):
        ax=int(w*wfrac*mul/2);ay=int(w*hfrac*mul/2)
        dr.ellipse([X-ax,Y-ay,X+ax,Y+ay],fill=fill,outline=outline,width=max(2,ow*mul))
        return ax,ay
    name=name.upper()
    if name=='M':
        ax=int(w*.145*mul)
        dr.arc([X-ax,Y-int(w*.032*mul),X+ax,Y+int(w*.07*mul)],5,165,fill=dark,width=max(2,int(w*.017*mul)))
    elif name in ['A','O','U','W']:
        fw,fh={'A':(.165,.16),'O':(.105,.145),'U':(.085,.11),'W':(.145,.11)}[name]
        ax,ay=ellipse(fw,fh,(39,20,26,255),dark,2)
        if name=='A':
            dr.ellipse([X-int(ax*.52),Y+int(ay*.18),X+int(ax*.52),Y+int(ay*.74)],fill=tongue)
            dr.rounded_rectangle([X-int(ax*.76),Y-int(ay*.76),X+int(ax*.76),Y-int(ay*.27)],radius=2*mul,fill=teeth)
        elif name=='W':
            dr.arc([X-int(ax*.65),Y-int(ay*.7),X+int(ax*.65),Y+int(ay*.6)],180,360,fill=(232,145,130,255),width=mul)
    elif name in ['E','I','F','L']:
        fw,fh={'E':(.235,.075),'I':(.20,.06),'F':(.18,.055),'L':(.20,.12)}[name]
        ax,ay=ellipse(fw,fh,(55,20,25,255),dark,2)
        ty=Y-int(ay*.73)
        dr.rounded_rectangle([X-int(ax*.79),ty,X+int(ax*.79),Y+int(ay*.10)],radius=2*mul,fill=teeth)
        if name=='L':
            dr.ellipse([X-int(ax*.4),Y+int(ay*.02),X+int(ax*.4),Y+int(ay*.75)],fill=tongue)
        if name=='F':
            dr.line([(X-int(ax*.85),Y-int(ay*.18)),(X+int(ax*.85),Y-int(ay*.18))],fill=shade,width=2*mul)
    else: raise ValueError('Unknown viseme '+name)
    layer=layer.resize(base.size,Image.Resampling.LANCZOS)
    base.alpha_composite(layer)
    return base

def visemes_from_wav(path, fps=12):
    # FFmpeg decodes compressed audio to mono PCM for a robust RMS speech envelope.
    cmd=['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar','16000','-f','s16le','-']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    data=np.frombuffer(proc.stdout,dtype='<i2').astype('float32')/32768.
    if not len(data):return ['REST']
    env=[]
    for i in range(math.ceil(len(data)/(16000/fps))):
        s=data[round(i*16000/fps):round((i+1)*16000/fps)]
        env.append(float(np.sqrt(np.mean(s*s))) if len(s) else 0)
    ref=max(np.quantile(env,.76),.01)
    seq=[];active=False
    shapes=['A','E','O','I','U','L','W','E']
    for i,amp in enumerate(env):
        lev=min(1.0,amp/ref)
        if lev<.13:seq.append('M' if i%4==0 else 'REST')
        elif lev<.28:seq.append('M' if i%3==0 else 'I')
        elif lev<.46:seq.append('E' if i%3 else 'L')
        else:seq.append(shapes[(i//2)%len(shapes)] if lev<.75 else ['A','O','A','E'][i%4])
    return seq

def demo_seq(nframes):
    pat=['M','A','A','E','I','M','O','O','U','M','A','E','L','M','REST','REST','M','W','O','E','I','M','A','A']
    return [pat[i%len(pat)] for i in range(nframes)]

def render_video(pose_id,out,audio=None,duration=4,fps=12,bg=None):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    seq=visemes_from_wav(audio,fps) if audio else demo_seq(round(duration*fps))
    cache={v:np.asarray(generate_viseme(pose_id,v)) for v in set(seq)}
    W,H=480,650
    if bg or out.suffix.lower()=='.mp4':
        bg=bg or '#172232'
        b=tuple(int(bg.lstrip('#')[i:i+2],16) for i in (0,2,4))
        encoder=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-']
        if audio:encoder +=['-i',str(audio),'-map','0:v:0','-map','1:a:0','-shortest']
        encoder+=['-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p',str(out)]
        p=subprocess.Popen(encoder,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
        for v in seq:
            a=cache[v].astype(np.float32);rgb=(a[:,:,:3]*(a[:,:,3:]/255)+np.array(b,dtype=np.float32)*(1-a[:,:,3:]/255)).clip(0,255).astype('uint8')
            p.stdin.write(rgb.tobytes())
    else:
        # WebM VP9 alpha encoding for use as transparent video overlays.
        encoder=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(fps),'-i','-']
        if audio:encoder+=['-i',str(audio),'-map','0:v:0','-map','1:a:0','-shortest']
        encoder+=['-c:v','libvpx-vp9','-b:v','0','-crf','29','-pix_fmt','yuva420p','-auto-alt-ref','0',str(out)]
        p=subprocess.Popen(encoder,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
        for v in seq:p.stdin.write(cache[v].tobytes())
    p.stdin.close();err=p.stderr.read();ret=p.wait()
    if ret: raise RuntimeError('FFmpeg failed: '+err.decode(errors='replace'))
    return out

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--pose',type=int,default=1,choices=range(1,101),metavar='1..100')
 ap.add_argument('--viseme',default=None,choices=V)
 ap.add_argument('--output',required=True)
 ap.add_argument('--audio',help='WAV/MP3/other supported by FFmpeg')
 ap.add_argument('--duration',type=float,default=4)
 ap.add_argument('--fps',type=int,default=12)
 ap.add_argument('--background',help='Hex e.g #172232. Use only for non-transparent MP4.')
 a=ap.parse_args()
 if a.viseme: generate_viseme(a.pose,a.viseme).save(a.output)
 else: render_video(a.pose,a.output,a.audio,a.duration,a.fps,a.background)
if __name__=='__main__': main()
