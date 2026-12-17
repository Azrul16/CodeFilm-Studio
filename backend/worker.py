"""One process owns the durable queue; Windows file lock prevents duplicate workers."""
import os
import signal
import time
import traceback
from .config import DATA,initialize
from . import storage as db
from .pipeline import execute
from .process import Cancelled

def run_production(job_id):
    for attempt in range(2):
        try:return execute(job_id)
        except (RuntimeError,TimeoutError) as exc:
            retriable=any(term in str(exc).casefold() for term in ('quality checks','browser','target closed','page crashed','timed out','out of memory'))
            if attempt or not retriable:raise
            db.event(job_id,'safe_retry',message='Retrying transient render/validation failure once; valid checkpoints retained')

def main():
    initialize();db.init_db();lock=(DATA/'worker.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
    try:
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:return
    import psutil
    db.write_json(DATA/'worker-process.json',{'pid':os.getpid(),'created':psutil.Process().create_time()})
    with db.connect() as connection:
        connection.execute("UPDATE jobs SET state='interrupted',error='Worker stopped unexpectedly; retry resumes valid checkpoints',updated=? WHERE state='running'",(db.now(),))
    while not (DATA/'worker.stop').exists():
        with db.connect() as connection:
            job=connection.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY created LIMIT 1").fetchone()
            if job:connection.execute("UPDATE jobs SET state='running',updated=? WHERE id=?",(db.now(),job['id']))
        if not job:time.sleep(.3);continue
        try:
            import json
            options=json.loads(job['options'])
            if options.get('kind')=='model_download':
                from .process import Runner
                import sys
                from .config import ROOT
                runner=Runner(db.project_dir(job['project_id'])/'checkpoints'/f'cancel-{job["id"]}',ROOT/'logs/model-download.log')
                last_progress=[0.0]
                def progress(line):
                    try:
                        data=json.loads(line)
                        if time.monotonic()-last_progress[0]<.5 and data.get('percent',0)<100:return
                        last_progress[0]=time.monotonic();db.event(job['id'],'model_download',data.get('percent',0),message=data.get('message',''))
                    except ValueError:pass
                runner.run([sys.executable,'-m','backend.model_download',options['model']],cwd=ROOT,on_line=progress,timeout=7200)
                db.transition(job['id'],'completed')
            else:
                outcome=run_production(job['id'])
                db.transition(job['id'],'awaiting_approval' if outcome=='awaiting_approval' else 'completed')
        except Cancelled as exc:db.transition(job['id'],'cancelled',str(exc));db.event(job['id'],'cancelled',message=str(exc))
        except Exception as exc:
            db.transition(job['id'],'failed',str(exc));db.event(job['id'],'failed',message=str(exc))
            path=db.project_dir(job['project_id'])/'logs'/f'{job["id"]}-error.log';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(traceback.format_exc(),encoding='utf8')
    lock.close()

if __name__=='__main__':main()
