from pathlib import Path
import pytest
from backend import audio
from backend.audio import decoded_duration,prepare,probe
from backend.rendering import mux
from backend.quality import validate
from backend.process import Runner
from backend.config import binary
from backend.schemas import Settings


def test_decoded_samples_override_wrong_compressed_metadata(tmp_path,monkeypatch):
    runner=Runner(tmp_path/'cancel',tmp_path/'log');source=tmp_path/'voice.aac'
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','sine=duration=2.4:sample_rate=48000','-c:a','aac','-f','adts',str(source)])
    original_probe=audio.probe
    def misleading_probe(path,worker):
        info=original_probe(path,worker)
        if path==source:info['format']['duration']='1.7'
        return info
    monkeypatch.setattr(audio,'probe',misleading_probe)
    result=prepare(source,tmp_path/'audio',Settings(sfx=False),runner)
    assert result['source_duration_estimate']==1.7
    assert result['duration_seconds']==pytest.approx(decoded_duration(tmp_path/'audio/narration-clean.wav',runner))
    assert result['duration_seconds']>2.3


def test_small_duration_repair_keeps_full_audio_and_strict_checks(tmp_path):
    runner=Runner(tmp_path/'cancel',tmp_path/'log');video=tmp_path/'silent.mp4';voice=tmp_path/'voice.wav';out=tmp_path/'fixed.mp4'
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','testsrc2=size=640x360:rate=30:duration=1.5','-c:v','libx264','-pix_fmt','yuv420p',str(video)])
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','sine=duration=2.12:sample_rate=48000',str(voice)])
    mux(video,voice,out,runner)
    report=validate(out,640,360,30,2.12,runner)
    assert report['passed'],report['checks']
    assert report['timing']['audio_seconds']>=2.12-.025
    assert report['timing']['video_seconds']>=2.12


def test_large_renderer_truncation_is_still_rejected(tmp_path):
    runner=Runner(tmp_path/'cancel',tmp_path/'log');video=tmp_path/'silent.mp4';voice=tmp_path/'voice.wav';out=tmp_path/'broken.mp4'
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','testsrc2=size=640x360:rate=30:duration=1','-c:v','libx264',str(video)])
    runner.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','sine=duration=3:sample_rate=48000',str(voice)])
    mux(video,voice,out,runner)
    report=validate(out,640,360,30,3,runner)
    assert not report['passed'] and not report['checks']['av_duration']
