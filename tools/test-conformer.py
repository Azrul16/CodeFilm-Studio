import json
from pathlib import Path
from asr_backend import transcribe
from speech_tools import match

p=Path('outputs/bangla-verification')
result={}
for label,audio,script in [
    ('synthetic-bengali',p/'synthetic-bn.mp3',(p/'script.txt').read_text(encoding='utf8')),
    ('public-bengali',p/'public-speech/test_bn_conformer.wav','এটি বাংলা ভাষায় একটি বক্তব্য।'),
    ('english',Path('outputs/v2-verification/voice.wav'),'An English narration.'),
]:
    folder=p/label;folder.mkdir(exist_ok=True)
    words,language,model=transcribe(audio,script,folder,lambda text:print(text.encode('ascii','backslashreplace').decode(),flush=True))
    assert words and all(w['end']>w['start']>=0 for w in words)
    assert all(a['start']<=b['start'] for a,b in zip(words,words[1:]))
    transcript=' '.join(w['text'] for w in words)
    if language=='bn':assert sum('\u0980'<=c<='\u09ff' for c in transcript)>len(transcript)*.5
    ratio=match(script,words)[1]['matchRatio']
    if label=='synthetic-bengali':assert ratio>=.9
    result[label]=dict(language=language,model=model,words=words,matchRatio=ratio)
(p/'conformer-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print('Conformer recognition checks passed',flush=True)
