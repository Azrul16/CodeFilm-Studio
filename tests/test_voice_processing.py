import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("media_pipeline", ROOT / "media_pipeline.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class VoiceProcessingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.source = self.folder / "original.wav"
        self.rate = 48000
        t = np.arange(self.rate * 4) / self.rate
        rng = np.random.default_rng(42)
        noise = rng.normal(0, .006, len(t)) + .012 * np.sin(2 * np.pi * 50 * t)
        voice = (.18 * np.sin(2 * np.pi * 180 * t) + .05 * np.sin(2 * np.pi * 540 * t)) * ((t > .4) & (t < 2.5))
        samples = np.clip(voice + noise, -.95, .95)
        self.input = samples
        with wave.open(str(self.source), 'wb') as w:
            w.setparams((1, 2, self.rate, len(t), 'NONE', 'not compressed'))
            w.writeframes((samples * 32767).astype('<i2').tobytes())
        self.digest = hashlib.sha256(self.source.read_bytes()).digest()

    def config(self, **changes):
        return {"audio": str(self.source), "duration": 4, **changes}

    def test_off_preserves_original_path_and_creates_no_processed_file(self):
        config = self.config(noiseReduction="off", voiceEnhancement="off")
        media.process_voice(config, self.folder)
        self.assertEqual(config["audio"], str(self.source))
        self.assertFalse((self.folder / 'cleaned-voice.wav').exists())

    def test_denoise_reduces_background_and_preserves_duration_and_original(self):
        config = self.config(noiseReduction="balanced", voiceEnhancement="off")
        media.process_voice(config, self.folder)
        with wave.open(config['audio'], 'rb') as w:
            self.assertEqual(w.getframerate(), self.rate)
            self.assertEqual(w.getnframes(), self.rate * 4)
            output = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, 2).mean(axis=1) / 32768
        start = 3 * self.rate
        reduction = 20 * np.log10(np.sqrt(np.mean(self.input[start:] ** 2)) / np.sqrt(np.mean(output[start:] ** 2)))
        self.assertGreater(reduction, 3, f"Insufficient background reduction: {reduction:.2f} dB")
        self.assertGreater(np.sqrt(np.mean(output[self.rate:2*self.rate] ** 2)), .03, 'Voice signal was lost')
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).digest(), self.digest)
        self.assertEqual(config['originalAudio'], str(self.source))
        print(f"Measured synthetic background reduction: {reduction:.2f} dB")

    def test_all_voice_presets_produce_bounded_audio(self):
        for mode in ['natural', 'presence', 'broadcast']:
            with self.subTest(mode=mode):
                config = self.config(noiseReduction='light', voiceEnhancement=mode)
                media.process_voice(config, self.folder)
                with wave.open(config['audio'], 'rb') as w:
                    self.assertEqual(w.getnframes(), self.rate * 4)
                    values = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2') / 32768
                self.assertLessEqual(np.max(np.abs(values)), .951)
                self.assertTrue(np.isfinite(values).all())

    def test_invalid_presets_and_source_collision_are_rejected(self):
        with self.assertRaises(ValueError): media.voice_filters('unknown', 'natural')
        with self.assertRaises(ValueError): media.voice_filters('balanced', 'unknown')
        with self.assertRaises(ValueError): media.process_voice({**self.config(noiseReduction='balanced'), 'audio': str(self.folder / 'cleaned-voice.wav')}, self.folder)


if __name__ == '__main__': unittest.main()
