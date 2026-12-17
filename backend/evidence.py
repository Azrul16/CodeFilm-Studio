"""Licensed reference imagery plus traceable source excerpts, never invented proof."""
from datetime import datetime,timezone
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlencode,urlparse
from urllib.robotparser import RobotFileParser
import httpx
from .config import ROOT
from .research import fetch,fetch_bytes
from .storage import read_json,write_json
from .schemas import Storyboard,EvidenceImage
from .text import analyze

TOPICS=[
 (r'\bDNS\b|ডিএনএস|ডোমেইন','Domain Name System','https://www.rfc-editor.org/rfc/rfc1034.html'),
 (r'\bHTTPS?\b|এইচটিটিপি','HTTP','https://www.rfc-editor.org/rfc/rfc9110.html'),
 (r'JavaScript|জাভাস্ক্রিপ্ট','JavaScript','https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide'),
 (r'\bHTML\b|এইচটিএমএল','HTML','https://developer.mozilla.org/en-US/docs/Web/HTML'),
 (r'\bCSS\b|সিএসএস','CSS','https://developer.mozilla.org/en-US/docs/Web/CSS'),
 (r'browser|ব্রাউজার','Web browser','https://developer.mozilla.org/en-US/docs/Learn_web_development/Getting_started/Web_standards/How_the_web_works'),
 (r'server|সার্ভার','Web server','https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_web_server'),
 (r'CPU|processor|প্রসেসর','Central processing unit',''),
 (r'GPU|গ্রাফিক্স','Graphics processing unit',''),
 (r'neural|নিউরাল|কৃত্রিম বুদ্ধিমত্তা','Artificial neural network',''),
 (r'Flutter|ফ্লাটার','Flutter software','https://docs.flutter.dev/'),
 (r'Docker|ডকার','Docker software','https://docs.docker.com/'),
 (r'Kubernetes','Kubernetes','https://kubernetes.io/docs/concepts/'),
 (r'fiber|optic|cable|ফাইবার|নেটওয়ার্ক|network|Internet|ইন্টারনেট','Internet infrastructure',''),
 (r'database|SQL|ডেটাবেস','Database',''),
 (r'cloud|data\s*center|ডেটা\s*সেন্টার|ক্লাউড','Data center',''),
 (r'code|Python|programming|সফটওয়্যার|কোড','Software engineering',''),
]

def plain(value:str) -> str:
    return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',value))).strip()

def synthetic_image(text:str) -> bool:
    return bool(re.search(r'dall.?e|midjourney|stable diffusion|AI[- ]generated|AI[- ]created|artificially generated|generative AI|synthetic photogra',text,re.I))

def topics(text:str) -> list[tuple[str,str]]:
    selected=[(title,url) for pattern,title,url in TOPICS if re.search(pattern,text,re.I)]
    return selected or [(word,'') for word in analyze(text)['entities'][:3]]

def allowed_license(name:str,url:str) -> bool:
    value=name.casefold();link=url.casefold()
    return (value in ('public domain','cc0','cc-zero','cc0 1.0') or
            (value.startswith(('cc by ','cc by-sa ')) and 'creativecommons.org/licenses/' in link))

def image_extension(data:bytes) -> str:
    if data.startswith(b'\x89PNG\r\n\x1a\n'):return 'png'
    if data.startswith(b'\xff\xd8\xff'):return 'jpg'
    if data.startswith(b'RIFF') and data[8:12]==b'WEBP':return 'webp'
    raise ValueError('Only raster PNG/JPEG/WebP evidence images are accepted')

