"""Local HTML/GSAP renderer. Only explicitly implemented registry templates run."""
from html import escape
import json
import math
import os
from pathlib import Path
import shutil
from .config import ROOT,binary
from .schemas import Storyboard,Settings
from .storage import write_json

VERSION='0.10.46'
SUPPORTED=('title','conclusion','network','dns','api','pipeline','timeline','packet','app_interface','database','function_call','http_lifecycle','architecture','flowchart','stack')


def environment():
    profile=ROOT/'.runtime/hyperframes-profile'
    profile.mkdir(parents=True,exist_ok=True)
    browser=json.loads((ROOT/'.runtime/chromium/browser.json').read_text(encoding='utf8'))
    return {'USERPROFILE':str(profile),'HOME':str(profile),'APPDATA':str(profile/'AppData/Roaming'),
            'LOCALAPPDATA':str(profile/'AppData/Local'),'HYPERFRAMES_NO_TELEMETRY':'1','HYPERFRAMES_NO_UPDATE_CHECK':'1',
            'HYPERFRAMES_SKIP_SKILLS':'1','CI':'1','HYPERFRAMES_BROWSER_PATH':str(ROOT/'.runtime/chromium'/browser['executable']),
            'HYPERFRAMES_CACHE_DIR':str(ROOT/'.cache/hyperframes'),
            'PATH':os.pathsep.join([str(ROOT/'.runtime/node'),str(ROOT/'.runtime/ffmpeg'),os.environ.get('PATH','')])}


def command(*args):
    entry=ROOT/'renderer/node_modules/hyperframes/bin/hyperframes.mjs'
    package=entry.parent.parent/'package.json'
    if not entry.exists():raise RuntimeError('HyperFrames is not installed. Run scripts/install_hyperframes.py or choose Remotion.')
    if json.loads(package.read_text(encoding='utf8'))['version']!=VERSION:raise RuntimeError('HyperFrames version differs from the verified pin; run scripts/install_hyperframes.py')
    return [binary('node'),str(entry),*map(str,args)]


