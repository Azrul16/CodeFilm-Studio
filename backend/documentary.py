"""Resource-bounded image-led documentary editing with local FFmpeg/libass."""
from pathlib import Path
import json
from time import monotonic
from urllib.parse import urlparse
from .config import ROOT,binary
from .process import Runner
from .schemas import Storyboard,Settings
from .storage import fingerprint,write_json
from .editing import shots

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
        if scene.evidence:
            for shot,at in enumerate(range(scene.start_frame,scene.end_frame,story.fps*4)):
                image=scene.evidence[shot%len(scene.evidence)]
                source=urlparse(image.reference_url or image.source_url).hostname
                cutaway=at in (technical or set())
                until=min(end,(at+story.fps*4)/story.fps)
                if not cutaway:event(2,at/story.fps,until,'Title',scene.visual.props.title[:96]+('…' if len(scene.visual.props.title)>96 else ''))
                text=f'TECHNICAL ANIMATION / REFERENCE: {source}' if cutaway else f'SOURCE REFERENCE: {source}\nImage: {image.author[:70]} | {image.license}'
                event(2,at/story.fps,min(end,(at+story.fps*4)/story.fps),'Source',text,int(height*(settings.portrait_safe_bottom+.12)) if portrait else 130)
            excerpt=scene.evidence[0].reference_excerpt
            last_at=scene.start_frame+(scene.end_frame-scene.start_frame-1)//(story.fps*4)*(story.fps*4)
            if excerpt and last_at not in (technical or set()):event(2,max(start,end-2),end,'Quote','REFERENCE EXCERPT\n'+excerpt)
    palette=json.loads((ROOT/'renderer/contracts/themes.json').read_text(encoding='utf8'))[story.theme]
    def color(hex_value):
        value=hex_value.lstrip('#');return '&H00'+value[4:6]+value[2:4]+value[:2]
    text='\n'.join(lines)+'\n'
    for before,after in [('&H00FFFFFF',color(palette['text'])),('&H00E2E8F0',color(palette['muted'])),('&H0045BBF5',color(palette['secondary']))]:text=text.replace(before,after)
    # Background/outline colors use the same palette as the animated explanations.
    background=color(palette['bg']);text=text.replace('&H00160D08',background).replace('&HB0160D08','&HB0'+background[4:]).replace('&H90160D08','&H90'+background[4:]).replace('&H20160D08','&H20'+background[4:])
    path.write_text(text,encoding='utf-8-sig')

def compose(story:Storyboard,orientation:str,resolution:int,out:Path,runner:Runner,settings:Settings,progress=lambda **kw:None) -> Path:
    """Encode one short shot at a time; keep only encoded intermediates and one image in RAM."""
    directory=out.parent/f'documentary-{orientation}';directory.mkdir(parents=True,exist_ok=True)
    background=json.loads((ROOT/'renderer/contracts/themes.json').read_text(encoding='utf8'))[story.theme]['bg'].replace('#','0x')
    width,height=(resolution*16//9,resolution) if orientation=='youtube' else (resolution,resolution*16//9)
    try:
        runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','color=s=640x360:d=0.1','-c:v','h264_nvenc','-f','null','-'],timeout=30)
        codec=['-c:v','h264_nvenc','-preset','p4','-cq','20']
    except RuntimeError:codec=['-c:v','libx264','-preset','veryfast','-crf','20','-threads','2']
    clips=[];completed=0
    # Use animated technical explanations between reference images. One browser
    # renders all selected ranges sequentially, keeping memory bounded.
    cutaways={};segments=[]
    source_hash=fingerprint(*[p for p in sorted((ROOT/'renderer/src').rglob('*')) if p.suffix in ('.ts','.tsx','.css')],ROOT/'renderer/contracts/themes.json')
    for scene,start,count,technical in shots(story):
        if technical:
            key=fingerprint(scene.model_dump(exclude={'evidence'}),start,count,orientation,resolution,story.theme,story.fps,story.seed,settings.portrait_safe_bottom,source_hash)
            clip=directory/f'technical-{key}.mp4';cutaways[start]=clip
            if not clip.exists():segments.append({'start_frame':start,'end_frame':start+count,'output':str(clip.resolve())})
    if segments:
        motion=story.model_copy(deep=True)
        for scene in motion.scenes:scene.evidence=[]
        request=directory/'technical-request.json'
        write_json(request,{'storyboard':motion.model_dump(),'orientation':orientation,'output':str(out.resolve()),'segments':segments,
                            'captions':False,'safe_bottom':settings.portrait_safe_bottom,'scale':resolution/720,'cancel_file':str(runner.cancel_file)})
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
    for scene in story.scenes:
        runner.check()
        images=scene.evidence
        scene_images=[ROOT/'renderer/public'/image.asset for image in images] if images else [None]
        for index,start in enumerate(range(scene.start_frame,scene.end_frame,story.fps*4)):
            count=min(story.fps*4,scene.end_frame-start);image=scene_images[index%len(scene_images)]
            if start in cutaways:
                original=cutaways[start];clip=original.with_name(original.stem+'-normalized.mp4')
                if not clip.exists():
                    partial=clip.with_suffix('.partial.mp4')
                    runner.run([binary('ffmpeg'),'-v','warning','-y','-i',str(original),'-an','-vf','scale=in_range=auto:out_range=tv,format=yuv420p',*codec,'-video_track_timescale','90000',str(partial)],timeout=600)
                    partial.replace(clip)
                clips.append(clip);completed+=count
                progress(stage='frames',percent=completed/story.duration_frames*100,rendered=completed,total=story.duration_frames)
                continue
            key=fingerprint(image,count,width,height,story.fps,background,2)
            clip=directory/f'{key}.mp4'
            if not clip.exists():
                # Fit complete documents rather than cropping away supporting details.
                if images:
                    area_h=int(height*(.45 if orientation=='facebook' else .56));area_w=int(width*.9)
                    top=int(height*(.16 if orientation=='facebook' else .18))
                    canvas=f'scale={area_w}:{area_h}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:{top}+({area_h}-ih)/2:color={background},setsar=1'
                else:canvas=f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={background},setsar=1'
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
    captions=directory/'documentary.ass';subtitles(story,orientation=='facebook',settings,captions,set(cutaways))
    write_json(directory/'edit.json',{'renderer':'ffmpeg-documentary','orientation':orientation,'resolution':resolution,'clips':[clip.name for clip in clips]})
    return captions
