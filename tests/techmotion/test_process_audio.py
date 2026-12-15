import json
from pathlib import Path
import threading
import time
import sys
import pytest
from backend.process import Runner,Cancelled
from backend.audio import prepare,mix,probe
from backend.schemas import Settings
from backend.config import binary

def test_owned_process_cancellation(tmp_path):
    cancel=tmp_path/'cancel';runner=Runner(cancel,tmp_path/'log')
    timer=threading.Timer(.3,cancel.touch);timer.start();start=time.monotonic()
    try:
        with pytest.raises(Cancelled):runner.run([sys.executable,'-c','import time; time.sleep(30)'])
    finally:timer.cancel()
    assert time.monotonic()-start<5

def test_audio_preserves_narration_duration(tmp_path):
    runner=Runner(tmp_path/'cancel',tmp_path/'log');voice=tmp_path/'voice.wav'
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','sine=frequency=200:duration=1.5',str(voice)])
    settings=Settings(music=True,sfx=True)
    result=prepare(voice,tmp_path/'audio',settings,runner);mix(tmp_path/'audio',settings,result['duration_seconds'],runner)
    info=probe(tmp_path/'audio/final-mix.wav',runner)
    assert abs(float(info['format']['duration'])-1.5)<.1
    assert info['streams'][0]['sample_rate']=='48000'
