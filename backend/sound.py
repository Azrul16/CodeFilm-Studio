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
        for scene in scenes:
            at=scene.start_frame/fps
            end=min(duration,scene.end_frame/fps)
            if at-previous>=2.8 and at<duration-.8:
                events.append({'time':at,'kind':'whoosh','duration':.28,'gain':.10,'animation':'scene_entrance'});previous=at
            if len(events)<48 and scene.visual.component in ('code','terminal','api','dns','network','pipeline','cluster','app_interface','function_call','packet'):
                reveal=at+14/fps
                if reveal+.14<end and reveal-previous>.35:
                    events.append({'time':reveal,'kind':'click','duration':.10,'gain':.065,'animation':'node_reveal'});previous=reveal
            if len(events)>=48:break
    if outro:
        length=min(.42,duration)
        events.append({'time':max(0,duration-length),'kind':'outro','duration':length,'gain':.10,'animation':'closing_resolve'})
    return events

def synthesize(path:Path,duration:float,events:list[dict]) -> None:
    total=round(duration*RATE)
    states={}
    with wave.open(str(path),'wb') as output:
        output.setparams((1,2,RATE,0,'NONE','not compressed'))
        for start in range(0,total,RATE):
            samples=array('h',[0])*min(RATE,total-start)
            for event_index,event in enumerate(events):
                first=round(event['time']*RATE);length=max(1,round(event['duration']*RATE))
                noise_state=states.get(event_index,0.0)
                for index in range(max(start,first),min(start+len(samples),first+length)):
                    offset=index-first;t=offset/RATE;x=offset/length
                    envelope=math.sin(math.pi*x)**2
                    if event['kind']=='outro':
                        value=.5*math.sin(2*math.pi*523.251*t)+.3*math.sin(2*math.pi*659.255*t)+.2*math.sin(2*math.pi*783.991*t)
                        envelope=min(1,t/.012)*math.exp(-t*4)*min(1,(1-x)/.12)
                    elif event['kind']=='whoosh':
                        noise=((offset*1103515245+12345)&0x7fffffff)/1073741824-1
                        noise_state=.83*noise_state+.17*noise
                        value=.8*(noise-noise_state)+.4*noise_state
                    else:
                        noise=((offset*1664525+1013904223)&0x7fffffff)/1073741824-1
                        value=.75*math.sin(2*math.pi*240*t)+.25*noise
                        envelope=min(1,t/.003)*math.exp(-45*t)*min(1,(1-x)/.15)
                    position=index-start
                    samples[position]=max(-32768,min(32767,samples[position]+round(value*envelope*event['gain']*32767)))
                states[event_index]=noise_state
            if sys.byteorder!='little':samples.byteswap()
            output.writeframes(samples.tobytes())
