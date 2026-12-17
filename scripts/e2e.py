"""Drive the real API and worker; validate all generated artifacts."""
import argparse
import json
import sys
import time
from pathlib import Path
import httpx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8000);parser.add_argument('--resolution',type=int,default=1440);parser.add_argument('--ai',action='store_true');parser.add_argument('--render-engine',choices=['remotion','hyperframes'],default='remotion');args=parser.parse_args()
    client=httpx.Client(base_url=f'http://127.0.0.1:{args.port}/api/v1',headers={'X-TechMotion':'local'},timeout=60)
    def post(url,**kwargs):r=client.post(url,**kwargs);r.raise_for_status();return r.json()
    settings={'resolution':args.resolution,'ai':args.ai,'research':False,'offline':True,'transcription':True,'sfx':True,'render_engine':args.render_engine}
    project=post('/projects',json={'name':f'Original DNS test · {args.resolution}p','settings':settings});pid=project['id']
    fixtures=ROOT/'tests/fixtures/techmotion'
    post(f'/projects/{pid}/script',data={'text':(fixtures/'script.txt').read_text(encoding='utf8')})
    with (fixtures/'voice.wav').open('rb') as audio:post(f'/projects/{pid}/voiceover',files={'file':('voice.wav',audio,'audio/wav')})
    job=post(f'/projects/{pid}/generate',json=settings);jid=job['id'];previous=None;start=time.monotonic()
    while time.monotonic()-start<3600:
        current=client.get('/jobs/'+jid).json()
        state=(current['state'],current['stage'],round(current['percent']/10)*10)
        if state!=previous:print(state,flush=True);previous=state
        if current['state'] in ('failed','cancelled','interrupted'):raise RuntimeError(current['error'])
        if current['state']=='completed':break
        time.sleep(2)
    else:raise TimeoutError('E2E timed out')
    details=client.get('/projects/'+pid).json();videos=[a for a in details['artifacts'] if a['kind']=='video'];assert len(videos)==2
    quality=next(a for a in details['artifacts'] if a['kind']=='quality');report=client.get('/artifacts/'+quality['id']).json();assert report['passed'],report
    result={'project_id':pid,'job_id':jid,'elapsed_seconds':time.monotonic()-start,'quality':report}
    (ROOT/'output'/f'e2e-{args.resolution}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('E2E PASSED',pid,flush=True)
if __name__=='__main__':main()
