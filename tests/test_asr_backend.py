import unittest
from asr_backend import token_words
from speech_tools import match,plan_edits

class CTCTests(unittest.TestCase):
    def test_bengali_pieces_preserve_graphemes_and_timestamps(self):
        words=token_words([' আম','ি',' বা','ং','লা'],[.1,.2,.5,.6,.7],1,offset=20)
        self.assertEqual([w['text'] for w in words],['আমি','বাংলা'])
        self.assertAlmostEqual(words[0]['start'],20.1)
        self.assertAlmostEqual(words[1]['end'],20.78)
        _,report=match('আমি বাংলা।',words)
        self.assertEqual(report['matchRatio'],1)
        self.assertNotIn('probability',words[0])

    def test_missing_timestamps_fail_instead_of_inventing_times(self):
        with self.assertRaises(ValueError):token_words(['hello'],[],3)

    def test_ctc_repetition_needs_matching_context(self):
        words=[dict(text='আমি',start=.2,end=.4,source='ctc'),dict(text='আমি',start=.5,end=.8,source='ctc'),dict(text='বলি',start=.9,end=1.2,source='ctc')]
        self.assertTrue(plan_edits(words,'আমি বলি',1,5))
        self.assertEqual(plan_edits(words,'অন্য কিছু',1,5),[])
        self.assertEqual(plan_edits(words,'আমি আমি বলি',1,5),[])

    def test_short_restarted_phrase_and_isolated_filler(self):
        words=[dict(text=t,start=.2+i*.3,end=.4+i*.3,source='ctc') for i,t in enumerate(['আমি','আজ','আমি','আজ','বলি'])]
        edits=plan_edits(words,'আমি আজ বলি',1,10)
        self.assertTrue(any(e['reason']=='short repeated phrase attempt' for e in edits))
        self.assertEqual(plan_edits(words,'আমি আজ আমি আজ বলি',1,10),[])
        words=[dict(text=t,start=.2+i*.3,end=.4+i*.3,source='ctc') for i,t in enumerate(['আমি','উম','বলি'])]
        self.assertTrue(plan_edits(words,'আমি বলি',1,10))

    def test_repeated_examples_keep_global_anchors(self):
        script=('আমি বাংলা ভাষায় কথা বলি আজ আমরা মোবাইল অ্যাপ তৈরি করি ')*32
        tokens=script.split();tokens.insert(50,'অতিরিক্ত');tokens.insert(180,'ভিন্ন')
        words=[dict(text=t,start=i*.2,end=i*.2+.15) for i,t in enumerate(tokens)]
        _,report=match(script,words)
        self.assertGreater(report['matchRatio'],.98)

if __name__=='__main__':unittest.main()
