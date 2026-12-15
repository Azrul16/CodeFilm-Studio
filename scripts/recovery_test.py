"""Real render cancellation and retry, also producing 720p outputs."""
import json
from pathlib import Path
import sys
import time
import httpx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT

def main():
    client=httpx.Client(base_url='http://127.0.0.1:8000/api/v1',headers={'X-TechMotion':'local'},timeout=60)
    def post(path,**kw):r=client.post(path,**kw);r.raise_for_status();return r.json()
    options={'resolution':720,'ai':False,'offline':True,'research':False,'transcription':True}
    p=post('/projects',json={'name':'Cancellation and checkpoint recovery','settings':options});pid=p['id'];fixture=ROOT/'tests/fixtures/techmotion'
    post(f'/projects/{pid}/script',data={'text':(fixture/'script.txt').read_text(encoding='utf8')})
    with (fixture/'voice.wav').open('rb') as voice:post(f'/projects/{pid}/voiceover',files={'file':('voice.wav',voice)})
    jid=post(f'/projects/{pid}/generate',json=options)['id'];start=time.monotonic()
    while time.monotonic()-start<600:
        state=client.get('/jobs/'+jid).json()
        if state['state']=='failed':raise RuntimeError(state['error'])
        if state['stage']=='youtube_render' and state['percent']>5:
            post(f'/jobs/{jid}/cancel');break
        time.sleep(.3)
    else:raise TimeoutError('No cancellable render stage observed')
    while client.get('/jobs/'+jid).json()['state'] not in ('cancelled','failed'):time.sleep(.3)
    assert client.get('/jobs/'+jid).json()['state']=='cancelled'
    checkpoint=ROOT/'projects'/pid/'checkpoints/audio.json';original_mtime=checkpoint.stat().st_mtime
    retry=post(f'/jobs/{jid}/retry')['id'];start=time.monotonic()
    while time.monotonic()-start<1200:
        state=client.get('/jobs/'+retry).json()
        if state['state']=='failed':raise RuntimeError(state['error'])
        if state['state']=='completed':break
        time.sleep(1)
    else:raise TimeoutError('Retry did not finish')
    assert checkpoint.stat().st_mtime==original_mtime,'Audio checkpoint unexpectedly recomputed'
    quality=json.loads((ROOT/'projects'/pid/'output/quality_report.json').read_text(encoding='utf8'));assert quality['passed']
    result={'passed':True,'cancelled_job':jid,'resumed_job':retry,'project_id':pid,'audio_checkpoint_reused':True,'quality':quality}
    (ROOT/'output/recovery-test.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print('RECOVERY TEST PASSED',pid,flush=True)
if __name__=='__main__':main()
