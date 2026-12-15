"""Windows integration: close the real EXE's console and check every owned process."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import psutil
ROOT=Path(__file__).resolve().parents[1]


def alive(record):
    try:return abs(psutil.Process(record['pid']).create_time()-record['created'])<.1
    except psutil.NoSuchProcess:return False


def main():
    if os.name!='nt':raise RuntimeError('This integration test requires Windows')
    mode=sys.argv[1] if len(sys.argv)>1 else 'break'
    if mode not in ('break','terminate','close'):raise ValueError('Choose break, terminate or close')
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=4 if mode=='close' else 0
    sentinel=subprocess.Popen([sys.executable,'-c','import time;time.sleep(120)'],creationflags=subprocess.CREATE_NO_WINDOW)
    console=None
    try:
        with (ROOT/'logs/launcher-test.log').open('wb') as log:
            console=subprocess.Popen([str(ROOT/'CodeFilm Studio.exe'),'--no-browser'],cwd=ROOT,stdout=log,stderr=log,
                                     creationflags=subprocess.CREATE_NEW_CONSOLE,startupinfo=startup)
        for _ in range(160):
            if console.poll() is not None:raise RuntimeError('EXE exited before readiness; see launcher-test.log')
            try:
                if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health',timeout=.5).status==200:break
            except OSError:time.sleep(.25)
        else:raise TimeoutError('EXE server did not start')
        records=json.loads((ROOT/'data/processes.json').read_text(encoding='utf8'))
        worker=json.loads((ROOT/'data/worker-process.json').read_text(encoding='utf8'))
        records['worker']=worker
        if '--render' in sys.argv:
            subprocess.run([sys.executable,str(ROOT/'scripts/e2e.py'),'--resolution','720'],cwd=ROOT,check=True,timeout=1200)
            subprocess.run([str(ROOT/'.runtime/node/node.exe'),str(ROOT/'renderer/scripts/browser-check.mjs')],cwd=ROOT,check=True,timeout=120)
        if mode=='terminate':
            owners=[p for p in psutil.Process(console.pid).children(recursive=True) if Path(p.exe())==ROOT/'CodeFilm Studio.exe']
            assert len(owners)==1,'Expected one frozen console owner'
            owners[0].kill()
        else:
            close_code='''import ctypes,sys
from ctypes import wintypes
k=ctypes.WinDLL("kernel32",use_last_error=True)
k.FreeConsole()
k.AttachConsole.argtypes=[wintypes.DWORD]
assert k.AttachConsole(int(sys.argv[1]))
k.GetConsoleWindow.restype=wintypes.HWND
k.SetConsoleCtrlHandler(None,True)
if sys.argv[2]=='close':
    window=k.GetConsoleWindow()
    assert window,'No target console window is available'
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    assert user.PostMessageW(window,0x0010,0,0)
else:
    assert k.GenerateConsoleCtrlEvent(1,0)
'''
            helper=subprocess.Popen([sys.executable,'-c',close_code,str(console.pid),mode],creationflags=subprocess.CREATE_NO_WINDOW)
            try:helper.wait(timeout=10)
            except subprocess.TimeoutExpired:helper.kill();raise
        console.wait(timeout=20)
        deadline=time.monotonic()+10
        while any(alive(r) for r in records.values()) and time.monotonic()<deadline:time.sleep(.1)
        remaining=[name for name,record in records.items() if alive(record)]
        assert not remaining,f'Orphaned application processes: {remaining}'
        assert sentinel.poll() is None,'Unrelated process was stopped'
        try:urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health',timeout=.5)
        except OSError:pass
        else:raise AssertionError('Server still responds after closing the console')
        result={'passed':True,'shutdown_method':mode,'owned_processes_stopped':list(records),'unrelated_process_survived':True}
        (ROOT/'output'/f'launcher-{mode}-test.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        print(json.dumps(result),flush=True)
    finally:
        if console and console.poll() is None:
            for child in reversed(psutil.Process(console.pid).children(recursive=True)):
                try:child.terminate()
                except psutil.NoSuchProcess:pass
            console.kill()
        sentinel.terminate();sentinel.wait(timeout=5)


if __name__=='__main__':main()
