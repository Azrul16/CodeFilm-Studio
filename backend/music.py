"""Original instrumental underscore, streamed in bounded blocks. No external song assets."""
from pathlib import Path
import wave
import numpy as np

def compose(path:Path,duration:float,style:str='cinematic',rate:int=48000):
    beat=60/82;roots=np.array([130.812783,103.826174,155.563492,116.540940])
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,rate,0,'NONE','not compressed'))
        for begin in range(0,round(duration*rate),rate):
            t=np.arange(begin,min(begin+rate,round(duration*rate)),dtype=np.float64)/rate
            chord=np.floor(t/(beat*8)).astype(int)%4;root=roots[chord]
            third=np.where(chord==0,3,4);phase=(t%(beat*8))/(beat*8)
            swell=np.minimum(1,phase/.07)*np.minimum(1,(1-phase)/.10)
            pad=np.zeros_like(t)
            for offset,weight in [(np.zeros_like(t),.35),(third,.25),(np.full_like(t,7),.22),(np.full_like(t,12),.13)]:
                hz=root*2**(offset/12)
                pad+=weight*np.sin(2*np.pi*hz*t+.018*np.sin(t*.8))
            pad*=swell*(.7+.08*np.sin(t*.6))
            step=np.floor(t/(beat*2)).astype(int)%8;note=np.select([step%4==0,step%4==1,step%4==2],[0,third,7],default=12)
            elapsed=t%(beat*2);hz=root*2**((note+12)/12)
            pluck=(np.sin(2*np.pi*hz*t)+.2*np.sin(4*np.pi*hz*t))*np.minimum(1,elapsed/.018)*np.exp(-elapsed*4.2)*.22
            bass=np.sin(2*np.pi*root/2*t)*np.exp(-(t%beat)*6)*(.12 if style=='pulse' else .055)
            pan=.28*np.sin(t/11)
            left=pad*.68+pluck*(.65+pan)+bass;right=pad*.68+pluck*(.65-pan)+bass
            envelope=np.minimum(1,t/1.5)*np.minimum(1,np.maximum(0,duration-t)/2.5)
            samples=np.stack([left,right],axis=1)*envelope[:,None]
            out.writeframes(np.rint(np.clip(samples,-.98,.98)*32767).astype('<i2').tobytes())
