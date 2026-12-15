"""Resource-bounded image-led documentary editing with local FFmpeg/libass."""
from pathlib import Path
from urllib.parse import urlparse
from .config import ROOT,binary
from .process import Runner
from .schemas import Storyboard,Settings
from .storage import fingerprint,write_json
from .rendering import render

def ass_text(text:str) -> str:
    return text.replace('\\','＼').replace('{','｛').replace('}','｝').replace('\n',r'\N').replace('\r','')

def stamp(seconds:float) -> str:
    value=max(0,round(seconds*100));h,value=divmod(value,360000);m,value=divmod(value,6000);s,cs=divmod(value,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'

def subtitles(story:Storyboard,portrait:bool,settings:Settings,path:Path) -> None:
    width,height=(720,1280) if portrait else (1280,720)
    # Logical coordinates scale with the export; Unicode shaping uses local fonts.
    lines=['[Script Info]','ScriptType: v4.00+',f'PlayResX: {width}',f'PlayResY: {height}','WrapStyle: 0',
           '[V4+ Styles]','Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           f'Style: Caption,Noto Sans Bengali,32,&H00FFFFFF,&H000000FF,&H00160D08,&HB0160D08,1,0,0,0,100,100,0,0,3,2,0,2,55,55,{int(height*settings.portrait_safe_bottom) if portrait else 48},1',
           'Style: Title,Noto Sans Bengali,38,&H00FFFFFF,&H000000FF,&H00160D08,&H00160D08,1,0,0,0,100,100,0,0,1,2,0,7,55,55,40,1',
           'Style: Source,Noto Sans Bengali,18,&H00E2E8F0,&H000000FF,&H00160D08,&H90160D08,0,0,0,0,100,100,0,0,3,1,0,1,55,55,112,1',
           'Style: Quote,Noto Sans Bengali,22,&H0045BBF5,&H000000FF,&H00160D08,&H20160D08,1,0,0,0,100,100,0,0,3,2,0,5,90,90,0,1',
           '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    def event(layer,start,end,style,text,margin=0):
        if end>start:lines.append(f'Dialogue: {layer},{stamp(start)},{stamp(end)},{style},,0,0,{margin},,'+r'{\fad(100,120)}'+ass_text(text))
    if settings.captions:
        for caption in story.captions:event(3,caption.startMs/1000,caption.endMs/1000,'Caption',caption.text)
    for scene in story.scenes:
        start=scene.start_frame/story.fps;end=scene.end_frame/story.fps
        if scene.evidence:event(2,start,end,'Title',scene.visual.props.title[:96]+('…' if len(scene.visual.props.title)>96 else ''))
        if scene.evidence:
            for shot,at in enumerate(range(scene.start_frame,scene.end_frame,story.fps*4)):
                image=scene.evidence[shot%len(scene.evidence)]
                source=urlparse(image.reference_url or image.source_url).hostname
                text=f'SOURCE REFERENCE: {source}\nImage: {image.author[:70]} | {image.license}'
                event(2,at/story.fps,min(end,(at+story.fps*4)/story.fps),'Source',text,int(height*(settings.portrait_safe_bottom+.12)) if portrait else 130)
            excerpt=scene.evidence[0].reference_excerpt
            if excerpt:event(2,max(start,end-2),end,'Quote','REFERENCE EXCERPT\n'+excerpt)
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')

def compose(story:Storyboard,orientation:str,resolution:int,out:Path,runner:Runner,settings:Settings,progress=lambda **kw:None) -> Path:
    """Encode one short shot at a time; keep only encoded intermediates and one image in RAM."""
    directory=out.parent/f'documentary-{orientation}';directory.mkdir(parents=True,exist_ok=True)
    width,height=(resolution*16//9,resolution) if orientation=='youtube' else (resolution,resolution*16//9)
    try:
        runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','color=s=640x360:d=0.1','-c:v','h264_nvenc','-f','null','-'],timeout=30)
        codec=['-c:v','h264_nvenc','-preset','p4','-cq','20']
    except RuntimeError:codec=['-c:v','libx264','-preset','veryfast','-crf','20','-threads','2']
    clips=[];completed=0
    for scene in story.scenes:
        runner.check()
        images=scene.evidence
        if not images:
            # A technical still remains a truthful fallback when no licensed image matches.
            still=directory/f'{scene.id}.png'
            if not still.exists():render(story,orientation,720,still,runner,settings.model_copy(update={'captions':False}),still=True,frame=min(scene.end_frame-1,scene.start_frame+20))
            scene_images=[still]
        else:scene_images=[ROOT/'renderer/public'/image.asset for image in images]
        for index,start in enumerate(range(scene.start_frame,scene.end_frame,story.fps*4)):
            count=min(story.fps*4,scene.end_frame-start);image=scene_images[index%len(scene_images)]
            key=fingerprint(image,count,width,height,story.fps,1)
            clip=directory/f'{key}.mp4'
            if not clip.exists():
                # Fit complete documents rather than cropping away supporting details.
                if images:
                    area_h=int(height*(.45 if orientation=='facebook' else .56));area_w=int(width*.9)
                    top=int(height*(.16 if orientation=='facebook' else .18))
                    canvas=f'scale={area_w}:{area_h}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:{top}+({area_h}-ih)/2:color=0x080D16,setsar=1'
                else:canvas=f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=0x080D16,setsar=1'
                motion=f"zoompan=z='1+0.025*on/{max(1,count)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={count}:s={width}x{height}:fps={story.fps},format=yuv420p"
                partial=clip.with_suffix('.partial.mp4')
                args=[binary('ffmpeg'),'-v','warning','-y','-i',str(image),'-vf',canvas+','+motion,'-frames:v',str(count),'-an',*codec,'-pix_fmt','yuv420p','-video_track_timescale','90000',str(partial)]
                try:runner.run(args,timeout=600)
                except RuntimeError:
                    if 'h264_nvenc' not in codec:raise
                    codec=['-c:v','libx264','-preset','veryfast','-crf','20','-threads','2']
                    runner.run(args[:args.index('-c:v')]+codec+['-pix_fmt','yuv420p','-video_track_timescale','90000',str(partial)],timeout=600)
                partial.replace(clip)
            clips.append(clip);completed+=count
            progress(stage='frames',percent=completed/story.duration_frames*100,rendered=completed,total=story.duration_frames)
    listing=directory/'concat.txt';listing.write_text(''.join(f"file '{clip.name}'\n" for clip in clips),encoding='utf8')
    partial=out.with_suffix('.partial.mp4')
    runner.run([binary('ffmpeg'),'-v','warning','-y','-f','concat','-safe','1','-i',str(listing),'-c','copy','-movflags','+faststart',str(partial)],timeout=600)
    partial.replace(out)
    captions=directory/'documentary.ass';subtitles(story,orientation=='facebook',settings,captions)
    write_json(directory/'edit.json',{'renderer':'ffmpeg-documentary','orientation':orientation,'resolution':resolution,'clips':[clip.name for clip in clips]})
    return captions
