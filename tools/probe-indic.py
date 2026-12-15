import sherpa_onnx
import subprocess
import numpy as np
from pathlib import Path
import json,time
p=Path('outputs/bangla-verification');t=time.monotonic()
r=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model='models/bengali-indicconformer/indicconformer-bn.int8.onnx',tokens='models/bengali-indicconformer/indicconformer-tokens.txt',num_threads=4)
samples=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p/'synthetic-bn.mp3'),'-ar','16000','-ac','1','-f','f32le','-']),dtype='<f4')
s=r.create_stream();s.accept_waveform(16000,samples);r.decode_stream(s)
result=s.result
print(str(result).encode('ascii','backslashreplace').decode(),flush=True)
(p/'indic-result.json').write_text(json.dumps(dict(text=result.text,tokens=result.tokens,timestamps=result.timestamps,elapsed=time.monotonic()-t)),encoding='utf8')
print('elapsed',time.monotonic()-t,flush=True)
