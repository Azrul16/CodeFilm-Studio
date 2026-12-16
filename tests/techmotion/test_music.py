import wave
import numpy as np
from backend.music import compose


def read(path):
    with wave.open(str(path)) as stream:
        assert stream.getnchannels() == 2
        assert stream.getsampwidth() == 2
        return stream.getnframes(), np.frombuffer(stream.readframes(stream.getnframes()), dtype='<i2').reshape(-1, 2)


def test_score_preserves_fractional_duration_and_fades_without_clipping(tmp_path):
    first, second = tmp_path/'one.wav', tmp_path/'two.wav'
    compose(first, 13.127)
    compose(second, 13.127)
    assert first.read_bytes() == second.read_bytes()
    count, samples = read(first)
    assert count == round(13.127*48000)
    assert np.max(np.abs(samples.astype(int))) < 32767
    assert np.max(np.abs(samples[-48:].astype(int))) < 100
    assert np.mean(samples[2*48000:4*48000].astype(float)**2) > np.mean(samples[:4800].astype(float)**2)*10
    assert np.count_nonzero(samples[:, 0] != samples[:, 1]) > count//2


def test_pulse_score_is_a_distinct_arrangement(tmp_path):
    natural, pulse = tmp_path/'cinematic.wav', tmp_path/'pulse.wav'
    compose(natural, 3.2)
    compose(pulse, 3.2, 'pulse')
    count, a = read(natural)
    other_count, b = read(pulse)
    assert count == other_count
    assert np.sqrt(np.mean((a.astype(float)-b.astype(float))**2)) > 100
