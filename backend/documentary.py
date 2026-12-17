"""Sequential animated timeline composition with final local libass captions."""
from pathlib import Path
import json
from time import monotonic
from .config import ROOT,binary
from .process import Runner
from .schemas import Storyboard,Settings
from .storage import fingerprint,write_json

def ass_text(text:str) -> str:
    return text.replace('\\','＼').replace('{','｛').replace('}','｝').replace('\n',r'\N').replace('\r','')

def stamp(seconds:float) -> str:
    value=max(0,round(seconds*100));h,value=divmod(value,360000);m,value=divmod(value,6000);s,cs=divmod(value,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'

def subtitles(story:Storyboard,portrait:bool,settings:Settings,path:Path,technical:set[int]|None=None) -> None:
    width,height=(720,1280) if portrait else (1280,720)
    # Logical coordinates scale with the export; Unicode shaping uses local fonts.
    lines=['[Script Info]','ScriptType: v4.00+',f'PlayResX: {width}',f'PlayResY: {height}','WrapStyle: 0',
           '[V4+ Styles]','Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           f'Style: Caption,Noto Sans Bengali,32,&H00FFFFFF,&H000000FF,&H00160D08,&HB0160D08,1,0,0,0,100,100,0,0,3,2,0,2,55,55,{int(height*settings.portrait_safe_bottom) if portrait else 48},1',
           '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    def event(layer,start,end,style,text,margin=0):
        if end>start:lines.append(f'Dialogue: {layer},{stamp(start)},{stamp(end)},{style},,0,0,{margin},,'+r'{\fad(100,120)}'+ass_text(text))
    if settings.captions:
        for caption in story.captions:event(3,caption.startMs/1000,caption.endMs/1000,'Caption',caption.text)
    palette=json.loads((ROOT/'renderer/contracts/themes.json').read_text(encoding='utf8'))[story.theme]
    def color(hex_value):
        value=hex_value.lstrip('#');return '&H00'+value[4:6]+value[2:4]+value[:2]
    text='\n'.join(lines)+'\n'
    for before,after in [('&H00FFFFFF',color(palette['text'])),('&H00E2E8F0',color(palette['muted'])),('&H0045BBF5',color(palette['secondary']))]:text=text.replace(before,after)
    # Background/outline colors use the same palette as the animated explanations.
    background=color(palette['bg']);text=text.replace('&H00160D08',background).replace('&HB0160D08','&HB0'+background[4:]).replace('&H90160D08','&H90'+background[4:]).replace('&H20160D08','&H20'+background[4:])
    path.write_text(text,encoding='utf-8-sig')

def compose(story:Storyboard,orientation:str,resolution:int,out:Path,runner:Runner,settings:Settings,progress=lambda **kw:None) -> Path:
    """An animation-led edit: every scene moves; one image is an inset in that animation."""
    directory=out.parent/f'timeline-{orientation}';directory.mkdir(parents=True,exist_ok=True)
    source_hash=fingerprint(*[p for p in sorted((ROOT/'renderer/src').rglob('*')) if p.suffix in ('.ts','.tsx','.css')],ROOT/'renderer/contracts/themes.json')
    clips=[];segments=[]
    for scene in story.scenes:
        key=fingerprint(scene.model_dump(),orientation,resolution,story.theme,story.fps,story.seed,settings.portrait_safe_bottom,source_hash)
        clip=directory/f'{key}.mp4';clips.append(clip)
        if not clip.exists():segments.append({'start_frame':scene.start_frame,'end_frame':scene.end_frame,'output':str(clip.resolve())})
    if segments:
        request=directory/'request.json'
        write_json(request,{'storyboard':story.model_dump(),'orientation':orientation,'output':str(out.resolve()),'segments':segments,
                            'captions':False,'safe_bottom':settings.portrait_safe_bottom,'scale':resolution/720,'cancel_file':str(runner.cancel_file),
                            'camera_intensity':settings.camera_intensity,'quality_preset':settings.quality_preset,'broll_motion':settings.broll_density!='single'})
        finished=[0];last_update=[0.0];counts={item['output']:item['end_frame']-item['start_frame'] for item in segments};total=sum(counts.values())
        def update(line):
            try:data=json.loads(line)
            except ValueError:return
            if data.get('stage')=='segment_complete':finished[0]+=counts.get(data['output'],0)
            if data.get('stage') in ('frames','segment_complete'):
                now=monotonic()
                if now-last_update[0]<.5 and data.get('stage')!='segment_complete':return
                last_update[0]=now
                done=min(total,finished[0]+(data.get('rendered',0) if data.get('stage')=='frames' else 0))
                progress(stage='technical_frames',percent=done/max(1,total)*100,rendered=done,total=total)
        runner.run([binary('node'),str(ROOT/'renderer/scripts/render.mjs'),str(request.resolve())],cwd=ROOT/'renderer',on_line=update,timeout=24*3600)
    # All ranges use the same Remotion encoder, geometry and timebase.
    listing=directory/'concat.txt';listing.write_text(''.join(f"file '{clip.name}'\n" for clip in clips),encoding='utf8')
    partial=out.with_suffix('.partial.mp4')
    runner.run([binary('ffmpeg'),'-v','warning','-y','-f','concat','-safe','1','-i',str(listing),'-c','copy','-movflags','+faststart',str(partial)],timeout=600)
    partial.replace(out)
    captions=directory/'captions.ass';subtitles(story,orientation=='facebook',settings,captions)
    write_json(directory/'edit.json',{'renderer':'animation-timeline','orientation':orientation,'resolution':resolution,'clips':[clip.name for clip in clips],'image_insets':sum(bool(s.evidence) for s in story.scenes)})
    return captions
