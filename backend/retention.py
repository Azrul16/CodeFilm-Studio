"""Session-only production files; explicit, atomic saving of finished exports."""
import os
from pathlib import Path
import shutil
import sys
import time
import uuid
import psutil
from . import config, storage


def remove_tree(path:Path, base:Path):
    """Delete only a strict child of an explicitly selected application root."""
    base=base.resolve();resolved=path.resolve()
    if path.is_symlink() or getattr(path,'is_junction',lambda:False)():
        raise ValueError(f'Refusing linked cleanup target: {path}')
    if resolved==base or not resolved.is_relative_to(base):raise ValueError('Cleanup target outside application root')
    if path.is_dir():shutil.rmtree(path)
    elif path.exists():path.unlink()


def purge():
    """Called only with the console lock held and production processes stopped."""
    errors=[]
    targets=[config.STATE/'temp',config.ROOT/'renderer/public/jobs',config.ROOT/'renderer/.bundle',config.ROOT/'output']
    for target in targets:
        if not target.exists():continue
        try:remove_tree(target,config.STATE if target.is_relative_to(config.STATE) else config.ROOT)
        except OSError as exc:errors.append(f'{target}: {exc}')
    for target in config.EXPORTS.glob('.saving-*'):
        try:remove_tree(target,config.EXPORTS)
        except OSError as exc:errors.append(f'{target}: {exc}')
    if errors:
        storage.write_json(config.DATA/'cleanup-pending.json',{'errors':errors})
        raise RuntimeError('Temporary cleanup incomplete; see data/cleanup-pending.json')
    storage.init_db()
    with storage.connect() as db:
        for table in ('events','artifacts','jobs','projects'):db.execute(f'DELETE FROM {table}')
        # Recover an atomically completed Save if the process died before DB commit.
        for folder in config.EXPORTS.glob('*'):
            if len(folder.name)!=32 or any(c not in '0123456789abcdef' for c in folder.name):continue
            receipt=storage.read_json(folder/'save-receipt.json',{})
            if receipt.get('id')==folder.name:
                db.execute('INSERT OR IGNORE INTO saved_exports VALUES(?,?,?,?)',(folder.name,receipt['name'],receipt['created'],folder.name))
    # Remove deleted script/event contents from SQLite free pages and its WAL.
    with storage.connect() as db:
        db.execute('PRAGMA wal_checkpoint(TRUNCATE)');db.execute('VACUUM')
    (config.DATA/'cleanup-pending.json').unlink(missing_ok=True)
    for name in ('worker-process.json','processes.json','worker.stop'):(config.DATA/name).unlink(missing_ok=True)
    for name in ('server.log','worker.log','ollama.log'):(config.ROOT/'logs'/name).unlink(missing_ok=True)


def begin():
    purge()
    token=os.getenv('TECHMOTION_SESSION_TOKEN') or uuid.uuid4().hex
    storage.write_json(config.DATA/'session.json',{'token':token,'owner_pid':int(os.getenv('TECHMOTION_OWNER_PID',str(os.getpid())))})
    return token


def finish(token):
    if storage.read_json(config.DATA/'session.json',{}).get('token')!=token:return
    purge()
    (config.DATA/'session.json').unlink(missing_ok=True)


def save(project_id):
    base=storage.project_dir(project_id)
    report=storage.read_json(base/'output/quality_report.json',{})
    if not report.get('passed') or not report.get('outputs'):raise ValueError('Only validated finished videos can be saved')
    sid=storage.identifier();config.EXPORTS.mkdir(parents=True,exist_ok=True)
    pending=config.EXPORTS/('.saving-'+sid);pending.mkdir()
    final=config.EXPORTS/sid
    try:
        for item in report['outputs']:
            if not item.get('passed'):raise ValueError('Output did not pass validation')
            source=storage.safe_path(base/'output',item['file'])
            if source.suffix.lower()!='.mp4' or not source.is_file():raise ValueError('Finished video is missing')
            shutil.copy2(source,pending/source.name)
        # Preserve publishing credits and validation, never render intermediates.
        for name in ('image-credits.json','youtube_metadata.json','facebook_caption.txt','quality_report.json','thumbnail.png'):
            source=base/'output'/name
            if source.is_file():shutil.copy2(source,pending/name)
        with storage.connect() as db:
            project=db.execute('SELECT name FROM projects WHERE id=?',(project_id,)).fetchone()
            name=project['name'] if project else 'Saved production';created=storage.now()
            storage.write_json(pending/'save-receipt.json',{'id':sid,'name':name,'created':created})
            pending.replace(final)
            db.execute('INSERT INTO saved_exports VALUES(?,?,?,?)',(sid,name,created,sid))
        return {'id':sid,'folder':str(final),'files':sorted(p.name for p in final.iterdir())}
    except BaseException:
        for target in (pending,final):
            if target.exists():remove_tree(target,config.EXPORTS)
        raise


def watch(owner_pid,token):
    try:psutil.Process(owner_pid).wait()
    except psutil.NoSuchProcess:pass
    # A killed owner closes the Windows Job. Wait for its file handles to close.
    for _ in range(100):
        live=[]
        records=storage.read_json(config.DATA/'processes.json',{})
        records['worker']=storage.read_json(config.DATA/'worker-process.json',{})
        for record in records.values():
            try:
                process=psutil.Process(record['pid'])
                if abs(process.create_time()-record['created'])<.1:live.append(process)
            except (KeyError,psutil.NoSuchProcess):pass
        if not live:break
        time.sleep(.1)
    else:raise RuntimeError('Owned processes still running; cleanup deferred until next startup')
    if storage.read_json(config.DATA/'session.json',{}).get('token')!=token:return
    with (config.DATA/'console.lock').open('a+b') as lock:
        lock.seek(0)
        if sys.platform=='win32':
            import msvcrt
            try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:return  # A new console owns cleanup now.
        finish(token)


if __name__=='__main__':
    try:watch(int(sys.argv[1]),sys.argv[2])
    except Exception as error:
        storage.write_json(config.DATA/'cleanup-pending.json',{'error':str(error)})
        raise
