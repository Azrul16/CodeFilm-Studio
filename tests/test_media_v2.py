import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("media_pipeline", ROOT / "media_pipeline.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class MediaTests(unittest.TestCase):
    def test_srt_keeps_cue_times_and_correct_wording(self):
        words = media.supplied_srt("1\n00:00:01,000 --> 00:00:03,000\nA clear idea.\n\n2\n00:00:04,000 --> 00:00:05,000\nEvery screen.")
        self.assertEqual(words[0]["start"], 1)
        self.assertAlmostEqual(words[-1]["end"], 5)
        self.assertEqual([w["text"] for w in words], ["A", "clear", "idea.", "Every", "screen."])

    def test_script_correction_retains_speech_anchors(self):
        recognized = [{"text": "One", "start": 1, "end": 1.3}, {"text": "project", "start": 1.5, "end": 2}, {"text": "screen", "start": 3, "end": 3.5}]
        words, ratio = media.align_script("One shared project. Every screen!", recognized, 4)
        self.assertEqual(words[0]["start"], 1)
        self.assertEqual(words[2]["start"], 1.5)
        self.assertEqual(words[-1]["text"], "screen!")
        self.assertAlmostEqual(ratio, .6)
        self.assertTrue(all(0 <= w["start"] <= w["end"] <= 4 for w in words))

    def test_estimated_captions_are_bounded_and_grouped(self):
        words = media.estimated_words("One shared idea reaches every screen. Then another chapter begins.", 8)
        self.assertAlmostEqual(words[-1]["end"], 8)
        groups = media.caption_groups(words, 8)
        self.assertTrue(all(len(g["words"]) <= 7 for g in groups))
        self.assertEqual(media.srt_time(3661.123), "01:01:01,123")

    def test_auto_plan_splits_sentences_and_matches_asset_words(self):
        with tempfile.TemporaryDirectory() as directory:
            asset = Path(directory) / "flutter_logo.png"
            asset.write_bytes(b"test reference")
            words = media.estimated_words("The evolution of app development. Flutter brings beautiful interfaces to every screen.", 12)
            board = media.auto_storyboard(words, 12, directory, "#0055FF")
            self.assertEqual(len(board["beats"]), 2)
            self.assertEqual(board["beats"][0]["start"], 0)
            self.assertEqual(board["beats"][-1]["end"], 12)
            self.assertEqual(board["beats"][1]["asset"], str(asset))

    def test_caption_off_still_supports_script_planning(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "project.json"
            config.write_text(json.dumps({"duration": 5, "script": "One idea can reach every screen.", "captionMode": "off", "sceneMode": "auto"}))
            result = media.prepare(config)
            self.assertTrue(Path(result["storyboard"]).exists())
            self.assertEqual(json.loads(Path(result["captions"]).read_text())["segments"], [])


if __name__ == "__main__": unittest.main()
