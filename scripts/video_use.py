"""Project-local video-use helpers, with local Whisper replacing cloud Scribe."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,binary,environment,initialize


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('helper',choices=['grade','timeline','render','pack','transcribe'])
    parser.add_argument('arguments',nargs=argparse.REMAINDER)
    args=parser.parse_args();initialize();env=environment()
    env['PATH']=os.pathsep.join([str(ROOT/'.runtime/node'),str(ROOT/'.runtime/ffmpeg'),env.get('PATH','')])
    env.update(MPLBACKEND='Agg',MPLCONFIGDIR=str(ROOT/'.cache/matplotlib'),NUMBA_CACHE_DIR=str(ROOT/'.cache/numba'))
    values=args.arguments
    if args.helper=='transcribe':
        if len(values)>=2 and not values[0].startswith('-'):
            if Path(values[0]).resolve()==Path(values[1]).resolve():raise ValueError('Choose a separate transcript output; originals are preserved')
            Path(values[1]).parent.mkdir(parents=True,exist_ok=True)
        command=[sys.executable,'-m','backend.transcribe',*values]
        if '--offline' not in values:command.append('--offline')
    else:
        helper={'grade':'grade.py','timeline':'timeline_view.py','render':'render.py','pack':'pack_transcripts.py'}[args.helper]
        source=ROOT/'.runtime/video-use/helpers'/helper
        if not source.is_file():raise RuntimeError('Run scripts/install_video_tools.py first')
        if args.helper=='timeline' and len(values)>=3 and not values[0].startswith('-'):
            probe=json.loads(subprocess.check_output([binary('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',values[0]],env=env))
            video=next(s for s in probe['streams'] if s['codec_type']=='video')
            duration=float(video.get('duration') or probe['format']['duration'])
            a,b=map(float,video['avg_frame_rate'].split('/'));fps=a/max(1,b)
            if float(values[2])>=duration:
                # The upstream helper formats seeks to three decimals; round down
                # so its final seek cannot land just after the last frame PTS.
                values[2]=str(max(0,math.floor((duration-1/max(1,fps))*1000)/1000))
        for flag in ('-o','--output'):
            if flag in values:
                index=values.index(flag)
                if index+1<len(values):
                    if values and not values[0].startswith('-') and Path(values[0]).resolve()==Path(values[index+1]).resolve():raise ValueError('Choose a separate output; originals are preserved')
                    Path(values[index+1]).parent.mkdir(parents=True,exist_ok=True)
        command=[sys.executable,str(source),*values]
    return subprocess.run(command,cwd=ROOT,env=env).returncode


if __name__=='__main__':raise SystemExit(main())
