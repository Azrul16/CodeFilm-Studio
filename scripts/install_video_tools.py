"""Install the pinned editing utilities entirely inside this workspace."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,environment

VIDEO_USE_REVISION='43cfc566833548093455c9d4a46bd69913b7e552'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--skip-packages',action='store_true');args=parser.parse_args()
    if Path(sys.prefix).resolve()!=(ROOT/'.venv').resolve():raise RuntimeError('Run with .venv/Scripts/python.exe')
    env=environment();env['PATH']=str(ROOT/'.runtime/node')+os.pathsep+str(ROOT/'.runtime/ffmpeg')+os.pathsep+env.get('PATH','')
    def run(command):subprocess.run([str(x) for x in command],cwd=ROOT,env=env,check=True)
    if not args.skip_packages:run([sys.executable,'-m','pip','install','-r',ROOT/'requirements.lock.txt'])
    source=ROOT/'.runtime/video-use'
    if not source.exists():
        run(['git','clone','--no-checkout','https://github.com/browser-use/video-use.git',source])
        run(['git','-C',source,'checkout','--detach',VIDEO_USE_REVISION])
    revision=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],env=env,text=True).strip()
    if revision!=VIDEO_USE_REVISION:raise RuntimeError('Existing video-use revision differs; preserve local changes and use the pinned source for reproducible verification.')
    run([sys.executable,'-m','pip','install','--no-deps','--no-build-isolation','-e',source])
    print('Local helpers installed. The project wrapper uses offline Whisper, not the upstream cloud transcriber.')


if __name__=='__main__':main()
