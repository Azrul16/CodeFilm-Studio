"""SQLite journal for durable jobs, events and registered artifacts."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import sqlite3
import uuid
from .config import DATA,PROJECTS,initialize

def now():return datetime.now(timezone.utc).isoformat()
def identifier():return uuid.uuid4().hex

@contextmanager
def connect():
    initialize()
    db=sqlite3.connect(DATA/'studio.sqlite',timeout=30)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback();raise
    finally:db.close()

def init_db():
    with connect() as db:
        db.executescript('''CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,settings TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,project_id TEXT NOT NULL,state TEXT NOT NULL,stage TEXT NOT NULL,percent REAL NOT NULL DEFAULT 0,error TEXT,created TEXT NOT NULL,updated TEXT NOT NULL,options TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,job_id TEXT NOT NULL,data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS artifacts(id TEXT PRIMARY KEY,project_id TEXT NOT NULL,name TEXT NOT NULL,path TEXT NOT NULL,kind TEXT NOT NULL, UNIQUE(project_id,name));
        CREATE TABLE IF NOT EXISTS preferences(id INTEGER PRIMARY KEY CHECK(id=1),value TEXT NOT NULL);''')
        db.execute('CREATE TABLE IF NOT EXISTS saved_exports(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,folder TEXT NOT NULL)')
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_active_project_job ON jobs(project_id) WHERE state IN ('queued','running')")

def safe_path(base:Path,relative:str) -> Path:
    candidate=(base/relative).resolve()
    if not candidate.is_relative_to(base.resolve()) or candidate==base.resolve():raise ValueError('Invalid artifact path')
    return candidate

def project_dir(project_id:str) -> Path:
    if len(project_id)!=32 or any(c not in '0123456789abcdef' for c in project_id):raise ValueError('Invalid project ID')
    return safe_path(PROJECTS,project_id)

def write_json(path:Path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    temporary.replace(path)

def read_json(path:Path,default=None):
    return json.loads(path.read_text(encoding='utf8')) if path.exists() else default

def artifact(project_id:str,path:Path,kind:str):
    base=project_dir(project_id)
    relative=str(path.resolve().relative_to(base.resolve()))
    aid=hashlib.sha256(f'{project_id}/{relative}'.encode()).hexdigest()[:32]
    with connect() as db:
        db.execute('INSERT OR REPLACE INTO artifacts VALUES(?,?,?,?,?)',(aid,project_id,path.name,relative,kind))
    return aid

def event(job_id:str,stage:str,percent:float=0,**extra):
    value={'stage':stage,'percent':round(max(0,min(100,percent)),2),'time':now(),**extra}
    with connect() as db:
        db.execute('UPDATE jobs SET stage=?,percent=?,updated=? WHERE id=?',(stage,value['percent'],now(),job_id))
        db.execute('INSERT INTO events(job_id,data) VALUES(?,?)',(job_id,json.dumps(value,ensure_ascii=False)))

TRANSITIONS={'queued':{'running','cancelled'},'running':{'completed','failed','cancelled','interrupted','awaiting_approval'},'awaiting_approval':{'cancelled'},'failed':set(),'completed':set(),'cancelled':set(),'interrupted':set()}
def transition(job_id:str,state:str,error:str|None=None):
    with connect() as db:
        current=db.execute('SELECT state FROM jobs WHERE id=?',(job_id,)).fetchone()
        if not current or state not in TRANSITIONS[current['state']]:raise ValueError('Invalid job state transition')
        db.execute('UPDATE jobs SET state=?,error=?,updated=? WHERE id=?',(state,error,now(),job_id))

def fingerprint(*values) -> str:
    digest=hashlib.sha256()
    for value in values:
        if isinstance(value,Path):
            with value.open('rb') as stream:
                for part in iter(lambda:stream.read(1024*1024),b''):digest.update(part)
        else:digest.update(json.dumps(value,sort_keys=True,ensure_ascii=False).encode())
    return digest.hexdigest()
