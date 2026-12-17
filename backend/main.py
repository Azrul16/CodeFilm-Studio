"""Local HTTP boundary and lightweight vanilla-JavaScript web application."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import zipfile
from typing import Literal
from urllib.parse import urlparse
from fastapi import FastAPI,HTTPException,UploadFile,File,Form,Request
from fastapi.responses import FileResponse,StreamingResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import httpx
import psutil
from .config import ROOT,DATA,OLLAMA_URL,initialize,environment,binary
from . import storage as db
from .schemas import Settings,Strict,Visual,Scene,Storyboard

worker=None

@asynccontextmanager
async def lifespan(app):
    global worker
    initialize();db.init_db()
    if os.getenv('TECHMOTION_NO_WORKER')!='1':
        (DATA/'worker.stop').unlink(missing_ok=True)
        log=(ROOT/'logs/worker.log').open('a',encoding='utf8')
        worker=subprocess.Popen([sys.executable,'-m','backend.worker'],cwd=ROOT,env=environment(),stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        log.close()
        db.write_json(DATA/'worker-process.json',{'pid':worker.pid,'created':psutil.Process(worker.pid).create_time()})
    yield
    if worker and worker.poll() is None:
        (DATA/'worker.stop').touch()
        with db.connect() as connection:
            for row in connection.execute("SELECT id,project_id FROM jobs WHERE state='running'"):
                (db.project_dir(row['project_id'])/'checkpoints'/f'cancel-{row["id"]}').touch()
        for _ in range(100):
            if worker.poll() is not None:break
            await asyncio.sleep(.1)
        if worker.poll() is None:worker.terminate()

app=FastAPI(title='TechMotion Studio',version='0.1.0',lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])

@app.middleware('http')
async def local_writes(request:Request,call_next):
    origin=request.headers.get('origin')
    if request.method not in ('GET','HEAD','OPTIONS'):
        if request.headers.get('sec-fetch-site')=='cross-site' or (origin and origin!=str(request.base_url).rstrip('/')):
            return JSONResponse({'detail':'Cross-origin writes are blocked'},status_code=403)
        if request.headers.get('x-techmotion')!='local':return JSONResponse({'detail':'Local client header required'},status_code=403)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    return response

def get_project(pid):
    try:base=db.project_dir(pid)
    except ValueError:raise HTTPException(404,'Project not found')
    with db.connect() as connection:row=connection.execute('SELECT * FROM projects WHERE id=?',(pid,)).fetchone()
    if not row:raise HTTPException(404,'Project not found')
    project=dict(row);project['settings']=json.loads(project['settings']);return project,base

def editable(pid):
    with db.connect() as connection:active=connection.execute("SELECT id FROM jobs WHERE project_id=? AND state IN ('queued','running')",(pid,)).fetchone()
    if active:raise HTTPException(409,'Wait for or cancel the active job before changing inputs')

class NewProject(Strict):
    name:str='Untitled production'
    settings:Settings=Settings()

@app.get('/api/v1/health')
def health():return {'status':'ok','application':'TechMotion Studio'}

@app.get('/api/v1/system')
def system():
    memory=psutil.virtual_memory();disk=shutil.disk_usage(ROOT)
    try:
        response=httpx.get(OLLAMA_URL+'/api/tags',timeout=2,trust_env=False);response.raise_for_status();models=response.json().get('models',[]);ai=True
    except (httpx.HTTPError,ValueError):models=[];ai=False
    return {'ram_total':memory.total,'ram_available':memory.available,'disk_free':disk.free,'ollama':ai,'models':models,
            'browser':(ROOT/'.runtime/chromium/browser.json').exists(),'renderer':(ROOT/'renderer/node_modules/remotion').exists(),
            'whisper_models':[p.name for p in (ROOT/'models/whisper').glob('*')],
            'warnings':['Less than 1 GiB RAM available; renders may be slow.'] if memory.available<1024**3 else []}

@app.get('/api/v1/settings')
def preferences():
    with db.connect() as connection:row=connection.execute('SELECT value FROM preferences WHERE id=1').fetchone()
    return json.loads(row['value']) if row else Settings().model_dump()

@app.put('/api/v1/settings')
def save_preferences(settings:Settings):
    with db.connect() as connection:connection.execute('INSERT OR REPLACE INTO preferences VALUES(1,?)',(settings.model_dump_json(),))
    return settings

@app.get('/api/v1/projects')
def projects():
    with db.connect() as connection:
        rows=[dict(r) for r in connection.execute('SELECT * FROM projects ORDER BY created DESC')]
        for row in rows:
            job=connection.execute('SELECT * FROM jobs WHERE project_id=? ORDER BY created DESC LIMIT 1',(row['id'],)).fetchone();row['job']=dict(job) if job else None
    return rows

@app.post('/api/v1/projects')
def create_project(value:NewProject):
    if len(value.name)>140:raise HTTPException(422,'Name too long')
    pid=db.identifier();base=db.project_dir(pid);(base/'input').mkdir(parents=True);(base/'checkpoints').mkdir()
    project={'id':pid,'name':value.name,'created':db.now(),'settings':value.settings.model_dump()}
    with db.connect() as connection:connection.execute('INSERT INTO projects VALUES(?,?,?,?)',(pid,value.name,project['created'],value.settings.model_dump_json()))
    db.write_json(base/'project.json',project);return project

@app.get('/api/v1/projects/{pid}')
def details(pid:str):
    project,base=get_project(pid)
    project['script']=(base/'input/script.txt').read_text(encoding='utf8') if (base/'input/script.txt').exists() else ''
    with db.connect() as connection:
        project['jobs']=[dict(r) for r in connection.execute('SELECT * FROM jobs WHERE project_id=? ORDER BY created DESC',(pid,))]
        project['artifacts']=[dict(r) for r in connection.execute('SELECT id,name,kind FROM artifacts WHERE project_id=?',(pid,))]
    project['storyboard']=db.read_json(base/'storyboard/scenes.json');project['sources']=db.read_json(base/'research/sources.json')
    project['timeline']=db.read_json(base/'storyboard/edit-timeline.json');project['image_credits']=db.read_json(base/'output/image-credits.json');project['review']=db.read_json(base/'output/review.json');return project

async def upload(file:UploadFile,path:Path,limit:int):
    temporary=path.with_suffix(path.suffix+'.upload');count=0
    try:
        with temporary.open('wb') as stream:
            while part:=await file.read(1024*1024):
                count+=len(part)
                if count>limit:raise HTTPException(413,'File exceeds upload limit')
                stream.write(part)
        if not count:raise HTTPException(422,'Empty upload')
        temporary.replace(path)
    finally:temporary.unlink(missing_ok=True);await file.close()

@app.post('/api/v1/projects/{pid}/script')
async def script_upload(pid:str,text:str=Form(''),file:UploadFile|None=File(None)):
    _,base=get_project(pid);editable(pid)
    if file:
        suffix=Path(file.filename or '').suffix.lower()
        if suffix not in ('.txt','.md','.docx'):raise HTTPException(415,'Use TXT, Markdown or DOCX')
        source=base/'input'/f'script-upload{suffix}';await upload(file,source,2*1024**2)
        try:
            if suffix=='.docx':
                with zipfile.ZipFile(source) as archive:
                    if sum(i.file_size for i in archive.infolist())>20*1024**2:raise ValueError('Expanded DOCX is too large')
                from docx import Document
                text='\n'.join(p.text for p in Document(source).paragraphs)
            else:text=source.read_text(encoding='utf-8-sig')
        except Exception as exc:raise HTTPException(422,f'Cannot decode script: {type(exc).__name__}')
    if not text.strip() or len(text)>250000:raise HTTPException(422,'Script must contain 1–250000 characters')
    (base/'input/script.txt').write_text(text,encoding='utf8');return {'characters':len(text)}

@app.post('/api/v1/projects/{pid}/voiceover')
async def audio_upload(pid:str,file:UploadFile=File(...)):
    _,base=get_project(pid);editable(pid)
    suffix=Path(file.filename or '').suffix.lower()
    if suffix not in ('.mp3','.wav','.m4a','.flac','.ogg','.aac'):raise HTTPException(415,'Unsupported audio file')
    target=base/'input'/f'new-voice{suffix}';await upload(file,target,512*1024**2)
    try:
        result=await asyncio.to_thread(subprocess.run,[binary('ffprobe'),'-v','error','-show_entries','stream=codec_type','-of','json',str(target)],capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        if result.returncode or not any(s.get('codec_type')=='audio' for s in json.loads(result.stdout).get('streams',[])):raise ValueError('No audio')
    except Exception:
        target.unlink(missing_ok=True);raise HTTPException(422,'The uploaded file is not decodable audio')
    for old in (base/'input').glob('voiceover-original.*'):
        history=base/'input/history';history.mkdir(exist_ok=True)
        archive=history/f'voiceover-{db.identifier()[:12]}{old.suffix}';old.replace(archive);db.artifact(pid,archive,'voiceover_history')
    with db.connect() as connection:connection.execute("DELETE FROM artifacts WHERE project_id=? AND kind='voiceover'",(pid,))
    target.replace(base/'input'/f'voiceover-original{suffix}');aid=db.artifact(pid,base/'input'/f'voiceover-original{suffix}','voiceover');return {'artifact_id':aid}

def enqueue(pid:str,settings:Settings|None=None,preview:bool=False,approved:bool=False):
    project,base=get_project(pid);editable(pid)
    if not (base/'input/script.txt').exists() or not list((base/'input').glob('voiceover-original.*')):raise HTTPException(422,'Add both a script and voiceover')
    selected=settings or Settings.model_validate(project['settings']);jid=db.identifier();time=db.now()
    with db.connect() as connection:
        connection.execute('UPDATE projects SET settings=? WHERE id=?',(selected.model_dump_json(),pid))
        try:connection.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',(jid,pid,'queued','queued',0,None,time,time,json.dumps({'settings':selected.model_dump(),'preview':preview,'approved':approved})))
        except sqlite3.IntegrityError:raise HTTPException(409,'This project already has an active job')
    return {'id':jid,'state':'queued'}

@app.post('/api/v1/projects/{pid}/assets')
async def asset_upload(pid:str,file:UploadFile=File(...)):
    _,base=get_project(pid);editable(pid)
    suffix=Path(file.filename or '').suffix.lower()
    if suffix not in ('.png','.jpg','.jpeg','.webp'):raise HTTPException(415,'Use PNG, JPG or WebP reference images')
    refs=base/'input/references';refs.mkdir(parents=True,exist_ok=True)
    target=refs/f'upload-{db.identifier()[:12]}{suffix}';await upload(file,target,20*1024**2)
    try:
        from PIL import Image
        with Image.open(target) as img:img.verify()
    except Exception:
        target.unlink(missing_ok=True);raise HTTPException(422,'Uploaded file is not a valid image')
    aid=db.artifact(pid,target,'user_reference');return {'artifact_id':aid,'name':target.name}

@app.post('/api/v1/projects/{pid}/music')
async def music_upload(pid:str,file:UploadFile=File(...)):
    _,base=get_project(pid);editable(pid)
    suffix=Path(file.filename or '').suffix.lower()
    if suffix not in ('.mp3','.wav','.m4a','.flac','.ogg','.aac'):raise HTTPException(415,'Unsupported background music format')
    target=base/'input'/f'new-music{suffix}';await upload(file,target,128*1024**2)
    try:
        result=await asyncio.to_thread(subprocess.run,[binary('ffprobe'),'-v','error','-show_entries','stream=codec_type','-of','json',str(target)],capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        if result.returncode or not any(s.get('codec_type')=='audio' for s in json.loads(result.stdout).get('streams',[])):raise ValueError('No audio')
    except Exception:
        target.unlink(missing_ok=True);raise HTTPException(422,'Uploaded background music is not decodable audio')
    for old in (base/'input').glob('custom-music.*'):old.unlink(missing_ok=True)
    final=base/'input'/f'custom-music{suffix}';target.replace(final)
    aid=db.artifact(pid,final,'custom_music');return {'artifact_id':aid,'name':final.name}

@app.post('/api/v1/projects/{pid}/generate')
def generate(pid:str,settings:Settings|None=None):return enqueue(pid,settings)
@app.post('/api/v1/projects/{pid}/preview')
def preview(pid:str,settings:Settings|None=None):return enqueue(pid,settings,True)

@app.get('/api/v1/jobs/{jid}')
def job(jid:str):
    with db.connect() as connection:row=connection.execute('SELECT * FROM jobs WHERE id=?',(jid,)).fetchone()
    if not row:raise HTTPException(404,'Job not found')
    return dict(row)

@app.get('/api/v1/jobs/{jid}/events')
async def events(jid:str,request:Request):
    job(jid)
    async def stream():
        cursor=0
        while not await request.is_disconnected():
            with db.connect() as connection:rows=connection.execute('SELECT * FROM events WHERE job_id=? AND id>? ORDER BY id',(jid,cursor)).fetchall()
            for row in rows:cursor=row['id'];yield f'id: {cursor}\ndata: {row["data"]}\n\n'
            if job(jid)['state'] in ('completed','failed','cancelled','interrupted','awaiting_approval'):
                yield 'event: done\ndata: {}\n\n';break
            yield ': heartbeat\n\n';await asyncio.sleep(.7)
    return StreamingResponse(stream(),media_type='text/event-stream',headers={'Cache-Control':'no-cache'})

@app.post('/api/v1/jobs/{jid}/cancel')
def cancel(jid:str):
    current=job(jid)
    if current['state']=='queued':db.transition(jid,'cancelled')
    elif current['state']=='running':(db.project_dir(current['project_id'])/'checkpoints'/f'cancel-{jid}').touch()
    return {'state':'cancelling' if current['state']=='running' else job(jid)['state']}

@app.post('/api/v1/jobs/{jid}/retry')
def retry(jid:str):
    current=job(jid)
    if current['state'] not in ('failed','cancelled','interrupted'):raise HTTPException(409,'Only stopped jobs can be retried')
    options=json.loads(current['options'])
    if options.get('kind')=='model_download':return download_model(ModelDownload(model=options['model']))
    return enqueue(current['project_id'],Settings.model_validate(options['settings']),options['preview'])

@app.get('/api/v1/artifacts/{aid}')
def download(aid:str):
    with db.connect() as connection:row=connection.execute('SELECT * FROM artifacts WHERE id=?',(aid,)).fetchone()
    if not row:raise HTTPException(404,'Artifact not found')
    path=db.safe_path(db.project_dir(row['project_id']),row['path'])
    if not path.is_file():raise HTTPException(404,'Artifact file missing')
    return FileResponse(path,filename=row['name'],content_disposition_type='inline')

@app.get('/api/v1/projects/{pid}/storyboard')
def storyboard(pid:str):_,base=get_project(pid);return db.read_json(base/'storyboard/scenes.json',{})

@app.put('/api/v1/projects/{pid}/storyboard')
def update_storyboard(pid:str,plan:Storyboard):
    _,base=get_project(pid);editable(pid)
    if plan.project_id!=pid:raise HTTPException(422,'Storyboard project_id mismatch')
    db.write_json(base/'storyboard/scenes.json',plan.model_dump())
    return plan.model_dump()

@app.post('/api/v1/projects/{pid}/approve')
def approve_storyboard(pid:str,settings:Settings|None=None):
    _,base=get_project(pid);editable(pid)
    if not (base/'storyboard/scenes.json').is_file():raise HTTPException(409,'Generate a storyboard first')
    return enqueue(pid,settings,approved=True)
@app.get('/api/v1/projects/{pid}/sources')
def sources(pid:str):_,base=get_project(pid);return db.read_json(base/'research/sources.json',{})
@app.get('/api/v1/projects/{pid}/outputs')
def outputs(pid:str):return details(pid)['artifacts']

@app.post('/api/v1/projects/{pid}/save')
def save_videos(pid:str):
    get_project(pid);editable(pid)
    from .retention import save
    try:return save(pid)
    except ValueError as exc:raise HTTPException(409,str(exc))

@app.get('/api/v1/saved')
def saved_videos():
    from .config import EXPORTS
    with db.connect() as connection:rows=[dict(r) for r in connection.execute('SELECT * FROM saved_exports ORDER BY created DESC')]
    for row in rows:
        base=db.safe_path(EXPORTS,row['folder'])
        row['files']=sorted(p.name for p in base.iterdir() if p.is_file() and p.name!='save-receipt.json') if base.exists() else []
    return rows

@app.get('/api/v1/saved/{sid}/{name}')
def saved_file(sid:str,name:str):
    from .config import EXPORTS
    with db.connect() as connection:row=connection.execute('SELECT folder FROM saved_exports WHERE id=?',(sid,)).fetchone()
    if not row:raise HTTPException(404,'Saved export not found')
    try:path=db.safe_path(db.safe_path(EXPORTS,row['folder']),name)
    except ValueError:raise HTTPException(404,'Invalid saved filename')
    if not path.is_file():raise HTTPException(404,'Saved file missing')
    return FileResponse(path,filename=path.name,content_disposition_type='inline')
@app.get('/api/v1/projects/{pid}/subtitles')
def subtitles(pid:str):_,base=get_project(pid);return db.read_json(base/'transcript/alignment.json',{})

class SceneEdit(Strict):
    visual:Visual|None=None
    camera:Literal['push_in','dolly_out','orbit','pan','static']|None=None
    transition:Literal['cut','fade','slide','wipe','zoom']|None=None
    mode:Literal['auto','motion']='auto'

@app.post('/api/v1/projects/{pid}/scenes/{scene_id}/regenerate')
def regenerate(pid:str,scene_id:str,edit:SceneEdit|None=None):
    project,base=get_project(pid);editable(pid)
    story=db.read_json(base/'storyboard/scenes.json')
    if not story:raise HTTPException(409,'Generate a storyboard first')
    scene=next((s for s in story['scenes'] if s['id']==scene_id),None)
    if not scene:raise HTTPException(404,'Scene not found')
    from .director import fallback_visual
    visual=edit.visual if edit and edit.visual else fallback_visual(scene['narration'])
    overrides=db.read_json(base/'storyboard/overrides.json',{});overrides[scene_id]={'visual':visual.model_dump(),'mode':edit.mode if edit else 'auto'};db.write_json(base/'storyboard/overrides.json',overrides)
    if edit and edit.camera:scene['camera']=edit.camera
    if edit and edit.transition:scene['transition']=edit.transition
    scene['visual']=visual.model_dump()
    db.write_json(base/'storyboard/scenes.json',story)
    return enqueue(pid)

@app.post('/api/v1/projects/{pid}/open-output')
def open_output(pid:str):
    _,base=get_project(pid);path=base/'output'
    if not path.is_dir():raise HTTPException(404,'No output directory yet')
    if os.name=='nt':os.startfile(path)
    return {'opened':os.name=='nt'}

@app.post('/api/v1/projects/{pid}/cleanup')
def cleanup(pid:str):
    _,base=get_project(pid);editable(pid);removed=0
    for directory in ('generated','input','output'):
        for path in (base/directory).glob('**/*'):
            if path.is_file() and ('.partial.' in path.name or path.suffix in ('.upload',) or path.name.endswith('-silent.mp4')):
                path.unlink();removed+=1
    return {'removed_temporary_files':removed}
@app.get('/api/v1/models')
def models():return system()['models']

@app.get('/api/v1/components')
def components():return db.read_json(ROOT/'renderer/contracts/registry.json',{})

class ModelDownload(Strict):
    model:str

@app.post('/api/v1/models/download')
def download_model(value:ModelDownload):
    from .model_download import ALLOWED
    if value.model not in ALLOWED:raise HTTPException(422,'Choose base, small, bengali-ctc, qwen3:4b or qwen3:1.7b')
    if value.model.startswith('qwen3') and not system()['ollama']:raise HTTPException(409,'Start the project standalone Ollama with start.bat first')
    project=create_project(NewProject(name=f'Install model: {value.model}'));jid=db.identifier();time=db.now()
    with db.connect() as connection:connection.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',(jid,project['id'],'queued','model_download',0,None,time,time,json.dumps({'kind':'model_download','model':value.model})))
    return {'id':jid,'state':'queued'}

@app.delete('/api/v1/projects/{pid}')
def delete_project(pid:str):
    _,base=get_project(pid);editable(pid)
    shutil.rmtree(base)
    with db.connect() as connection:
        connection.execute('DELETE FROM events WHERE job_id IN (SELECT id FROM jobs WHERE project_id=?)',(pid,))
        for table in ('jobs','artifacts'):connection.execute(f'DELETE FROM {table} WHERE project_id=?',(pid,))
        connection.execute('DELETE FROM projects WHERE id=?',(pid,))
    return {'deleted':pid}

app.mount('/',StaticFiles(directory=ROOT/'web',html=True),name='web')
