"""Exercise the installed local editing tools on small deterministic fixtures."""
import argparse
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,binary,environment,initialize


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--speech',action='store_true');args=parser.parse_args()
    initialize();env=environment()
    env['PATH']=os.pathsep.join([str(ROOT/'.runtime/node'),str(ROOT/'.runtime/ffmpeg'),env.get('PATH','')])
    env.update(MPLBACKEND='Agg',MPLCONFIGDIR=str(ROOT/'.cache/matplotlib'),NUMBA_CACHE_DIR=str(ROOT/'.cache/numba'))
    os.environ.update(env)
    work=ROOT/'temp/productions/tool-verification';work.mkdir(parents=True,exist_ok=True)
    versions={name:metadata.version(name) for name in ['faster-whisper','video-use','scenedetect-headless','opencv-python-headless','pillow','librosa','soundfile','noisereduce','yt-dlp']}
    def run(command):
        result=subprocess.run([str(x) for x in command],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace',timeout=600)
        if result.returncode:raise RuntimeError(result.stdout[-2500:])
        return result.stdout
    versions['node']=run([binary('node'),'--version']).strip()
    versions['ffmpeg']=run([binary('ffmpeg'),'-version']).splitlines()[0]
    versions['ffprobe']=run([binary('ffprobe'),'-version']).splitlines()[0]
    for package in ('remotion','hyperframes'):
        versions[package]=json.loads((ROOT/'renderer/node_modules'/package/'package.json').read_text(encoding='utf8'))['version']
    source=work/'source.mp4'
    run([binary('ffmpeg'),'-v','error','-y','-f','lavfi','-i','color=c=red:s=320x180:r=30:d=1',
         '-f','lavfi','-i','color=c=blue:s=320x180:r=30:d=1','-f','lavfi','-i','sine=frequency=220:sample_rate=48000:duration=2',
         '-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0[v]','-map','[v]','-map','2:a','-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p','-c:a','aac',source])
    import cv2
    cap=cv2.VideoCapture(str(source));assert cap.isOpened();assert cap.get(cv2.CAP_PROP_FRAME_COUNT)==60
    ok,red=cap.read();cap.set(cv2.CAP_PROP_POS_FRAMES,35);ok2,blue=cap.read();cap.release()
    assert ok and ok2 and red[:,:,2].mean()>200 and blue[:,:,0].mean()>200
    from scenedetect import detect,ContentDetector
    scenes=detect(str(source),ContentDetector(threshold=20,min_scene_len=10),show_progress=False)
    assert len(scenes)==2 and scenes[1][0].frame_num==30,scenes
    from PIL import Image
    sheet=Image.new('RGB',(640,180));sheet.paste(Image.fromarray(cv2.cvtColor(red,cv2.COLOR_BGR2RGB)),(0,0));sheet.paste(Image.fromarray(cv2.cvtColor(blue,cv2.COLOR_BGR2RGB)),(320,0));sheet.save(work/'contact-sheet.png')
    import numpy as np
    import soundfile as sf
    import librosa
    import noisereduce as nr
    rate=48000;t=np.arange(rate,dtype=float)/rate;rng=np.random.default_rng(42)
    noise=rng.normal(0,.025,rate);noisy=noise+.15*np.sin(2*np.pi*220*t)*(t>.25)
    sf.write(work/'noisy.wav',noisy,rate,subtype='PCM_16');samples,sr=sf.read(work/'noisy.wav')
    rms=librosa.feature.rms(y=samples);assert sr==rate and np.isfinite(rms).all() and rms.max()>0
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    figure=Figure(figsize=(5,2));FigureCanvasAgg(figure)
    figure.subplots().plot(np.arange(rms.shape[1]),rms[0]);figure.savefig(work/'audio-rms.png')
    clean=nr.reduce_noise(y=samples,sr=rate,stationary=True,y_noise=samples[:12000],prop_decrease=.8,n_fft=512,hop_length=128,chunk_size=48000,padding=4096)
    assert clean.shape==samples.shape and np.isfinite(clean).all()
    assert np.sqrt(np.mean(clean[:8000]**2))<np.sqrt(np.mean(samples[:8000]**2))
    sf.write(work/'denoised.wav',clean,rate,subtype='PCM_16')
    helpers=ROOT/'.runtime/video-use/helpers';edit=work/'edit';edit.mkdir(exist_ok=True)
    run([sys.executable,helpers/'grade.py',source,'-o',edit/'graded.mp4','--filter','eq=contrast=1.02:saturation=1.02'])
    run([sys.executable,ROOT/'scripts/video_use.py','timeline',source,'0','2','--n-frames','4','-o',edit/'timeline.png'])
    assert (edit/'timeline.png').stat().st_size>1000
    run([binary('ffmpeg'),'-v','error','-i',edit/'graded.mp4','-f','null','-'])
    edl=edit/'edl.json'
    edl.write_text(json.dumps({'sources':{'sample':str(source)},'ranges':[{'source':'sample','start':0,'end':1},{'source':'sample','start':1,'end':2}],'grade':''}),encoding='utf8')
    run([sys.executable,ROOT/'scripts/video_use.py','render',edl,'-o',edit/'cut.mp4','--draft','--no-subtitles','--no-loudnorm'])
    run([binary('ffmpeg'),'-v','error','-i',edit/'cut.mp4','-f','null','-'])
    cut_probe=json.loads(run([binary('ffprobe'),'-v','error','-show_format','-of','json',edit/'cut.mp4']))
    assert abs(float(cut_probe['format']['duration'])-2)<.15
    assert run([sys.executable,'-m','yt_dlp','--version']).strip()==versions['yt-dlp']
    speech=None
    if args.speech:
        output=work/'transcript.json'
        run([sys.executable,'-m','backend.transcribe',ROOT/'tests/fixtures/techmotion/voice.wav',output,'--model','base','--offline','--script-file',ROOT/'tests/fixtures/techmotion/script.txt'])
        transcript=json.loads(output.read_text(encoding='utf8'));assert transcript['words']
        speech={'language':transcript['language'],'words':len(transcript['words']),'note':'English development fixture; does not establish Bengali recognition accuracy.'}
    result={'passed':True,'versions':versions,'scene_cut_frame':scenes[1][0].frame_num,'video_use_grade_decode':True,'video_use_edl_decode':True,'timeline_image':str(edit/'timeline.png'),'matplotlib_plot':True,'noise_fixture_reduction':True,'speech':speech,
            'cloud_helpers':'ElevenLabs Scribe was not configured or called; local Whisper is used.'}
    (work/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
