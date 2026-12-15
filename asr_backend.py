"""Local non-Whisper Conformer CTC recognition, with audio-derived word timing."""
from pathlib import Path
import subprocess
import wave
from speech_tools import Heartbeat, language_hint

ROOT=Path(__file__).resolve().parent

def token_words(tokens,timestamps,duration,offset=0,frame_step=.08):
    if len(tokens)!=len(timestamps):raise ValueError('ASR token timestamps are incomplete')
    words=[];word=None
    for token,time in zip(tokens,timestamps):
        token=token.replace('▁',' ')
        if token.startswith('<') and token.endswith('>'):continue
        if not token.strip():
            if word:words.append(word);word=None
            continue
        if token[0].isspace() and word:words.append(word);word=None
        start=max(0,min(duration,float(time)));end=min(duration,start+frame_step)
        if word is None:word=dict(text=token.strip(),start=offset+start,end=offset+end,source='ctc',timing='CTC token emission boundaries; approximate word ends')
        else:word['text']+=token;word['end']=offset+end
    if word:words.append(word)
    return [w for w in words if w['end']>w['start']]

def transcribe(audio,script,folder,emit,ffmpeg='ffmpeg',language=None):
    import numpy as np
    import sherpa_onnx
    lang=language or language_hint(script) or 'en'
    if lang=='bn':
        model=ROOT/'models/bengali-indicconformer/indicconformer-bn.int8.onnx';tokens=model.with_name('indicconformer-tokens.txt');name='AI4Bharat IndicConformer 600M Bengali (int8 ONNX)'
    elif lang=='en':
        model=ROOT/'models/conformer-english/en/model.int8.onnx';tokens=model.with_name('tokens.txt');name='NeMo English Conformer (int8 ONNX)'
    else:raise ValueError('Installed Conformer models support Bengali and English. Use a Bengali or English script.')
    if not model.is_file() or not tokens.is_file():raise ValueError(f'{name} is missing. Run SetupSpeech.cmd to install the local speech models.')
    emit(f'Loading {name} on CPU. Language: {lang}. Audio is not uploaded.')
    with Heartbeat(emit,'Loading Conformer speech model'):
        recognizer=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=str(model),tokens=str(tokens),num_threads=4,provider='cpu')
    analysis=Path(folder)/'recognition-16k.wav'
    subprocess.run([ffmpeg,'-y','-hide_banner','-loglevel','error','-i',str(audio),'-ar','16000','-ac','1','-c:a','pcm_s16le',str(analysis)],capture_output=True,check=True)
    words=[]
    with wave.open(str(analysis),'rb') as wav:
        rate=wav.getframerate();total=wav.getnframes();duration=total/rate
        start=0.;window=20.;overlap=1.
        with Heartbeat(emit,'Conformer speech analysis'):
            while start<duration:
                end=min(duration,start+window);wav.setpos(round(start*rate))
                samples=np.frombuffer(wav.readframes(round((end-start)*rate)),dtype='<i2').astype('float32')/32768
                stream=recognizer.create_stream();stream.accept_waveform(rate,samples);recognizer.decode_stream(stream)
                result=stream.result
                chunk=token_words(result.tokens,result.timestamps,end-start,start)
                lo=start+overlap/2 if start else 0;hi=end-overlap/2 if end<duration else duration+.1
                words.extend(w for w in chunk if lo<=(w['start']+w['end'])/2<hi)
                emit(f'Speech analyzed through {end:.1f}s / {duration:.1f}s with {name}.')
                if end>=duration:break
                start=end-overlap
    # Overlap ownership normally prevents duplicates. Clamp any residual overlap
    # in timing, without removing words just because their text repeats.
    for a,b in zip(words,words[1:]):a['end']=max(a['start']+.005,min(a['end'],b['start']))
    return words,lang,name
