"""Actual Remotion MP4s; no AI/audio fixture claims are made here."""
import json
import subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,binary,initialize,environment
from backend.schemas import Storyboard,Scene,Visual,VisualProps

def main():
    initialize()
    destination=ROOT/'output'/'smoke'
    destination.mkdir(parents=True,exist_ok=True)
    story=Storyboard(project_id='smoke',title='A name becomes an address',duration_frames=60,scenes=[Scene(id='scene_001',start_frame=0,end_frame=60,narration='Browser requests an address from DNS.',visual=Visual(component='dns',props=VisualProps(title='A name becomes an address',labels=['Browser','DNS resolver','IP address'],note='Original procedural graphics')))])
    for resolution in (720,1440):
        for orientation in ('youtube','facebook'):
            out=destination/f'{orientation}_{resolution}.mp4'
            request=destination/'request.json'
            request.write_text(json.dumps(dict(storyboard=story.model_dump(),orientation=orientation,output=str(out),scale=resolution/720)),encoding='utf8')
            subprocess.run([binary('node'),str(ROOT/'renderer/scripts/render.mjs'),str(request)],cwd=ROOT/'renderer',env=environment(),check=True)
            probe=subprocess.run([binary('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(out)],capture_output=True,text=True,check=True)
            (destination/f'{orientation}_{resolution}.probe.json').write_text(probe.stdout,encoding='utf8')
            video=json.loads(probe.stdout)['streams'][0]
            expected=(int(resolution*16/9),resolution) if orientation=='youtube' else (resolution,int(resolution*16/9))
            assert (video['width'],video['height'])==expected
            assert video['codec_name']=='h264'
            print(f'VERIFIED {out.name}: {video["width"]}x{video["height"]}',flush=True)
if __name__=='__main__': main()
