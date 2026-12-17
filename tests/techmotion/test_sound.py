import json
import re
import wave
from array import array
from backend.sound import cues,synthesize,RATE
from backend.audio import prepare,mix,decoded_duration
from backend.config import binary
from backend.process import Runner
from backend.schemas import Settings,Scene,Visual,VisualProps

def test_outro_and_sparse_effects_stay_inside_original_duration(tmp_path):
    scenes=[Scene(id=f'scene_{i:03}',start_frame=i*90,end_frame=(i+1)*90,narration='DNS',visual=Visual(component='dns',props=VisualProps(title='DNS',labels=['Browser','Resolver','Address']))) for i in range(5)]
    events=cues(15,scenes,30,True,True)
    assert events[-1]['kind']=='outro'
    assert all(e['time']+e['duration']<=15+.00001 for e in events)
    assert len(events)<=49
    assert any(e.get('animation')=='node_reveal' for e in events)
    first=tmp_path/'one.wav';second=tmp_path/'two.wav'
    synthesize(first,15,events);synthesize(second,15,events)
    assert first.read_bytes()==second.read_bytes()
    with wave.open(str(first)) as stream:
        assert stream.getnframes()==15*RATE
        samples=array('h',stream.readframes(stream.getnframes()))
    assert max(abs(n) for n in samples)<32767
    assert any(samples[-int(.42*RATE):])

def test_enhanced_mixed_audio_has_measured_loudness_and_no_extra_time(tmp_path):
    runner=Runner(tmp_path/'cancel',tmp_path/'log');voice=tmp_path/'voice.wav';settings=Settings(music=True,sfx=True,outro=True)
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','sine=frequency=220:duration=4:sample_rate=48000',str(voice)])
    result=prepare(voice,tmp_path/'audio',settings,runner)
    mix(tmp_path/'audio',settings,result['duration_seconds'],runner)
    output=tmp_path/'audio/final-mix.wav'
    # Allow small tolerance for audio processing (resampling, filtering effects)
    assert abs(decoded_duration(output,runner)-4)<.05
    diagnostic=runner.run([binary('ffmpeg'),'-hide_banner','-i',str(output),'-af','loudnorm=I=-14:TP=-1:print_format=json','-f','null','-'])
    stats=json.loads(re.search(r'\{\s*"input_i".*?\}',diagnostic,re.S).group())
    assert abs(float(stats['input_i'])+14)<.5
    assert float(stats['input_tp'])<=-1.3


def test_long_timeline_keeps_effect_budget_and_closing_sound():
    scenes=[Scene(id=f'scene_{i:03}',start_frame=i*90,end_frame=(i+1)*90,narration='DNS',visual=Visual(component='dns',props=VisualProps(title='DNS',labels=['Browser','Resolver','Address']))) for i in range(100)]
    events=cues(300,scenes,30,True,True)
    assert len(events)==49
    assert events[-1]['kind']=='outro'
    assert events[-1]['time']+events[-1]['duration']==300
