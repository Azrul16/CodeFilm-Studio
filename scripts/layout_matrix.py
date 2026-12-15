"""Render maximum-length Bengali/English labels across all themes and layouts."""
import json
import argparse
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,binary,environment
from backend.schemas import COMPONENTS,THEMES,Storyboard,Scene,Visual,VisualProps
from backend.storage import write_json

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--component',action='append',choices=COMPONENTS);parser.add_argument('--theme',choices=THEMES);parser.add_argument('--orientation',choices=['youtube','facebook']);args=parser.parse_args()
    selected_themes=[args.theme] if args.theme else THEMES;orientations=[args.orientation] if args.orientation else ('youtube','facebook')
    out=ROOT/'output/layout-matrix';out.mkdir(parents=True,exist_ok=True)
    scenes=[]
    for i,kind in enumerate(args.component or COMPONENTS):
        text='বাংলা প্রযুক্তি এবং English explanation '+('configuration'*5)
        props=VisualProps(title=(text+' '+text)[:140],labels=[(str(j)+' '+text)[:80] for j in range(6)],values=[10,15,20,25,18,12],code='const response = await fetch(url);\nreturn response.json();',note=text[:120])
        scenes.append(Scene(id=f'scene_{i+1:03}',start_frame=i*60,end_frame=(i+1)*60,narration=text,visual=Visual(component=kind,props=props)))
    reports=[]
    for theme in selected_themes:
        story=Storyboard(project_id='layout-matrix',title='Long label fixtures',theme=theme,duration_frames=len(scenes)*60,scenes=scenes)
        for orientation in orientations:
            targets=[{'frame':i*60+35,'output':str(out/f'{theme}-{orientation}-{kind}.png')} for i,kind in enumerate(args.component or COMPONENTS)]
            request=out/'request.json';write_json(request,{'storyboard':story.model_dump(),'orientation':orientation,'output':str(out/'unused'),'frames':targets,'scale':.5})
            subprocess.run([binary('node'),str(ROOT/'renderer/scripts/render.mjs'),str(request)],cwd=ROOT/'renderer',env=environment(),check=True)
            reports.append({'theme':theme,'orientation':orientation,'count':len(targets)})
            write_json(out/(f'report-{args.theme}-{args.orientation}.json' if args.theme or args.orientation or args.component else 'report.json'),{'passed':len(reports)==len(selected_themes)*len(orientations),'completed':reports})
            print('MATRIX',theme,orientation,'PASSED',flush=True)
    print('LAYOUT MATRIX PASSED',flush=True)

if __name__=='__main__':main()