class CommonsProvider:
    def search(self,query:str) -> list[dict]:
        queries={'Domain Name System':'DNS resolution diagram','HTTP':'HTTP request response diagram',
                 'JavaScript':'JavaScript source code screenshot','HTML':'HTML source code screenshot',
                 'CSS':'CSS style sheet','Web browser':'web browser address bar screenshot',
                 'Web server':'server racks data center photograph',
                 'Central processing unit':'microprocessor silicon die photograph',
                 'Graphics processing unit':'graphics card gpu circuit board photograph',
                 'Artificial neural network':'artificial neural network diagram',
                 'Internet infrastructure':'fiber optic network cables photograph',
                 'Data center':'server farm data center aisle photograph',
                 'Database':'database schema server room photograph',
                 'Software engineering':'computer monitor source code photograph'}
        params={'action':'query','format':'json','generator':'search','gsrsearch':queries.get(query,query),'gsrnamespace':6,
                'gsrlimit':6,'prop':'imageinfo','iiprop':'url|extmetadata|mime|size','iiurlwidth':1280,
                'iiextmetadatafilter':'LicenseShortName|LicenseUrl|Artist|Credit|ImageDescription'}
        result=json.loads(fetch('https://commons.wikimedia.org/w/api.php?'+urlencode(params)))
        candidates=[]
        for page in result.get('query',{}).get('pages',{}).values():
            info=page.get('imageinfo',[{}])[0];meta=info.get('extmetadata',{})
            if re.search(r'statcounter|market share|benchmark|\berror\b|\blogo\b|\bicon\b|\bflag\b|AB Testing',page['title'],re.I):continue
            get=lambda key:plain(meta.get(key,{}).get('value',''))
            required={'Domain Name System':r'\bDNS\b|domain name',
                      'HTTP':r'\bHTTP\b|\bAjax\b|hypertext',
                      'JavaScript':r'JavaScript|ECMAScript',
                      'HTML':r'\bHTML\b|hypertext markup',
                      'CSS':r'\bCSS\b|style sheet',
                      'Web browser':r'browser|Firefox|Chrome|Opera|Chromium|address bar',
                      'Web server':r'server|datacenter|data center|rack'}
            context=re.sub(r'https?://\S+','',plain(page['title'])+' '+get('ImageDescription'))
            if synthetic_image(context):continue
            if query in required and not re.search(required[query],context,re.I):continue
            license_name=get('LicenseShortName');license_url=get('LicenseUrl')
            if not allowed_license(license_name,license_url):continue
            if info.get('mime') not in ('image/jpeg','image/png','image/svg+xml','image/webp'):continue
            original=info.get('url','')
            small_raster=info.get('mime') in ('image/jpeg','image/png','image/webp') and info.get('size',0)<8_000_000 and info.get('width',0)*info.get('height',0)<16_000_000
            url=original if small_raster else info.get('thumburl',original);host=urlparse(url).hostname
            if host not in ('upload.wikimedia.org','thumb.wikimedia.org'):continue
            candidates.append({'title':plain(page['title'].removeprefix('File:'))[:240],
                               'url':url,'source_url':info['descriptionurl'],'license':license_name,
                               'license_url':license_url,'author':get('Artist')[:240] or get('Credit')[:240],
                               'caption':get('ImageDescription')[:220]})
        # Deterministic ranking: topical diagrams and photographs before generic logos.
        words=set(queries.get(query,query).casefold().split())
        return sorted(candidates,key=lambda c:(-sum(w in c['title'].casefold() for w in words)-int('screenshot' in c['title'].casefold()),'logo' in c['title'].casefold(),c['title']))

def collect(project_id:str,script:str,directory:Path,offline:bool=False,provider=None,check=lambda:None) -> dict:
    directory.mkdir(parents=True,exist_ok=True);provider=provider or CommonsProvider()
    manifest=directory/'evidence.json';cached=read_json(manifest,{})
    cache_key=hashlib.sha256(('evidence-v6:'+script).encode()).hexdigest()
    if cached.get('script_hash')==cache_key and all((directory/a['file']).is_file() for a in cached.get('assets',[])) and cached.get('assets'):
        return cached
    assets=[];sources=[];warnings=[];robots={};seen=set()
    selected=topics(script)[:8]
    for topic,primary_url in selected:
        check()
        if offline:warnings.append(f'Offline: no cached evidence imagery for {topic}');continue
        reference={'topic':topic,'url':primary_url,'title':topic,'excerpt':'','claim_status':'reference_only'}
        if primary_url:
            try:
                host=urlparse(primary_url).netloc
                if host not in robots:
                    robot=RobotFileParser();robot.parse(fetch(f'https://{host}/robots.txt',200000).splitlines());robots[host]=robot
                if robots[host].can_fetch('TechMotionStudio',primary_url):
                    import trafilatura
                    content=trafilatura.extract(fetch(primary_url,3_000_000)) or ''
                    lines=[plain(line) for line in content.splitlines() if len(plain(line))>40]
                    terms=topic.casefold().split()
                    line=next((line for line in lines if any(word in line.casefold() for word in terms)), '')
                    reference['excerpt']=' '.join(line.split()[:20])[:220]
                    reference['retrieved_at']=datetime.now(timezone.utc).isoformat()
                    reference['content_hash']=hashlib.sha256(content.encode()).hexdigest()
                    sources.append(reference)
            except (httpx.HTTPError,ValueError,OSError) as exc:warnings.append(f'{topic}: primary reference unavailable ({type(exc).__name__})')
        try:
            for candidate in provider.search(topic)[:3]:
                check()
                if len(assets)>=12:break
                if not allowed_license(candidate['license'],candidate.get('license_url','')):continue
                if candidate['source_url'] in seen:continue
                try:
                    host=urlparse(candidate['url']).netloc
                    if host not in robots:
                        robot=RobotFileParser();robot.parse(fetch(f'https://{host}/robots.txt',500000).splitlines());robots[host]=robot
                    if not robots[host].can_fetch('TechMotionStudio',candidate['url']):continue
                    data,mime=fetch_bytes(candidate['url'],8_000_000,'image/png,image/jpeg,image/webp')
                    extension=image_extension(data);digest=hashlib.sha256(data).hexdigest();filename=f'{digest}.{extension}'
                    (directory/filename).write_bytes(data)
                    asset={**candidate,'topic':topic,'file':filename,'hash':digest,'reference':reference,'retrieved_at':datetime.now(timezone.utc).isoformat()}
                    assets.append(asset);seen.add(candidate['source_url'])
                except (httpx.HTTPError,ValueError,OSError) as exc:warnings.append(f'{topic}: image unavailable ({type(exc).__name__}: {str(exc)[:100]})')
                if len([a for a in assets if a['topic']==topic])>=2:break
        except (httpx.HTTPError,ValueError,OSError,KeyError) as exc:warnings.append(f'{topic}: image search unavailable ({type(exc).__name__})')
        if len(assets)>=12:break
    result={'script_hash':cache_key,'assets':assets,'sources':sources,'warnings':warnings,
            'notice':'Images are reference material, not automatic proof. Source excerpts and licensing are retained for review.'}
    write_json(manifest,result);return result

