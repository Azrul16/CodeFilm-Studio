"""Cancellable subprocesses; terminate only children owned by this worker."""
import os
from pathlib import Path
import subprocess
import threading
import psutil
from .config import environment

class Cancelled(RuntimeError):pass

class Runner:
    def __init__(self,cancel_file:Path,log:Path):self.cancel_file=cancel_file;self.log=log
    def check(self):
        if self.cancel_file.exists():raise Cancelled('Cancelled by user')
    def run(self,args:list[str],cwd:Path|None=None,on_line=None,timeout:float=1800,env:dict|None=None) -> str:
        self.check();self.log.parent.mkdir(parents=True,exist_ok=True)
        process=subprocess.Popen([str(a) for a in args],cwd=cwd,env={**environment(),**(env or {})},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        lines=[];callback_errors=[]
        def read():
            with self.log.open('a',encoding='utf8') as log:
                for line in process.stdout:
                    lines.append(line)
                    if len(lines)>1000:del lines[:500]
                    log.write(line);log.flush()
                    if on_line:
                        try:on_line(line)
                        except Cancelled:pass  # Main thread owns cancellation and process cleanup.
                        except Exception as exc:callback_errors.append(exc)
        reader=threading.Thread(target=read,daemon=True);reader.start()
        import time
        start=time.monotonic()
        try:
            while process.poll() is None:
                self.check()
                if callback_errors:raise callback_errors[0]
                if time.monotonic()-start>timeout:raise TimeoutError(f'Worker timed out after {timeout:g}s')
                time.sleep(.15)
        except BaseException:
            try:
                parent=psutil.Process(process.pid)
                for child in parent.children(recursive=True):
                    try:child.terminate()
                    except psutil.NoSuchProcess:pass
                parent.terminate()
                process.wait(timeout=10)
            except (psutil.NoSuchProcess,subprocess.TimeoutExpired):
                if process.poll() is None:process.kill()
            raise
        finally:reader.join(timeout=5)
        result=''.join(lines)
        if callback_errors:raise callback_errors[0]
        if process.returncode:raise RuntimeError(f'{Path(args[0]).name} failed ({process.returncode}): {result[-3000:]}')
        return result
