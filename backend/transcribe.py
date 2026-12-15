"""Isolated CPU INT8 Whisper worker, releasing model memory at process exit."""
import argparse
import json
from pathlib import Path
from .config import ROOT,initialize

def ctc_words(tokens,timestamps,duration:float,offset:float=0) -> list[dict]:
    """Group CTC subwords; emission times are approximate, not phoneme alignment."""
    result=[];current=None
    for token,time in zip(tokens,timestamps):
        token=token.replace('▁',' ')
        if token.startswith('<') and token.endswith('>'):continue
        start=max(0,min(duration,float(time)))
        if token[:1].isspace() and current:
            result.append(current);current=None
        text=token.strip()
        if not text:continue
        if current is None:current={'text':text,'start':offset+start,'end':offset+min(duration,start+.08)}
        else:current['text']+=text;current['end']=offset+min(duration,start+.08)
    if current:result.append(current)
    return result

def bengali_ctc(audio:Path) -> dict:
    import wave
    import numpy as np
    import sherpa_onnx
    directory=ROOT/'models/bengali-indicconformer'
    model=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=str(directory/'indicconformer-bn.int8.onnx'),tokens=str(directory/'indicconformer-tokens.txt'),num_threads=2,provider='cpu')
    words=[];segments=[]
    with wave.open(str(audio)) as source:
        rate=source.getframerate();duration=source.getnframes()/rate
        if source.getnchannels()!=1 or source.getsampwidth()!=2:raise ValueError('Bengali recognizer requires mono PCM16 WAV')
        # Fixed windows bound peak memory; overlap ownership prevents duplicate words.
        for start in range(0,max(1,int(duration)),19):
            source.setpos(start*rate)
            samples=np.frombuffer(source.readframes(20*rate),dtype='<i2').astype('float32')/32768
            stream=model.create_stream();stream.accept_waveform(rate,samples);model.decode_stream(stream)
            chunk=ctc_words(stream.result.tokens,stream.result.timestamps,len(samples)/rate,start)
            lower=start+(.5 if start else 0);upper=min(duration,start+19.5)
            selected=[w for w in chunk if lower<=w['start']<upper]
            words.extend(selected);segments.append({'start':start,'end':min(duration,start+20),'text':' '.join(w['text'] for w in selected)})
            print(json.dumps({'stage':'transcription','seconds':min(duration,start+20),'duration':duration}),flush=True)
    for word,following in zip(words,words[1:]):word['end']=min(word['end'],following['start'])
    return {'language':'bn','duration':duration,'segments':segments,'words':words,'engine':'indicconformer-ctc','warnings':['Bengali CTC emission timings are approximate; review low-confidence caption alignment.']}

def transcribe(audio:Path,model_name:str,offline:bool,script:str='') -> dict:
    if model_name=='bengali-ctc':return bengali_ctc(audio)
    from faster_whisper import WhisperModel
    local=ROOT/'models/whisper'/model_name
    source=str(local) if (local/'model.bin').exists() else model_name
    model=WhisperModel(source,device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,
                       download_root=str(ROOT/'models/whisper'),local_files_only=offline)
    import re
    bengali=len(re.findall('[\u0980-\u09ff]',script))>len(re.findall('[A-Za-z]',script))
    segments,info=model.transcribe(str(audio),language='bn' if bengali else None,initial_prompt=script[:300] or None,
                                   beam_size=5 if bengali else 3,word_timestamps=True,vad_filter=True,condition_on_previous_text=False)
    result=[];words=[]
    for segment in segments:
        part={'start':segment.start,'end':segment.end,'text':segment.text,'avg_logprob':segment.avg_logprob}
        result.append(part)
        words.extend({'text':w.word.strip(),'start':max(0,w.start),'end':w.end,'confidence':w.probability} for w in segment.words or [])
        print(json.dumps({'stage':'transcription','seconds':segment.end,'duration':info.duration}),flush=True)
    return {'language':info.language,'language_probability':info.language_probability,'duration':info.duration,'segments':result,'words':words}

if __name__=='__main__':
    initialize();parser=argparse.ArgumentParser();parser.add_argument('audio');parser.add_argument('output');parser.add_argument('--model',default='base');parser.add_argument('--offline',action='store_true');parser.add_argument('--script-file',type=Path);args=parser.parse_args()
    script=args.script_file.read_text(encoding='utf8') if args.script_file else ''
    Path(args.output).write_text(json.dumps(transcribe(Path(args.audio),args.model,args.offline,script),ensure_ascii=False),encoding='utf8')
