"""Synthetic public TTS fixture for local recognition QA; never used by the app."""
import json
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request

p=Path('outputs/bangla-verification')
text='আমি বাংলা ভাষায় কথা বলি। আজ আমরা মোবাইল অ্যাপ তৈরি করার পদ্ধতি নিয়ে আলোচনা করব।'
url='https://translate.google.com/translate_tts?'+urllib.parse.urlencode(dict(ie='UTF-8',client='tw-ob',tl='bn',q=text))
request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
(p/'synthetic-bn.mp3').write_bytes(urllib.request.urlopen(request,timeout=20).read())
(p/'script.txt').write_text(text,encoding='utf8')
c=dict(audio=str((p/'synthetic-bn.mp3').resolve()),script=text,captionMode='speech',sceneMode='auto',modelPath=str(Path('models/whisper-base').resolve()),noiseReduction='balanced',voiceEnhancement='natural',presenterEnabled=True,speechCleanup=True)
c['duration']=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',c['audio']]))
(p/'project.json').write_text(json.dumps(c),encoding='utf8')
print('Created Bengali QA fixture:',c['duration'],'seconds')
