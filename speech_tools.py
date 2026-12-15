"""Unicode-safe audio-first matching and conservative, auditable speech edits."""
import difflib
import json
from pathlib import Path
import threading
import time
import unicodedata
import wave

def normalize(text):
    text=unicodedata.normalize('NFC',text).casefold()
    return ''.join(str(unicodedata.decimal(c)) if unicodedata.category(c)=='Nd' else c for c in text if unicodedata.category(c)[0] in 'LNM')

def display_word(text):
    return ''.join(c for c in unicodedata.normalize('NFC',text) if unicodedata.category(c)[0] in 'LNM' or c in "'-")

def bengali_orthography(words,language):
    """Indic-block transliteration only; retain raw model output separately."""
    letters=''.join(w['text'] for w in words)
    deva=sum('\u0900'<=c<='\u097f' for c in letters);bengali=sum('\u0980'<=c<='\u09ff' for c in letters)
    if language!='bn' or deva<=bengali:return words,False
    def transliterate(text):
        # Danda punctuation is shared. Some Devanagari-specific characters have
        # no Bengali counterpart and are left as received rather than invented.
        return ''.join(chr(ord(c)+128) if '\u0901'<=c<='\u0954' and unicodedata.category(chr(ord(c)+128))!='Cn' else c for c in text)
    return [{**w,'text':transliterate(w['text'])} for w in words],True

def language_hint(script):
    letters=[c for c in script if unicodedata.category(c).startswith('L')]
    return 'bn' if letters and sum('\u0980'<=c<='\u09ff' for c in letters)/len(letters)>.3 else None

class Heartbeat:
    def __init__(self,emit,label,interval=8):self.emit=emit;self.label=label;self.interval=interval;self.done=threading.Event()
    def __enter__(self):
        self.start=time.monotonic()
        def tick():
            while not self.done.wait(self.interval):self.emit(f'{self.label}: still working locally ({time.monotonic()-self.start:.0f}s elapsed).')
        self.thread=threading.Thread(target=tick,daemon=True);self.thread.start();return self
    def __exit__(self,*args):self.done.set();self.thread.join()

def split_words(words):
    result=[]
    for w in words:
        tokens=w['text'].strip().split()
        for i,token in enumerate(tokens):
            result.append({**w,'text':token,'start':w['start']+(w['end']-w['start'])*i/len(tokens),'end':w['start']+(w['end']-w['start'])*(i+1)/len(tokens)})
    return result

def match(script,words):
    tokens=script.split();a=[normalize(t) for t in tokens];b=[normalize(w['text']) for w in words]
    matcher=difflib.SequenceMatcher(a=a,b=b,autojunk=False);mapping={}
    for tag,i,j,x,y in matcher.get_opcodes():
        if tag=='equal':
            mapping.update((x+k,i+k) for k in range(j-i) if a[i+k])
        elif tag=='replace' and j-i==y-x and j-i<=8:
            for k in range(j-i):
                aa,bb=a[i+k],b[x+k]
                if min(len(aa),len(bb))>=4 and difflib.SequenceMatcher(a=aa,b=bb).ratio()>=.86:mapping[x+k]=i+k
    if len(a)*len(b)<=2_500_000:
        # Greedy matching can throw away most anchors when a talk repeats an
        # example. Global LCS keeps the largest ordered set of exact anchors.
        trace=bytearray(len(a)*len(b));previous=[0]*(len(b)+1)
        for i,aa in enumerate(a):
            current=[0]*(len(b)+1)
            for j,bb in enumerate(b):
                if aa and aa==bb:current[j+1]=previous[j]+1;trace[i*len(b)+j]=0
                elif previous[j+1]>=current[j]:current[j+1]=previous[j+1];trace[i*len(b)+j]=1
                else:current[j+1]=current[j];trace[i*len(b)+j]=2
            previous=current
        exact={};i,j=len(a)-1,len(b)-1
        while i>=0 and j>=0:
            direction=trace[i*len(b)+j]
            if direction==0:exact[j]=i;i-=1;j-=1
            elif direction==1:i-=1
            else:j-=1
        if len(exact)>len(mapping):
            mapping=exact
            anchors=[(-1,-1)]+sorted((j,i) for j,i in exact.items())+[(len(b),len(a))]
            for (x,i),(y,j) in zip(anchors,anchors[1:]):
                if y-x==j-i and 1<y-x<=9:
                    for k in range(1,y-x):
                        aa,bb=a[i+k],b[x+k]
                        if min(len(aa),len(bb))>=4 and difflib.SequenceMatcher(a=aa,b=bb).ratio()>=.86:mapping[x+k]=i+k
    corrected=[{**w,'text':tokens[mapping[i]] if i in mapping else w['text']} for i,w in enumerate(words)]
    return corrected,dict(matchRatio=len(set(mapping.values()))/max(1,len(tokens)),matchedWords=len(set(mapping.values())),scriptWords=len(tokens),spokenWords=len(words),unmatchedScriptWords=[t for i,t in enumerate(tokens) if i not in set(mapping.values())],mapping=mapping,policy='Audio timestamps and spoken words are retained; only supported script corrections are applied.')

