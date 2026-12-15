"""Render every delivered component in both orientations, plus deterministic repeats."""
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,binary,initialize,environment
from backend.schemas import COMPONENTS,Storyboard,Scene,Visual,VisualProps
from backend.storage import fingerprint,write_json

def main():
    initialize();out=ROOT/'output/components';out.mkdir(parents=True,exist_ok=True)
    scenes=[]
    for i,kind in enumerate(COMPONENTS):
        props=VisualProps(title=f'{kind.title()} · প্রযুক্তির গল্প',labels=['Input','Process','Output'],values=[32,68,90],code='const address = await resolve(domain);\nconst response = await fetch(address);\nreturn response.json();',note='Original procedural technical illustration')
        scenes.append(Scene(id=f'scene_{i+1:03}',start_frame=i*60,end_frame=(i+1)*60,narration='বাংলা প্রযুক্তি ও English text.',visual=Visual(component=kind,props=props)))
    story=Storyboard(project_id='component-test',title='Registry fixtures',duration_frames=len(scenes)*60,scenes=scenes)
    for orientation in ('youtube','facebook'):
        targets=[{'frame':i*60+35,'output':str(out/f'{orientation}-{kind}.png')} for i,kind in enumerate(COMPONENTS)]
        targets.extend({'frame':i*60+35,'output':str(out/f'{orientation}-{kind}-repeat.png')} for i,kind in reversed(list(enumerate(COMPONENTS))))
        request=out/'request.json';write_json(request,{'storyboard':story.model_dump(),'orientation':orientation,'output':str(out/'unused'),'frames':targets,'scale':.5})
        subprocess.run([binary('node'),str(ROOT/'renderer/scripts/render.mjs'),str(request)],cwd=ROOT/'renderer',env=environment(),check=True)
        for kind in COMPONENTS:
            assert fingerprint(out/f'{orientation}-{kind}.png')==fingerprint(out/f'{orientation}-{kind}-repeat.png'),f'Non-deterministic random-access render: {kind}'
    write_json(out/'report.json',{'passed':True,'components':list(COMPONENTS),'orientations':['youtube','facebook'],'deterministic_repeat':True})
    print('COMPONENT SMOKE PASSED',flush=True)
if __name__=='__main__':main()