def attach(story:Storyboard,collected:dict,directory:Path,max_images:int=1) -> None:
    destination=ROOT/'renderer/public/jobs'/story.project_id/'evidence';destination.mkdir(parents=True,exist_ok=True)
    for scene in story.scenes:scene.evidence=[]
    choices=[]
    for index,scene in enumerate(story.scenes[1:-1],1):
        if scene.purpose=='manual_graphic' or scene.end_frame-scene.start_frame<story.fps*2:continue
        titles={title for title,_ in topics(scene.narration)}
        for asset in collected.get('assets',[]):
            if max_images==1 and asset['topic'] not in titles:continue
            topic_match=10 if asset['topic'] in titles else 0
            if max_images>1 and not topic_match and not collected.get('assets'):continue
            score=topic_match+(3 if scene.visual.component in ('dns','hardware','gpu','architecture','database','server_rack','network') else 1)
            if 'photo' in asset['title'].casefold() or 'server' in asset['title'].casefold() or 'diagram' in asset['title'].casefold():score+=2
            choices.append((score,-index,scene,asset))
    used_scenes=set();used_files=set();attached=0
    for _,_,scene,asset in sorted(choices,key=lambda item:(item[0],item[1]),reverse=True):
        if attached>=max(1,max_images):break
        if scene.id in used_scenes or asset['file'] in used_files:continue
        src=directory/asset['file']
        if not src.is_file():continue
        shutil.copy2(src,destination/asset['file'])
        reference=asset.get('reference',{})
        scene.evidence=[EvidenceImage(asset=f'jobs/{story.project_id}/evidence/{asset["file"]}',title=asset['title'],source_url=asset['source_url'],source_title=asset.get('topic','Reference'),license=asset['license'],license_url=asset.get('license_url',''),author=asset['author'],caption=asset['caption'],reference_url=reference.get('url',''),reference_excerpt=reference.get('excerpt',''))]
        used_scenes.add(scene.id);used_files.add(asset['file']);attached+=1
    if attached==0:
        user_refs=sorted((directory.parent.parent/'input/references').glob('*')) if (directory.parent.parent/'input/references').is_dir() else []
        valid_refs=[p for p in user_refs if p.suffix.lower() in ('.png','.jpg','.jpeg','.webp')]
        candidates=[s for s in story.scenes[1:-1] if s.purpose!='manual_graphic' and s.end_frame-s.start_frame>=story.fps*2] or story.scenes[:1]
        for ref,scene in zip(valid_refs[:max(1,max_images)],candidates):
            ext=ref.suffix.lower().lstrip('.');ext='jpg' if ext=='jpeg' else ext
            digest=hashlib.sha256(ref.read_bytes()).hexdigest();filename=f'{digest}.{ext}'
            shutil.copy2(ref,destination/filename)
            scene.evidence=[EvidenceImage(asset=f'jobs/{story.project_id}/evidence/{filename}',title=ref.stem[:120] or 'Reference asset',source_url='local://user-upload',source_title='User reference upload',license='User provided asset',author='User upload',caption='User-provided reference visual')]
    story.warnings+=collected.get('warnings',[])