def plan_edits(words,script,ratio,duration):
    """No script-based deletion of arbitrary unmatched speech or semantic fillers."""
    edits=[];tokens=[normalize(w['text']) for w in words];script_tokens=[normalize(t) for t in script.split()]
    # Remove only an immediate short duplicated attempt not requested by the script.
    if ratio>=.55:
        for i in range(len(words)-1):
            w,n=words[i:i+2];token=tokens[i]
            intentional=any(a==token and b==token for a,b in zip(script_tokens,script_tokens[1:]))
            isolated=i==0 or tokens[i-1]!=token
            context=([tokens[i-1]] if i else [])+[token]+([tokens[i+2]] if i+2<len(tokens) else [])
            supported=any(script_tokens[j:j+len(context)]==context for j in range(len(script_tokens)))
            # CTC exposes token times, but no calibrated word probabilities.
            # In that case require strong overall script agreement and matching
            # adjacent context, rather than inventing confidence scores.
            confidence=min(w.get('probability',0),n.get('probability',0))>=.8 or (w.get('source')=='ctc' and n.get('source')=='ctc' and ratio>=.85 and len(context)>=2 and supported)
            if token and token==tokens[i+1] and isolated and not intentional and 0<=n['start']-w['end']<=.35 and .06<=w['end']-w['start']<=.7 and confidence:
                left=words[i-1]['end'] if i else 0
                if w['start']-left>=.035 and n['start']-w['end']>=.035:
                    edits.append(dict(start=max(left+.015,w['start']-.012),end=min(n['start']-.015,w['end']+.012),reason='short repeated attempt',text=w['text']))
        for size in (2,3):
            for i in range(len(words)-2*size+1):
                phrase=tokens[i:i+size]
                if not all(phrase) or phrase!=tokens[i+size:i+2*size]:continue
                intentional=any(script_tokens[j:j+2*size]==phrase+phrase for j in range(len(script_tokens)))
                context=([tokens[i-1]] if i else [])+phrase+([tokens[i+2*size]] if i+2*size<len(tokens) else [])
                supported=any(script_tokens[j:j+len(context)]==context for j in range(len(script_tokens)))
                attempt=words[i:i+size];left=words[i-1]['end'] if i else 0;right=words[i+size]['start']
                evidence=min(w.get('probability',0) for w in words[i:i+2*size])>=.8 or (ratio>=.85 and supported and len(context)>size and all(w.get('source')=='ctc' for w in words[i:i+2*size]))
                if not intentional and evidence and .06<attempt[-1]['end']-attempt[0]['start']<=1.6 and attempt[0]['start']-left>=.035 and .035<=right-attempt[-1]['end']<=.35:
                    edits.append(dict(start=attempt[0]['start']-.012,end=attempt[-1]['end']+.012,reason='short repeated phrase attempt',text=' '.join(w['text'] for w in attempt)))
        for i,w in enumerate(words):
            token=tokens[i]
            neighbors=([tokens[i-1]] if i else [])+([tokens[i+1]] if i+1<len(tokens) else [])
            context=any(script_tokens[j:j+len(neighbors)]==neighbors for j in range(len(script_tokens)))
            evidence=w.get('probability',0)>=.85 or (w.get('source')=='ctc' and ratio>=.9 and len(neighbors)==2 and context)
            if token in {'um','uh','erm','উম','উহ'} and token not in script_tokens and evidence and .05<w['end']-w['start']<.8:
                left=words[i-1]['end'] if i else 0;right=words[i+1]['start'] if i+1<len(words) else duration
                if w['start']-left>.035 and right-w['end']>.035:edits.append(dict(start=w['start']-.01,end=w['end']+.01,reason='isolated filler sound',text=w['text']))
    # Only a measured quiet portion of these pause candidates will actually be cut.
    for a,b in zip(words,words[1:]):
        if b['start']-a['end']>1.6:edits.append(dict(start=a['end']+.38,end=b['start']-.38,reason='long quiet pause',text=''))
    edits.sort(key=lambda e:e['start']);chosen=[];removed=0
    for e in edits:
        length=e['end']-e['start']
        if length<=0 or (chosen and e['start']<chosen[-1]['end']) or removed+length>duration*.1 or len(chosen)>=30:continue
        chosen.append(e);removed+=length
    return chosen

