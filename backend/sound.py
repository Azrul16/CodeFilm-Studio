"""Original procedural cues, streamed to disk with a fixed-size sample buffer."""
from array import array
import math
from pathlib import Path
import sys
import wave

RATE=48000

def cues(duration:float,scenes:list, fps:int,sfx:bool,outro:bool) -> list[dict]:
    events=[];previous=-10.0
    if sfx:
        for scene in scenes[1:]:
            at=scene.start_frame/fps
            if at-previous<6 or at>duration-.8:continue
            kind='click' if scene.visual.component in ('code','terminal','api','dns','network','pipeline','cluster') else 'whoosh'
            events.append({'time':at,'kind':kind,'duration':.12 if kind=='click' else .22,'gain':.025})
            previous=at
            if len(events)>=24:break
    if outro:
        length=min(.42,duration)
        events.append({'time':max(0,duration-length),'kind':'outro','duration':length,'gain':.04})
    return events

def synthesize(path:Path,duration:float,events:list[dict]) -> None:
    total=round(duration*RATE)
    with wave.open(str(path),'wb') as output:
        output.setparams((1,2,RATE,0,'NONE','not compressed'))
        for start in range(0,total,RATE):
            samples=array('h',[0])*min(RATE,total-start)
            for event in events:
                first=round(event['time']*RATE);length=max(1,round(event['duration']*RATE))
                for index in range(max(start,first),min(start+len(samples),first+length)):
                    offset=index-first;t=offset/RATE;x=offset/length
                    envelope=math.sin(math.pi*x)**2
                    if event['kind']=='outro':
                        value=(math.sin(2*math.pi*660*t)+.5*math.sin(2*math.pi*990*t))*.66
                    elif event['kind']=='whoosh':
                        noise=((offset*1103515245+12345)&0x7fffffff)/1073741824-1
                        value=.5*noise+.5*math.sin(2*math.pi*(180*t+1800*t*t))
                    else:value=math.sin(2*math.pi*880*t)*math.exp(-30*t)
                    position=index-start
                    samples[position]=max(-32768,min(32767,samples[position]+round(value*envelope*event['gain']*32767)))
            if sys.byteorder!='little':samples.byteswap()
            output.writeframes(samples.tobytes())
