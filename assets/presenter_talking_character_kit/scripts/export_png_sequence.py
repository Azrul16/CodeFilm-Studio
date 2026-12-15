#!/usr/bin/env python3
"""Export lossless transparent RGBA image frames for editing software."""
import argparse,sys
from pathlib import Path
from lipsync import generate_viseme, visemes_from_wav, demo_seq
p=argparse.ArgumentParser()
p.add_argument('--pose',type=int,required=True,choices=range(1,101),metavar='1..100')
p.add_argument('--audio',type=str,default=None)
p.add_argument('--duration',type=float,default=2.0)
p.add_argument('--fps',type=int,default=12)
p.add_argument('--output-dir',type=str,required=True)
a=p.parse_args()
seq=visemes_from_wav(a.audio,a.fps) if a.audio else demo_seq(round(a.duration*a.fps))
out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
cache={n:generate_viseme(a.pose,n) for n in set(seq)}
for i,n in enumerate(seq,1): cache[n].save(out/f'frame_{i:05}.png',optimize=True)
print(f'Exported {len(seq)} alpha PNG frames at {a.fps} fps to {out}')
