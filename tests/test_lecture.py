import unittest
from test_simple_workflow import media

class LecturePlanningTests(unittest.TestCase):
    def test_meaning_controls_diagrams_gestures_and_timing(self):
        sentences = ['The history of app development began years ago.', 'Developers build code with Flutter and reload changes.', 'Separate native platforms are different but useful.', 'Communities share connected platforms together today.']
        script = ' '.join(sentences)
        words = media.estimated_words(script, 28)
        board = media.auto_storyboard(words, 28, None, '#0055FF')
        self.assertEqual([b['visual'] for b in board['beats']], ['timeline','pipeline','comparison','network'])
        self.assertGreater(len({b['gesture'] for b in board['beats']}), 2)
        self.assertEqual(board['beats'][-1]['end'], 28)
        for beat in board['beats']:
            self.assertLessEqual(len(beat['labels']), 4)
            self.assertTrue(beat['wordCues'])
            self.assertTrue(all(w['time'] >= 0 for w in beat['wordCues']))

if __name__ == '__main__': unittest.main()
