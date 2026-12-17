"""Rendering adapter with checkpoint keys and actual encoder fallback."""
import json
import time
from fractions import Fraction
import math
from pathlib import Path
from .config import ROOT,binary
from .process import Runner
from .schemas import Storyboard,Settings
from .storage import write_json,read_json,fingerprint
from .audio import probe,decoded_duration

def render(story:Storyboard,orientation:str,resolution:int,out:Path,runner:Runner,settings:Settings,progress=lambda **kw:None,still:bool=False,frame:int=30):
    if settings.render_engine=='hyperframes':
        from .hyperframes import render as render_hyperframes
        return render_hyperframes(story,orientation,resolution,out,runner,settings,progress,still,frame)

    # Existing Remotion render...
    request=out.parent/(out.stem+'-request.json')
    write_json(request,{'storyboard':story.model_dump(),'orientation':orientation,'output':str(out),'scale':resolution/720,
                        'captions':settings.captions,'safe_bottom':settings.portrait_safe_bottom,'cancel_file':str(runner.cancel_file),
                        'still':still,'frame':frame,'camera_intensity':settings.camera_intensity,'quality_preset':settings.quality_preset,'broll_motion':settings.broll_density!='single'})
    last=[0.0,'']
    def line(value):
        try:data=json.loads(value)
        except ValueError:return
        if data.get('stage') not in ('bundle','frames'):return
        current=time.monotonic()
        if current-last[0]<.5 and data.get('stage')==last[1] and data.get('percent',0)<100:return
        last[:]=[current,data.get('stage','')]
        progress(**data)
    runner.run([binary('node'),str(ROOT/'renderer/scripts/render.mjs'),str(request)],cwd=ROOT/'renderer',on_line=line,timeout=24*3600)


def mux(video:Path,audio:Path,out:Path,runner:Runner,subtitles:Path|None=None) -> str:
    partial=out.with_suffix('.partial.mp4')
    inputs=[binary('ffmpeg'),'-v','warning','-y','-i',str(video),'-i',str(audio),'-map','0:v:0','-map','1:a:0']
    stream=next(s for s in probe(video,runner)['streams'] if s['codec_type']=='video')
    fps=float(Fraction(stream['r_frame_rate']));video_seconds=float(stream['duration'])
    audio_seconds=decoded_duration(audio,runner)
    target_frames=math.ceil(audio_seconds*fps-1e-8)
    deficit=target_frames/fps-video_seconds
    filters='scale=in_range=auto:out_range=tv,format=yuv420p'
    # Recover small legacy AAC-estimate errors by holding the last visual. Never
    # trim narration or disguise a substantially truncated renderer output.
    if 1e-6<deficit<=1:
        missing=target_frames-int(stream.get('nb_frames') or round(video_seconds*fps))
        filters=f'tpad=stop_mode=clone:stop={missing},'+filters
    if subtitles:
        relative=subtitles.resolve().relative_to(ROOT).as_posix()
        filters+=f",ass=filename='{relative}':fontsdir='renderer/public/fonts'"
    finish=['-vf',filters,'-pix_fmt','yuv420p','-color_range','tv','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(partial)]
    try:
        runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','color=s=640x360:d=0.1','-c:v','h264_nvenc','-f','null','-'],timeout=30)
        runner.run(inputs+['-c:v','h264_nvenc','-preset','p4','-cq','19']+finish,cwd=ROOT)
        encoder='h264_nvenc'
    except RuntimeError:
        runner.run(inputs+['-c:v','libx264','-preset','fast','-crf','19','-threads','2']+finish,cwd=ROOT)
        encoder='libx264'
    partial.replace(out);return encoder