def apply_edits(source,destination,words,edits):
    import numpy as np
    with wave.open(str(source),'rb') as wav:
        rate,channels,width,total=wav.getframerate(),wav.getnchannels(),wav.getsampwidth(),wav.getnframes()
        if width!=2:raise ValueError('Speech cleanup expects prepared 16-bit PCM narration')
        verified=[]
        for e in edits:
            a=max(0,round(e['start']*rate));b=min(total,round(e['end']*rate))
            if b<=a:continue
            if e['reason']=='long quiet pause':
                wav.setpos(a);samples=np.frombuffer(wav.readframes(b-a),dtype='<i2').astype('float32')/32768
                # Check every 20ms block; one quiet average cannot conceal a spoken word.
                blocks=[samples[i:i+int(rate*.02)*channels] for i in range(0,len(samples),int(rate*.02)*channels)]
                if any(float(np.sqrt(np.mean(block*block)))>.004 for block in blocks if len(block)):continue
            verified.append({**e,'start':a/rate,'end':b/rate})
        if not verified:return words,[],total/rate
        keep=[];cursor=0
        for e in verified:
            a,b=round(e['start']*rate),round(e['end']*rate);keep.append((cursor,a));cursor=b
        keep.append((cursor,total))
        with wave.open(str(destination),'wb') as output:
            output.setparams(wav.getparams());fade=max(1,round(rate*.008))
            for i,(a,b) in enumerate(keep):
                if b<=a:continue
                wav.setpos(a);pos=a
                while pos<b:
                    count=min(32768,b-pos);data=np.frombuffer(wav.readframes(count),dtype='<i2').copy().reshape(-1,channels)
                    n=min(fade,len(data))
                    if i and pos==a:data[:n]=(data[:n].astype('float32')*np.linspace(0,1,n)[:,None]).astype('<i2')
                    if i<len(keep)-1 and pos+count==b:data[-n:]=(data[-n:].astype('float32')*np.linspace(1,0,n)[:,None]).astype('<i2')
                    output.writeframesraw(data.tobytes());pos+=count
    def remap(t):return t-sum(max(0,min(t,e['end'])-e['start']) for e in verified)
    result=[]
    for w in words:
        if any(w['start']>=e['start']-.001 and w['end']<=e['end']+.001 for e in verified):continue
        a,b=remap(w['start']),remap(w['end'])
        if b>a+.005:result.append({**w,'start':max(0,a),'end':max(0,b)})
    duration=(total-sum(round(e['end']*rate)-round(e['start']*rate) for e in verified))/rate
    return result,verified,duration