def build(story:Storyboard,orientation:str,resolution:int,directory:Path,settings:Settings):
    unsupported=[f'{s.id}: {s.visual.component}' for s in story.scenes if s.visual.component not in SUPPORTED or s.overlays]
    if unsupported:raise ValueError('HyperFrames native templates do not cover this plan ('+', '.join(unsupported)+'). Choose Remotion for the complete 100-template catalog.')
    if sum(len(s.evidence) for s in story.scenes)>1:raise ValueError('Only one contextual image is allowed per video')
    directory.mkdir(parents=True,exist_ok=True)
    assets=directory/'assets';fonts=assets/'fonts';fonts.mkdir(parents=True,exist_ok=True)
    gsap=ROOT/'renderer/node_modules/gsap/dist/gsap.min.js'
    if not gsap.is_file():raise RuntimeError('Local GSAP is missing; run scripts/install_hyperframes.py')
    shutil.copy2(gsap,assets/'gsap.min.js')
    for name in ('inter-latin-700-normal.ttf','noto-sans-bengali.ttf'):
        shutil.copy2(ROOT/'renderer/public/fonts'/name,fonts/name)
    portrait=orientation=='facebook'
    w,h={'youtube':(1280,720),'facebook':(720,1280),'square':(720,720),'ultrawide':(1680,720)}.get(orientation,(1280,720))
    scale=resolution/720
    palette=json.loads((ROOT/'renderer/contracts/themes.json').read_text(encoding='utf8'))[story.theme]
    hosts=[];duration=story.duration_frames/story.fps
    # The CLI uses ceil(duration * fps). Round the decimal down one ULP so
    # a fractional duration such as 31/30 cannot create an extra frame.
    render_duration=math.nextafter(duration,0)
    for scene in story.scenes:
        sid=scene.id;length=(scene.end_frame-scene.start_frame)/story.fps
        hosts.append(f'<div id="{sid}" class="clip" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{scene.start_frame/story.fps}" data-duration="{length}" data-track-index="1" data-track-kind="graphics" data-width="{round(w*scale)}" data-height="{round(h*scale)}"></div>')
        title=escape(scene.visual.props.title);labels=scene.visual.props.labels[:6] or [scene.visual.props.title]
        if scene.visual.component=='http_lifecycle':labels=['DNS','Connect','TLS','Request','Response','Render']
        nodes=[];tweens=[];has_image=bool(scene.evidence)
        x0,x1=(500,800) if has_image else (540,1100)
        for i,label in enumerate(labels):
            x=(210 if has_image else 360) if portrait else x0+(x1-x0)*i/max(1,len(labels)-1)
            y=285+i*440/max(1,len(labels)-1) if portrait else 340
            bw=(220 if has_image else 360) if portrait else min(180,(x1-x0)/max(1,len(labels)-1)*.8)
            bw=max(100,bw);bh=70
            if i:
                px=(210 if has_image else 360) if portrait else x0+(x1-x0)*(i-1)/max(1,len(labels)-1)
                py=285+(i-1)*440/max(1,len(labels)-1) if portrait else 340
                if portrait:py+=bh/2;y_edge=y-bh/2;x_edge=x
                else:px+=bw/2;x_edge=x-bw/2;y_edge=y
                nodes.append(f'<path d="M{px} {py} L{x_edge} {y_edge}" stroke="{palette["muted"]}" stroke-width="3"/><circle id="{sid}-packet-{i}" cx="{px}" cy="{py}" r="7" fill="{palette["secondary"]}"/>')
                tweens.append(f"tl.fromTo('#{sid}-packet-{i}',{{attr:{{cx:{px},cy:{py}}}}},{{attr:{{cx:{x_edge},cy:{y_edge}}},duration:1.6,ease:'none',repeat:{max(0,int(length/1.6))}}},0);")
            nodes.append(f'<g id="{sid}-node-{i}"><rect x="{x-bw/2}" y="{y-bh/2}" width="{bw}" height="{bh}" rx="12" fill="{palette["panel"]}" stroke="{palette["accent"]}"/><foreignObject x="{x-bw/2+8}" y="{y-bh/2+4}" width="{bw-16}" height="{bh-8}"><div xmlns="http://www.w3.org/1999/xhtml" style="height:100%;display:flex;align-items:center;justify-content:center;text-align:center;font-size:20px;overflow-wrap:anywhere">{escape(label)}</div></foreignObject></g>')
            tweens.append(f"tl.fromTo('#{sid}-node-{i}',{{opacity:0}},{{opacity:1,duration:.25}},{min(length/3,i*.12)});")
        image=''
        if has_image:
            source=ROOT/'renderer/public'/scene.evidence[0].asset
            if not source.resolve().is_relative_to((ROOT/'renderer/public/jobs').resolve()) or not source.is_file():raise ValueError('Invalid reference image path')
            shutil.copy2(source,assets/source.name)
            start=round(story.fps*.65)/story.fps;end=min(length-.4,start+4)
            if end>start:
                image=f'<div id="{sid}-image" class="clip" data-start="{start}" data-duration="{end-start}" data-track-index="2" style="position:absolute;right:7%;top:{43 if portrait else 31}%;width:{32 if portrait else 24}%;height:{18 if portrait else 30}%;background:{palette["panel"]};border:1px solid {palette["accent"]};border-radius:14px;padding:8px"><img src="assets/{source.name}" style="width:100%;height:100%;object-fit:contain"/></div>'
        title_width=580 if portrait else 330
        contents=f'<h1 id="{sid}-title" style="position:absolute;left:7%;top:{8 if portrait else 27}%;width:{title_width}px;font-size:{46 if portrait else 44}px;line-height:1.2;overflow-wrap:anywhere">{title}</h1><svg viewBox="0 0 {w} {h}" style="position:absolute;inset:0;width:100%;height:100%">'+''.join(nodes)+'</svg>'+image
        script=f"const tl=gsap.timeline({{paused:true}});tl.fromTo('#{sid}-title',{{opacity:0,y:12}},{{opacity:1,y:0,duration:Math.min(.3,{length}/3)}},0);"+''.join(tweens)+f"window.__timelines=window.__timelines||{{}};window.__timelines['{sid}']=tl;"
        (directory/'compositions').mkdir(exist_ok=True)
        (directory/f'compositions/{sid}.html').write_text(f'<template><style>#root{{position:absolute;inset:0;color:{palette["text"]}}}h1{{margin:0}}svg{{overflow:visible}}</style><div id="root" data-composition-id="{sid}" data-width="{round(w*scale)}" data-height="{round(h*scale)}"><div style="position:absolute;width:{w}px;height:{h}px;transform:scale({scale});transform-origin:top left">{contents}</div></div><script>{script}</script></template>',encoding='utf8')
    font_css="@font-face{font-family:Inter;src:url('assets/fonts/inter-latin-700-normal.ttf')}@font-face{font-family:Bengali;src:url('assets/fonts/noto-sans-bengali.ttf')}"
    html=f'<!doctype html><html><head><meta charset="utf-8"><script src="assets/gsap.min.js"></script><style>{font_css}*{{box-sizing:border-box}}html,body{{margin:0;width:{round(w*scale)}px;height:{round(h*scale)}px;overflow:hidden;background:{palette["bg"]};font-family:Inter,Bengali,sans-serif;font-weight:700}}</style></head><body><div id="main" data-composition-id="main" data-start="0" data-duration="{duration}" data-width="{round(w*scale)}" data-height="{round(h*scale)}">'+''.join(hosts)+f'<div style="position:absolute;left:7%;right:7%;top:4%;height:3px;background:{palette["muted"]}44"><div id="story-progress" style="height:100%;background:{palette["accent"]}"></div></div></div><script>window.__timelines=window.__timelines||{{}};window.__timelines.main=gsap.timeline({{paused:true}}).fromTo("#story-progress",{{scaleX:0,transformOrigin:"left center"}},{{scaleX:1,duration:{duration},ease:"none"}},0);</script></body></html>'
    html=html.replace(f'data-duration="{duration}" data-width=',f'data-duration="{render_duration}" data-fps="{story.fps}" data-width=')
    (directory/'index.html').write_text(html,encoding='utf8')
    write_json(directory/'hyperframes.json',{'paths':{'assets':'assets','compositions':'compositions'},'media':{'autoProxy':False}})
    return directory


