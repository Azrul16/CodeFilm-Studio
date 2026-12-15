"""Bounded 12-minute encoding/decoding stress test using synthetic test audio."""
import json
import argparse
from pathlib import Path
import sys
import threading
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psutil
from backend.config import ROOT,binary
from backend.process import Runner
from backend.schemas import Storyboard,Settings
from backend.storage import read_json,write_json,project_dir
from backend.documentary import compose
from backend.rendering import mux
from backend.quality import validate

def main():
    parser=argparse.ArgumentParser();parser.add_argument('project');args=parser.parse_args()
    out=ROOT/'output/stress';out.mkdir(parents=True,exist_ok=True)
    base=project_dir(args.project)
    data=read_json(base/'storyboard/scenes.json');data['scenes']=data['scenes'][:3];data['captions']=[];data['duration_frames']=240;data['fps']=30
    if len(data['scenes'])!=3:raise ValueError('Stress fixture needs a generated project with at least three scenes')
    for scene,start,end in zip(data['scenes'],[0,90,180],[90,180,240]):scene.update(start_frame=start,end_frame=end)
    story=Storyboard.model_validate(data);runner=Runner(out/'cancel',out/'render.log')
    start=time.monotonic();stop=threading.Event();peak=[0];minimum=[psutil.virtual_memory().available]
    def sample():
        owner=psutil.Process()
        while not stop.wait(.25):
            total=0
            for process in [owner,*owner.children(recursive=True)]:
                try:
                    info=process.memory_info();total+=getattr(info,'private',info.rss)
                except psutil.Error:pass
            peak[0]=max(peak[0],total);minimum[0]=min(minimum[0],psutil.virtual_memory().available)
    monitor=threading.Thread(target=sample,daemon=True);monitor.start()
    try:
        settings=Settings(ai=False,captions=False,resolution=720)
        sample_video=out/'hybrid-8s.mp4';ass=compose(story,'youtube',720,sample_video,runner,settings)
        short_voice=out/'synthetic-8s.wav'
        runner.run([binary('ffmpeg'),'-v','warning','-y','-f','lavfi','-i','sine=frequency=180:sample_rate=48000:duration=8','-c:a','pcm_s16le',str(short_voice)])
        captioned=out/'hybrid-8s-captioned.mp4';mux(sample_video,short_voice,captioned,runner,ass)
        # Repeating an encoded hybrid segment stresses container timing and full decode
        # without claiming a 12-minute ASR or creative-direction benchmark.
        silent=out/'synthetic-12m-silent.mp4'
        runner.run([binary('ffmpeg'),'-v','warning','-y','-stream_loop','89','-i',str(captioned),'-an','-c:v','copy','-t','720',str(silent)],timeout=600)
        voice=out/'synthetic-tone.wav'
        runner.run([binary('ffmpeg'),'-v','warning','-y','-f','lavfi','-i','sine=frequency=180:sample_rate=48000:duration=720','-af','volume=0.25','-c:a','pcm_s16le',str(voice)],timeout=600)
        final=out/'synthetic-12m.mp4';mux(silent,voice,final,runner)
        report=validate(final,1280,720,30,720,runner)
        report.update(elapsed_seconds=time.monotonic()-start,peak_owned_private_bytes=peak[0],minimum_system_available_bytes=minimum[0],
                      scope='12-minute concatenation, mux, full decode and timing; one actual 8-second hybrid composition. Synthetic audio; no long-ASR or creative-direction accuracy claim.')
        write_json(out/'report.json',report)
        if not report['passed']:raise RuntimeError(report['checks'])
        print(json.dumps({'passed':True,'elapsed_seconds':report['elapsed_seconds'],'peak_owned_private_bytes':peak[0]}),flush=True)
    finally:stop.set();monitor.join(timeout=2)

if __name__=='__main__':main()
