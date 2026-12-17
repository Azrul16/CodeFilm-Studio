"""Render real MP4s sequentially through both adapters and validate the muxed files."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,binary,initialize
from backend.schemas import Settings,Storyboard,Scene,Visual,VisualProps,Caption
from backend.process import Runner
from backend.rendering import render,mux
from backend.documentary import subtitles
from backend.quality import validate


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resolution',type=int,choices=[720,1440],default=720);args=parser.parse_args()
    initialize();work=ROOT/'temp/productions/renderer-verification';work.mkdir(parents=True,exist_ok=True)
    runner=Runner(work/'cancel',ROOT/'logs/renderer-verification.log')
    story=Storyboard(project_id='b'*32,title='DNS verification',duration_frames=60,scenes=[Scene(id='scene_001',start_frame=0,end_frame=60,narration='DNS resolves a name.',visual=Visual(component='dns',props=VisualProps(title='DNS resolution',labels=['Browser','DNS resolver','IP address'])))],captions=[Caption(text='DNS resolves a name.',startMs=0,endMs=2000)])
    audio=work/'diagnostic-audio.wav'
    runner.run([binary('ffmpeg'),'-v','error','-y','-f','lavfi','-i','sine=frequency=220:duration=2:sample_rate=48000',str(audio)])
    reports=[]
    for engine in ('remotion','hyperframes'):
        settings=Settings(render_engine=engine,captions=False,music=False,ai=False)
        for orientation in ('youtube','facebook'):
            directory=work/f'{engine}-{orientation}';directory.mkdir(exist_ok=True)
            silent=directory/'silent.mp4';final=directory/'final.mp4'
            render(story,orientation,args.resolution,silent,runner,settings)
            captions=directory/'captions.ass';subtitles(story,orientation=='facebook',settings.model_copy(update={'captions':True}),captions)
            mux(silent,audio,final,runner,captions)
            w,h=(args.resolution*16//9,args.resolution) if orientation=='youtube' else (args.resolution,args.resolution*16//9)
            report=validate(final,w,h,30,2,runner);assert report['passed'],report
            report['engine']=engine;report['orientation']=orientation
            if engine=='hyperframes':
                first,second=directory/'first.png',directory/'repeat.png'
                render(story,orientation,720,first,runner,settings,still=True,frame=30)
                render(story,orientation,720,second,runner,settings,still=True,frame=30)
                assert hashlib.sha256(first.read_bytes()).digest()==hashlib.sha256(second.read_bytes()).digest()
                report['repeat_frame_identical']=True
            reports.append(report);print(engine,orientation,'passed',flush=True)
    (work/'report.json').write_text(json.dumps({'passed':True,'outputs':reports},indent=2),encoding='utf8')


if __name__=='__main__':main()
