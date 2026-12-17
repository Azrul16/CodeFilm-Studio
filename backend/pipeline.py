"""Sequential, durable production stages. Checkpoints are content-addressed."""
import json
import re
from pathlib import Path
import shutil
import sys
from .config import ROOT,binary
from . import storage as db
from .schemas import Settings,Storyboard,Caption,Visual,output_dimensions
from .process import Runner
from .text import analyze,align,group_captions,subtitle_text
from .audio import prepare,mix,decoded_duration
from .director import direct,unload
from .research import research
from .rendering import render,mux
from .quality import validate
from .qa import inspect_and_correct
from .evidence import collect as collect_evidence,attach as attach_evidence
from .presenter import attach_presenter
from .editing import edit_timeline
from .documentary import compose as compose_documentary
from .review import review

AUDIO_VERSION=5
DIRECTOR_VERSION=7
RENDERER_VERSION=4

def execute(job_id:str):
    with db.connect() as connection:
        job=dict(connection.execute('SELECT * FROM jobs WHERE id=?',(job_id,)).fetchone())
        project=dict(connection.execute('SELECT * FROM projects WHERE id=?',(job['project_id'],)).fetchone())
    pid=project['id'];base=db.project_dir(pid);options=json.loads(job['options']);settings=Settings.model_validate(options['settings'])
    preview=options.get('preview',False)
    runner=Runner(base/'checkpoints'/f'cancel-{job_id}',base/'logs'/f'{job_id}.log')
    script=(base/'input/script.txt').read_text(encoding='utf8');original=next((base/'input').glob('voiceover-original.*'))
    for directory in ('audio','transcript','storyboard','research','generated/previews','generated/graphics','output','checkpoints'):(base/directory).mkdir(parents=True,exist_ok=True)
    def stage(name,percent=0,**extra):runner.check();db.event(job_id,name,percent,**extra)
    def checkpoint(name,key,action):
        path=base/'checkpoints'/f'{name}.json';cached=db.read_json(path)
        required={'audio':[base/'audio/narration-clean.wav',base/'audio/transcription.wav'],
                  'transcription':[base/'transcript/transcript.json']}.get(name,[])
        if cached and cached.get('key')==key and all(p.is_file() for p in required):
            stage(name,100,message='Reused verified input checkpoint');return cached['result']
        result=action();db.write_json(path,{'key':key,'result':result});return result
    if shutil.disk_usage(base).free<2*1024**3:raise RuntimeError('At least 2 GiB free space is required before production')
    stage('script_analysis');analysis=analyze(script);db.write_json(base/'storyboard/analysis.json',analysis)
    denoiser=ROOT/'models/audio/std.rnnn'
    audio_key=db.fingerprint(original,settings.model_dump(include={'noise_reduction','noise_strength','enhance_voice','deess','loudness','peak','voice_profile'}),db.fingerprint(denoiser) if denoiser.exists() else 'adaptive_fft',AUDIO_VERSION)
    stage('audio_processing');audio=checkpoint('audio',audio_key,lambda:prepare(original,base/'audio',settings,runner))
    # Repair old cached metadata too, without decoding or transcribing again.
    duration=decoded_duration(base/'audio/narration-clean.wav',runner)
    if audio['duration_seconds']!=duration:
        audio['source_duration_estimate']=audio['duration_seconds'];audio['duration_seconds']=duration
        db.write_json(base/'checkpoints/audio.json',{'key':audio_key,'result':audio})
    estimated=max(2*1024**3,int(duration*(settings.resolution/720)**2*350000*len(settings.outputs)))
    if shutil.disk_usage(base).free<estimated:raise RuntimeError(f'Insufficient storage for conservative render estimate ({estimated/1024**3:.1f} GiB needed)')
    stage('transcription')
    transcript_path=base/'transcript/transcript.json'
    model=settings.whisper_model
    if model=='auto':
        bengali=len(re.findall('[\u0980-\u09ff]',script))>len(re.findall('[A-Za-z]',script))
        model='bengali-ctc' if bengali and (ROOT/'models/bengali-indicconformer/indicconformer-bn.int8.onnx').exists() else 'base'
    def speech():
        if not settings.transcription:return {'words':[],'warnings':['Transcription disabled: sentence timings are approximate.']}
        def line(value):
            try:data=json.loads(value);stage('transcription',data['seconds']/max(.01,data['duration'])*100)
            except (ValueError,KeyError):pass
        try:
            args=[sys.executable,'-m','backend.transcribe',str(base/'audio/transcription.wav'),str(transcript_path),'--model',model,'--script-file',str(base/'input/script.txt')]
            if settings.offline:args.append('--offline')
            runner.run(args,cwd=ROOT,on_line=line,timeout=7200)
            return db.read_json(transcript_path)
        except RuntimeError as exc:
            return {'words':[],'warnings':[f'Speech recognition unavailable; approximate sentence timing: {str(exc)[-500:]}']}
    transcript=checkpoint('transcription',db.fingerprint(audio_key,model,script[:300],settings.transcription,settings.offline,3),speech)
    db.write_json(transcript_path,transcript)
    stage('alignment');alignment=align(script,transcript.get('words',[]),duration);alignment['warnings']+=transcript.get('warnings',[])
    db.write_json(base/'transcript/alignment.json',alignment)
    stage('research')
    sources=research(analysis['entities'][:3],base/'research',settings.offline,check=runner.check) if settings.research else {'sources':[],'warnings':['Research disabled; narration claims not independently verified.']}
    db.write_json(base/'research/sources.json',sources)
    evidence={'assets':[],'sources':[],'warnings':[]}
    if settings.image_search and settings.visual_mode=='documentary':
        stage('reference_images')
        evidence=collect_evidence(pid,script,base/'research/evidence',settings.offline,check=runner.check)
    stage('creative_direction')
    def planning():
        try:return direct(pid,script,alignment,settings,duration,base/'storyboard',runner.check,sources=sources['sources']).model_dump()
        finally:unload(settings.model);unload('qwen3:1.7b')
    plan_key=db.fingerprint(script,alignment,settings.model_dump(include={'ai','model','fps','theme'}),[(s['id'],s['content_hash']) for s in sources['sources']],DIRECTOR_VERSION)
    approved=bool(options.get('approved',False))
    if approved and (base/'storyboard/scenes.json').is_file():
        story=Storyboard.model_validate(db.read_json(base/'storyboard/scenes.json'))
    else:
        story=Storyboard.model_validate(checkpoint('storyboard',plan_key,planning))
        overrides=db.read_json(base/'storyboard/overrides.json',{})
        for scene in story.scenes:
            if scene.id in overrides:
                override=overrides[scene.id];scene.visual=Visual.model_validate(override.get('visual',override))
                if override.get('mode')=='motion':scene.purpose='manual_graphic'
        story.captions=group_captions(story.captions);story.warnings+=sources['warnings']+audio.get('warnings',[])
        broll_limit=1 if settings.render_engine=='hyperframes' else {'single':1,'balanced':4,'rich':8}[settings.broll_density]
        attach_evidence(story,evidence,base/'research/evidence',max_images=broll_limit)
    attach_presenter(story,base/'audio/narration-clean.wav',settings)
    qa_report=inspect_and_correct(story,settings)
    db.write_json(base/'output/preflight_qa.json',qa_report)
    db.write_json(base/'storyboard/scenes.json',story.model_dump());db.artifact(pid,base/'storyboard/scenes.json','storyboard')
    db.artifact(pid,base/'research/sources.json','sources')
    stage('subtitles');(base/'subtitles').mkdir(exist_ok=True)
    for extension in ('srt','vtt'):
        path=base/'subtitles'/f'captions.{extension}';path.write_text(subtitle_text(story.captions,extension=='vtt'),encoding='utf8');db.artifact(pid,path,'subtitles')
    stage('audio_mix');mix(base/'audio',settings,duration,runner,story.scenes)
    for name,kind in [('narration-reference.wav','voice_reference'),('narration-clean.wav','audio_preview'),('final-mix.wav','audio_mix'),('music-bed.wav','music_stem'),('effects.wav','sfx_stem')]:
        if (base/'audio'/name).is_file():db.artifact(pid,base/'audio'/name,kind)
    timeline=edit_timeline(story,settings,db.read_json(base/'audio/audio-cues.json',[]))
    db.write_json(base/'storyboard/edit-timeline.json',timeline);db.artifact(pid,base/'storyboard/edit-timeline.json','timeline')
    db.write_json(base/'output/image-credits.json',evidence);db.artifact(pid,base/'output/image-credits.json','credits')
    review_report=review(script,sources['sources']+evidence['sources'],[c.model_dump() for c in story.captions])
    db.write_json(base/'output/review.json',review_report);db.artifact(pid,base/'output/review.json','review')
    for asset in evidence['assets']:db.artifact(pid,base/'research/evidence'/asset['file'],'reference_image')
    if settings.review_mode and not approved:
        stage('awaiting_approval',100,message='Storyboard ready for review; edit scenes or approve to render.')
        return 'awaiting_approval'
    renderer_sources=[(str(p.relative_to(ROOT/'renderer')),db.fingerprint(p)) for p in sorted((ROOT/'renderer/src').glob('**/*')) if p.suffix in ('.ts','.tsx','.css')]
    renderer_sources.extend((p.name,db.fingerprint(p)) for p in (ROOT/'backend/documentary.py',ROOT/'backend/rendering.py',ROOT/'backend/hyperframes.py',ROOT/'backend/editing.py',ROOT/'renderer/contracts/themes.json'))
    shared_render_key=db.fingerprint(story.model_dump(),settings.model_dump(),base/'audio/final-mix.wav',renderer_sources,RENDERER_VERSION)
    reports=[]
    documentary=settings.render_engine=='hyperframes' or (settings.visual_mode=='documentary' and any(scene.evidence for scene in story.scenes))
    for orientation in settings.outputs:
        if not documentary:
            stage(f'{orientation}_preview')
            preview_targets=[{'frame':min(s.end_frame-1,s.start_frame+max(1,min(35,(s.end_frame-s.start_frame)//2))),
                              'output':str(base/'generated/previews'/f'{orientation}-{s.id}.png')} for s in story.scenes]
            request=base/'generated/previews'/f'{orientation}-scenes-request.json'
            db.write_json(request,{'storyboard':story.model_dump(),'orientation':orientation,'output':str(base/'generated/previews/unused.png'),
                                   'frames':preview_targets,'scale':.5,'captions':settings.captions,'safe_bottom':settings.portrait_safe_bottom,
                                   'camera_intensity':settings.camera_intensity,'quality_preset':settings.quality_preset,'broll_motion':settings.broll_density!='single','cancel_file':str(runner.cancel_file)})
            runner.run([binary('node'),str(ROOT/'renderer/scripts/render.mjs'),str(request)],cwd=ROOT/'renderer',timeout=7200)
            for target in preview_targets:db.artifact(pid,Path(target['output']),'scene_preview')
            thumb=base/'generated/previews'/f'{orientation}.png'
            render(story,orientation,720,thumb,runner,settings,still=True)
            db.artifact(pid,thumb,'preview')
        resolution=720 if (preview or settings.quality_preset=='draft') else settings.resolution
        final=base/'output'/f'{orientation}_{resolution}{"_preview" if preview else ""}.mp4'
        render_key=db.fingerprint(shared_render_key,resolution,orientation)
        cache=base/'checkpoints'/f'render-{orientation}-{resolution}.json'
        previous=db.read_json(cache)
        if not previous or previous['key']!=render_key or not final.exists():
            stage(f'{orientation}_render')
            intermediate=base/'generated'/f'{orientation}-silent.mp4'
            progress=lambda **data:stage(f'{orientation}_'+{'bundle':'bundle','technical_frames':'technical_animation'}.get(data.get('stage'),'render'),data.get('percent',0),rendered=data.get('rendered',0),total=data.get('total',story.duration_frames))
            subtitles_file=None
            if settings.render_engine=='hyperframes':
                from .documentary import subtitles
                render(story,orientation,resolution,intermediate,runner,settings,progress=progress)
                subtitles_file=base/'generated'/f'{orientation}-captions.ass'
                subtitles(story,orientation=='facebook',settings,subtitles_file)
            elif documentary:
                subtitles_file=compose_documentary(story,orientation,resolution,intermediate,runner,settings,progress)
            else:render(story,orientation,resolution,intermediate,runner,settings,progress=progress)
            if final.exists() and previous and previous.get('report',{}).get('passed'):
                history=base/'output/history';history.mkdir(exist_ok=True)
                archived=history/f'{final.stem}-{previous["key"][:10]}-{db.identifier()[:6]}.mp4'
                final.replace(archived);db.artifact(pid,archived,'video_history')
            stage(f'{orientation}_encoding');encoder=mux(intermediate,base/'audio/final-mix.wav',final,runner,subtitles_file)
            stage(f'{orientation}_validation')
            w,h=output_dimensions(orientation,resolution)
            report=validate(final,w,h,settings.fps,duration,runner);report['encoder']=encoder
            if not report['passed']:
                db.write_json(base/'output/quality_report.json',{'passed':False,'outputs':[report]})
                final.replace(final.with_name(f'{final.stem}-invalid-{db.identifier()[:6]}.mp4'))
                raise RuntimeError(f'{orientation} output failed quality checks: {report["checks"]}; timing: {report["timing"]}')
            db.write_json(cache,{'key':render_key,'report':report})
            intermediate.unlink(missing_ok=True)
        else:report=previous['report'];stage(f'{orientation}_render',100,message='Reused validated render checkpoint')
        reports.append(report);db.artifact(pid,final,'video')
        if documentary:
            stage(f'{orientation}_preview')
            # Previews come from the finished video, including its exact captions.
            for scene in story.scenes:
                frame=min(scene.end_frame-1,scene.start_frame+35)
                image=base/'generated/previews'/f'{orientation}-{scene.id}.png'
                runner.run([binary('ffmpeg'),'-v','error','-y','-ss',str(frame/story.fps),'-i',str(final),'-frames:v','1','-vf','scale=640:-2',str(image)],timeout=120)
                db.artifact(pid,image,'scene_preview')
            thumb=base/'generated/previews'/f'{orientation}.png'
            shutil.copy2(base/'generated/previews'/f'{orientation}-{story.scenes[0].id}.png',thumb)
            db.artifact(pid,thumb,'preview')
    stage('publishing_metadata')
    thumbnail=base/'output/thumbnail.png';shutil.copy2(base/'generated/previews'/f'{settings.outputs[0]}.png',thumbnail)
    # Always generate a landscape thumbnail, regardless of selected output orientation.
    if documentary and 'youtube' in settings.outputs:
        runner.run([binary('ffmpeg'),'-v','error','-y','-ss','1','-i',str(base/'output'/f'youtube_{resolution}{"_preview" if preview else ""}.mp4'),'-frames:v','1','-vf','scale=1280:720',str(thumbnail)],timeout=120)
    else:render(story,'youtube',720,thumbnail,runner,settings,still=True)
    metadata={'title':story.title,'description':script,'hashtags':['Technology','TechMotionStudio'],'chapters':[{'seconds':s.start_frame/story.fps,'title':s.visual.props.title} for s in story.scenes],
              'references':sources['sources']+evidence['sources'],'image_credits':[{'title':a['title'],'source_url':a['source_url'],'author':a['author'],'license':a['license'],'license_url':a.get('license_url','')} for a in evidence['assets']],
              'thumbnail_instructions':{'focal_component':story.scenes[0].visual.component,'title':story.title},'warnings':story.warnings}
    db.write_json(base/'output/youtube_metadata.json',metadata)
    (base/'output/facebook_caption.txt').write_text(story.title+'\n\n'+script,encoding='utf8')
    db.write_json(base/'output/quality_report.json',{'passed':all(r['passed'] for r in reports) and qa_report['passed'],'outputs':reports,'preflight_qa':qa_report,'warnings':story.warnings,'alignment_confidence':alignment['confidence']})
    for filename,kind in [('thumbnail.png','thumbnail'),('youtube_metadata.json','metadata'),('facebook_caption.txt','metadata'),('quality_report.json','quality')]:db.artifact(pid,base/'output'/filename,kind)
    stage('completed',100)
