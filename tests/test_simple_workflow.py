import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import wave
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + '.py'))
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result
media = module('media_pipeline')
app = module('app')


class SimpleWorkflowTests(unittest.TestCase):
    def test_four_sizes_and_fixed_frame_rate(self):
        for resolution, orientation, size in [('1080p','landscape',(1920,1080)),('1080p','portrait',(1080,1920)),('2k','landscape',(2560,1440)),('2k','portrait',(1440,2560))]:
            c = app.simple_settings({'resolution':resolution,'orientation':orientation,'fps':120,'width':640,'kit':'ignored'})
            self.assertEqual((c['width'],c['height']),size); self.assertEqual(c['fps'],30)

    def test_noise_labels_and_invalid_settings(self):
        for label, internal in [('off','off'),('low','light'),('medium','balanced'),('strong','strong')]:
            self.assertEqual(app.simple_settings({'noiseReduction':label})['noiseReduction'],internal)
        for body in [{'resolution':'720p'},{'orientation':'square'},{'noiseReduction':'magic'}]:
            with self.assertRaises(ValueError): app.simple_settings(body)

    def test_aac_tail_regression_keeps_full_narration_and_exact_timeline(self):
        with tempfile.TemporaryDirectory() as directory:
            wav = Path(directory) / 'master.wav'; rate=48000
            # Reproduces the user's 309.220457 -> 309.140917 mismatch.
            original_frames=round(309.140917*rate); expected=round(309.220457*rate)
            with wave.open(str(wav),'wb') as writer:
                writer.setparams((1,2,rate,0,'NONE','not compressed'))
                for _ in range(original_frames//48000): writer.writeframesraw(b'\x11\x00'*48000)
                writer.writeframesraw(b'\x11\x00'*(original_frames%48000))
            media.ensure_pcm_duration(wav,309.220457)
            with wave.open(str(wav),'rb') as reader:
                self.assertEqual(reader.getnframes(),expected)
                self.assertEqual(reader.readframes(1),b'\x11\x00')
                reader.setpos(original_frames-1); self.assertEqual(reader.readframes(1),b'\x11\x00')
                self.assertEqual(reader.readframes(expected-original_frames),bytes((expected-original_frames)*2))

    def test_small_excess_is_trimmed_but_large_errors_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            wav=Path(directory)/'trim.wav'
            with wave.open(str(wav),'wb') as writer:
                writer.setparams((2,2,48000,0,'NONE','not compressed'));writer.writeframes(bytes(48001*4))
            media.ensure_pcm_duration(wav,1)
            with wave.open(str(wav),'rb') as reader:self.assertEqual(reader.getnframes(),48000)
            with self.assertRaises(ValueError):media.ensure_pcm_duration(wav,3)

    def test_presenter_kit_and_five_input_form(self):
        root=ROOT/'assets/presenter_talking_character_kit'
        self.assertTrue((root/'frames_demo/pose_001/frame_00001.png').is_file())
        html=(ROOT/'web/index.html').read_text(encoding='utf-8-sig')
        for name in ['audio','script','resolution','orientation','noiseReduction']:self.assertIn('name="'+name+'"',html)
        for name in ['kit','fps','encoder','workers','theme','sfx','voiceEnhancement','sceneMode']:self.assertNotIn('name="'+name+'"',html)

    def test_short_sfx_mix_terminates_and_matches_duration(self):
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory);voice=directory/'voice.wav'
            with wave.open(str(voice),'wb') as writer:
                writer.setparams((2,2,48000,0,'NONE','not compressed'));writer.writeframes(b'\x80\x00'*2*480000)
            config=directory/'project.json';config.write_text(json.dumps({'audio':str(voice),'duration':10}))
            library=ROOT/'assets/global-theme/sound_effects'
            cues=directory/'cues.json';cues.write_text(json.dumps([
                {'time':.08,'gain':.11,'file':str(library/'c03_ui_pops__01_soft_wooden_pop.wav')},
                {'time':4.08,'gain':.11,'file':str(library/'c06_subtle_impacts__04_warm_editorial_chord_swell.wav')}]))
            result=subprocess.run([sys.executable,str(ROOT/'media_pipeline.py'),'mix',str(config),str(cues)],capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            with wave.open(str(directory/'mixed-audio.wav'),'rb') as reader:self.assertEqual(reader.getnframes(),480000)
            self.assertNotIn('apad,',(directory/'audio-filter.txt').read_text())


if __name__=='__main__':unittest.main()
