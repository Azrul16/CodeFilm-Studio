"""Own processes by PID AND creation time; never stop by executable name."""
from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
import psutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,DATA,environment,ollama_environment,initialize
from backend.storage import read_json,write_json,connect,project_dir

def owned(record):
    try:
        p=psutil.Process(record['pid'])
        return p if abs(p.create_time()-record['created'])<.1 else None
    except (psutil.NoSuchProcess,KeyError):return None

def start():
    initialize();records=read_json(DATA/'processes.json',{})
    if records.get('server') and owned(records['server']):print('Studio already running');return
    # Never mistake an unrelated service for this application or start against its queue.
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1',8000))==0:raise RuntimeError('Port 8000 is occupied. Stop the other service or configure a separate port.')
    records={}
    def launch(name,args):
        log=(ROOT/'logs'/f'{name}.log').open('ab')
        p=subprocess.Popen(args,cwd=ROOT,env=ollama_environment() if name=='ollama' else environment(),stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0);log.close()
        records[name]={'pid':p.pid,'created':psutil.Process(p.pid).create_time()};write_json(DATA/'processes.json',records);return p
    ollama=ROOT/'.runtime/ollama/ollama.exe'
    if ollama.exists():
        with socket.socket() as s:available=s.connect_ex(('127.0.0.1',11435))!=0
        development=read_json(DATA/'ollama-development.json',{})
        existing=owned(development) if development else None
        if not available and existing and Path(existing.exe()).resolve()==ollama.resolve():
            records['ollama']=development;write_json(DATA/'processes.json',records)
        elif not available:raise RuntimeError('Project Ollama port 11435 is occupied; no unrelated process was modified')
        else:launch('ollama',[str(ollama),'serve'])
    process=launch('server',[str(ROOT/'.venv/Scripts/python.exe'),'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'])
    for _ in range(120):
        if process.poll() is not None:raise RuntimeError('Server exited; see logs/server.log')
        try:
            if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health',timeout=1).status==200:print('Studio ready');return
        except OSError:time.sleep(.25)
    raise RuntimeError('Server startup timed out')

def stop():
    initialize();records=read_json(DATA/'processes.json',{})
    worker=read_json(DATA/'worker-process.json',{})
    if worker:
        (DATA/'worker.stop').touch()
        from backend.storage import init_db
        init_db()
        with connect() as db:
            for row in db.execute("SELECT id,project_id FROM jobs WHERE state='running'"):
                (project_dir(row['project_id'])/'checkpoints'/f'cancel-{row["id"]}').touch()
        process=owned(worker)
        if process:
            try:process.wait(timeout=15)
            except psutil.TimeoutExpired:pass
        records['worker']=worker
    for name,record in reversed(list(records.items())):
        process=owned(record)
        if not process:continue
        children=process.children(recursive=True)
        for child in reversed(children):
            try:child.terminate()
            except psutil.NoSuchProcess:pass
        try:process.terminate();process.wait(timeout=5)
        except (psutil.NoSuchProcess,psutil.TimeoutExpired):pass
    (DATA/'processes.json').unlink(missing_ok=True);print('Owned processes stopped; projects and final videos retained')

if __name__=='__main__':
    {'start':start,'stop':stop}[sys.argv[1]]()
