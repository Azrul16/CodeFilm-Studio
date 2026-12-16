"""Small console EXE. Windows closes its process tree when this console exits."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import signal
import subprocess
import sys
import uuid


class ProcessJob:
    def __init__(self):
        class Basic(ctypes.Structure):
            _fields_ = [('user', ctypes.c_longlong), ('kernel', ctypes.c_longlong),
                        ('flags', wintypes.DWORD), ('min_ws', ctypes.c_size_t),
                        ('max_ws', ctypes.c_size_t), ('active', wintypes.DWORD),
                        ('affinity', ctypes.c_size_t), ('priority', wintypes.DWORD),
                        ('scheduling', wintypes.DWORD)]
        class Extended(ctypes.Structure):
            _fields_ = [('basic', Basic), ('io', ctypes.c_ulonglong * 6),
                        ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t),
                        ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        info = Extended()
        info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self.handle or not self.kernel.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())

    def assign(self, process):
        if not self.kernel.AssignProcessToJobObject(self.handle, wintypes.HANDLE(int(process._handle))):
            process.kill()
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        handle,self.handle=self.handle,None
        if handle:self.kernel.CloseHandle(handle)


def main():
    root = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    python = root / '.venv/Scripts/python.exe'
    if not python.exists():
        raise RuntimeError('Run setup.bat first. Keep the EXE inside the project folder.')
    job = ProcessJob() if os.name == 'nt' else None
    handler = None
    if job:
        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
        def handler(event):
            if event in (2, 5, 6):  # Close window, logoff, shutdown.
                job.close()
                return True
            return False
        job.kernel.SetConsoleCtrlHandler.argtypes = [ctypes.c_void_p, wintypes.BOOL]
        if not job.kernel.SetConsoleCtrlHandler(handler, True):
            raise ctypes.WinError(ctypes.get_last_error())
    process = None
    try:
        token=uuid.uuid4().hex
        env=os.environ.copy();env.update(TECHMOTION_SESSION_TOKEN=token,TECHMOTION_OWNER_PID=str(os.getpid()))
        # Separate from the render Job and console: it cleans files after an abrupt close.
        subprocess.Popen([str(python),'-m','backend.retention',str(os.getpid()),token],cwd=root,
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                         creationflags=(subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP) if os.name=='nt' else 0)
        print('TechMotion Studio - closing this console stops the application.', flush=True)
        process = subprocess.Popen([str(python), '-m', 'backend.console', '--handshake', *sys.argv[1:]],
                                   cwd=root, stdin=subprocess.PIPE,env=env)
        # Child waits before creating any descendants, eliminating the assignment race.
        if job:
            job.assign(process)
        process.stdin.write(b'1')
        process.stdin.close()
        return process.wait()
    except KeyboardInterrupt:
        if process:
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:pass
        return 0
    finally:
        if job:job.close()


if __name__ == '__main__':
    try:sys.exit(main())
    except Exception as error:
        print(f'Startup failed: {error}', flush=True)
        if sys.stdin.isatty():input('Press Enter to close...')
        sys.exit(1)
