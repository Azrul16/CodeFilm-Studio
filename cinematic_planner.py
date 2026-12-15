"""A reviewed story contract, rather than a keyword-to-random-graphic fallback."""
import hashlib
import json
import sys
from pathlib import Path
from speech_tools import normalize

ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent

def internet_plan(script,audio,duration):
    folder=ROOT/'assets/story-worlds/internet-origins'
    expected=normalize((folder/'script.txt').read_text(encoding='utf8'))
    if normalize(script)!=expected:
        raise ValueError('This narration has no reviewed cinematic storyboard yet. The app will not replace unknown ideas with random diagrams or guessed headlines. A visual plan must be prepared for this script first.')
    plan=json.loads((folder/'plan.json').read_text(encoding='utf8'))
    if abs(duration-plan['duration'])>.08 or hashlib.sha256(Path(audio).read_bytes()).hexdigest()!=plan['sourceSha256']:
        raise ValueError('This script matches the Internet film, but the recording has changed. Its reviewed visual cues must be retimed to the new recording before rendering; old timestamps will not be stretched silently.')
    beats=[]
    for b in plan['beats']:
        beats.append({**b,'kind':'title','world':'internet-origins','gesture':2 if b['id'] in ['question','important','reflect'] else 4,'text':b['text'],'accent':'#0055FF','timingEvidence':plan['letterCueEvidence'] if b['id'] in ['login','letter_l','letter_o','crash'] else 'Reviewed script line and local speech anchors'})
    beats[-1]['end']=duration
    return dict(duration=duration,beats=beats,world='internet-origins',planning='One continuous physical network environment; user-supplied wording only; no keyword fallback.',sourceSha256=plan['sourceSha256'])

def write_plan(board,folder):
    def ts(t):return f'{int(t)//60:02}:{t%60:05.2f}'
    lines=['# Cinematic visual plan','','| Time | Narration | Primary visual | Exact visible text | Camera |','|---|---|---|---|---|']
    for b in board['beats']:lines.append('| '+' | '.join([ts(b['start'])+' - '+ts(b['end']),b['narration'],b['visual'],b['text'] or '(none)',b['camera']])+' |')
    (Path(folder)/'storyboard.md').write_text('\n'.join(lines),encoding='utf8')

def write_reviewed_captions(board,folder):
    """Optional SRT uses the author's wording, not mistranscribed names/dates."""
    def stamp(t):
        ms=round(t*1000)
        return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    groups=[];cues=[]
    for i,b in enumerate(board['beats']):
        tokens=b['narration'].split();span=b['end']-b['start']
        words=[dict(text=t,start=b['start']+span*j/len(tokens),end=b['start']+span*(j+1)/len(tokens)) for j,t in enumerate(tokens)]
        groups.append(dict(start=b['start'],end=b['end'],words=words))
        cues.append(f"{i+1}\n{stamp(b['start'])} --> {stamp(b['end'])}\n{b['narration']}")
    folder=Path(folder)
    (folder/'captions.json').write_text(json.dumps(dict(mode='reviewed-lines',wordTiming='Interpolated within the reviewed line; not phoneme alignment',segments=groups),ensure_ascii=False),encoding='utf8')
    (folder/'captions.srt').write_text('\n\n'.join(cues),encoding='utf8')