def render(story,orientation,resolution,out,runner,settings,progress=lambda **kw:None,still=False,frame=30):
    directory=build(story,orientation,resolution,out.parent/f'hyperframes-{orientation}-{resolution}',settings)
    env=environment()
    if still:
        snapshots=directory/'stills'
        runner.run(command('snapshot','--at',min(frame,story.duration_frames-1)/story.fps,'--no-end','--output',snapshots,'--no-browser-gpu','--json'),cwd=directory,env=env,timeout=300)
        candidates=sorted(snapshots.glob('*.png'))
        if not candidates:raise RuntimeError('HyperFrames snapshot did not produce a PNG')
        shutil.copy2(candidates[0],out);return out
    partial=out.with_suffix('.partial.mp4')
    runner.run(command('check','--json'),cwd=directory,env=env,timeout=600)
    runner.run(command('render','--output',partial,'--fps',story.fps,'--quality','delivery','--workers','1','--no-browser-gpu','--json'),cwd=directory,env=env,timeout=24*3600)
    if not partial.is_file() or not partial.stat().st_size:raise RuntimeError('HyperFrames did not produce an MP4')
    from .audio import probe
    video=next(s for s in probe(partial,runner)['streams'] if s['codec_type']=='video')
    if int(video.get('nb_frames') or round(float(video['duration'])*story.fps))!=story.duration_frames:
        raise RuntimeError('HyperFrames frame count differs from the validated scene plan')
    partial.replace(out)
    progress(stage='frames',percent=100,rendered=story.duration_frames,total=story.duration_frames)
    return out
