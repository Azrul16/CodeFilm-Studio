from faster_whisper import WhisperModel
import json
from pathlib import Path
p=Path('outputs/bangla-verification')
m=WhisperModel('models/whisper-medium',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
s,info=m.transcribe(str(p/'synthetic-bn.mp3'),word_timestamps=True,beam_size=3,temperature=0,language=None,condition_on_previous_text=False)
print('Detected',info.language,info.language_probability,flush=True)
words=[]
for segment in s:
    words.extend(dict(text=w.word,start=w.start,end=w.end,probability=w.probability) for w in segment.words or [])
(p/'raw-audio-probe.json').write_text(json.dumps(dict(language=info.language,words=words)),encoding='utf8')
print(json.dumps(words,ensure_ascii=True),flush=True)
