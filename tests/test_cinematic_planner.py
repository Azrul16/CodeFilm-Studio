import unittest
import json
import tempfile
from pathlib import Path
from cinematic_planner import internet_plan,write_reviewed_captions
ROOT=Path(__file__).resolve().parents[1]
class CinematicPlanningTests(unittest.TestCase):
    def test_optional_captions_keep_authored_dates_and_raw_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);raw=folder/'transcript.txt';raw.write_text('uncorrected recognition',encoding='utf8')
            board={'beats':[dict(start=0,end=3,narration='১৯৮৯ সালে CERN।'),dict(start=3,end=5,narration='World Wide Web।')]}
            write_reviewed_captions(board,folder)
            self.assertIn('১৯৮৯ সালে CERN।',(folder/'captions.srt').read_text(encoding='utf8'))
            self.assertIn('00:00:03,000',(folder/'captions.srt').read_text(encoding='utf8'))
            self.assertEqual(json.loads((folder/'captions.json').read_text(encoding='utf8'))['mode'],'reviewed-lines')
            self.assertEqual(raw.read_text(encoding='utf8'),'uncorrected recognition')
    def test_unreviewed_narration_does_not_get_random_visuals(self):
        with self.assertRaisesRegex(ValueError,'no reviewed cinematic storyboard'):internet_plan('An unrelated story','missing.wav',10)
    def test_same_script_different_recording_must_be_retimed(self):
        script=(ROOT/'assets/story-worlds/internet-origins/script.txt').read_text(encoding='utf8')
        with self.assertRaisesRegex(ValueError,'recording has changed'):internet_plan(script,'missing.wav',30)
    def test_reviewed_narration_has_one_focus_and_only_approved_text(self):
        script=(ROOT/'assets/story-worlds/internet-origins/script.txt').read_text(encoding='utf8')
        board=internet_plan(script,ROOT/'personal-projects/9 Dec, 15.29_.aac',245.342113)
        self.assertEqual(len(board['beats']),52)
        self.assertTrue(all(b['visual'] and b['camera'] for b in board['beats']))
        self.assertEqual(board['beats'][-1]['end'],245.342113)
        for a,b in zip(board['beats'],board['beats'][1:]):self.assertEqual(a['end'],b['start'])
        self.assertTrue(all('codeExample' not in b for b in board['beats']))
