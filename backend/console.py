"""Foreground application owner used by the EXE and start.bat."""
import argparse
import signal
import sys
import threading
import webbrowser
from scripts.lifecycle import start, stop, owned
from .config import DATA
from .config import initialize
from .storage import read_json


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--handshake',action='store_true')
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    if args.handshake and sys.stdin.buffer.read(1)!=b'1':return 1
    initialize()
    lock=(DATA/'console.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
    if sys.platform=='win32':
        import msvcrt
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            print('Studio is already running. Close its existing console first.',flush=True)
            return 1
    existing=read_json(DATA/'processes.json',{})
    if existing.get('server') and owned(existing['server']):
        print('Studio is already running. Close its existing console first.',flush=True)
        return 1
    stopped=threading.Event()
    signal.signal(signal.SIGINT,lambda *_:stopped.set())
    if hasattr(signal,'SIGBREAK'):signal.signal(signal.SIGBREAK,lambda *_:stopped.set())
    from .retention import begin,finish
    token=begin()
    try:
        start()
        print('Open http://127.0.0.1:8000\nPress Ctrl+C or close this window to stop.',flush=True)
        if not args.no_browser:webbrowser.open('http://127.0.0.1:8000')
        record=read_json(DATA/'processes.json',{})['server']
        while not stopped.wait(.5):
            if not owned(record):raise RuntimeError('Web server exited; see logs/server.log')
    finally:
        stop()
        finish(token)
    return 0


if __name__=='__main__':sys.exit(main())
