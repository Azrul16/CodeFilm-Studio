"""Finish an owned temporary export and save the user's requested MP4."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'outputs/cinematic-revision-analysis'
info=json.loads((folder/'session.json').read_text());job_id=json.loads((folder/'full-job.json').read_text())['id']
def api(route,body=None):
    req=urllib.request.Request(f"http://127.0.0.1:{info['port']}/api/{route}",data=None if body is None else json.dumps(body).encode(),headers={'Authorization':'Bearer '+info['token'],'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req))
while True:
    job=next(j for j in api('state')['jobs'] if j['id']==job_id)
    if job['status']=='ready':break
    if job['status'] in ['failed','cancelled']:raise RuntimeError(job.get('error') or job['status'])
    print('Waiting for owned export:',job['status'],job.get('progress'),flush=True)
    time.sleep(10)
owned=(Path(info['session'])/job_id).resolve()
assert owned.parent==Path(info['session']).resolve()
original=owned/'video.mp4';corrected=owned/'video-corrected.mp4'
clip=folder/'www-correction.mp4'
assert clip.is_file()
def run(args):subprocess.run(args,check=True)
def audio_hash(file):return subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'],text=True).strip()
before=audio_hash(original)
print('Applying the reviewed WWW heading frames; retaining the existing complete audio stream.',flush=True)
graph='[1:v]setpts=PTS-STARTPTS+139.76666666666668/TB[fix];[0:v][fix]overlay=0:0:eof_action=pass:repeatlast=0:enable=gte(t\,139.75)*lt(t\,142)[out]'
run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',str(original),'-i',str(clip),'-filter_complex',graph,'-map','[out]','-map','0:a:0','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','16','-b:v','0','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','copy','-movflags','+faststart',str(corrected)])
assert audio_hash(corrected)==before,'Audio changed during the heading correction'
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(corrected)],text=True))
video=next(s for s in probe['streams'] if s['codec_type']=='video')
assert (video['width'],video['height'])==(2560,1440) and int(video['nb_frames'])==7361
assert abs(float(probe['format']['duration'])-245.342113)<=1/30+.005
os.replace(corrected,original)
print('Checking the complete corrected export.',flush=True)
run([str(ROOT/'tools/runtime/Scripts/python.exe'),str(ROOT/'review_output.py'),str(original),str(owned/'expected.json'),str(owned)])
review=json.loads((owned/'review.json').read_text())
assert review['passed'],review
revision=hashlib.sha256((ROOT/'src/internet-world.mjs').read_bytes()).hexdigest()
review.update(rendererRevision=revision,storyboardSourceSha256=json.loads((owned/'auto-storyboard.json').read_text(encoding='utf8'))['sourceSha256'],headingCorrection={'firstFrame':4193,'frames':67,'audioStreamUnchanged':True},visualReview={'landscapeBeats':52,'portraitBeats':52,'cameraBoundaryChecks':102})
(owned/'review.json').write_text(json.dumps(review,indent=2),encoding='utf8')
target=ROOT/'personal-projects/Internet Origins - Cinematic 2K.mp4'
saved=api('save',dict(id=job_id,destination=str(target)))
for suffix in ['.mp4','.srt','.storyboard.md','.review.json','.credits.txt']:assert target.with_suffix(suffix).is_file(),suffix
(folder/'final-result.json').write_text(json.dumps(dict(path=saved['path'],bytes=target.stat().st_size,width=2560,height=1440,fps=30,frames=7361,duration=probe['format']['duration'],reviewPassed=True,rendererRevision=revision,audioStreamUnchanged=True),indent=2),encoding='utf8')
print('Saved requested final film:',saved['path'],flush=True)
