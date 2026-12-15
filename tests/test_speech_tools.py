from pathlib import Path
import tempfile
import unittest
import wave
import numpy as np
from speech_tools import normalize, language_hint, split_words, match, plan_edits, apply_edits, bengali_orthography

class SpeechTests(unittest.TestCase):
    def test_bengali_marks_and_language(self):
        self.assertEqual(normalize('বাংলা।'),'বাংলা')
        self.assertNotEqual(normalize('কল'),normalize('কাল'))
        self.assertEqual(normalize('১২৩'),'123')
        self.assertEqual(language_hint('আমাদের বাংলা ভাষায় কথা বলা। Flutter ভালো।'),'bn')
        self.assertIsNone(language_hint('English Flutter apps.'))
        words,changed=bengali_orthography([dict(text='आज',start=0,end=1)],'bn')
        self.assertTrue(changed);self.assertEqual(words[0]['text'],'আজ')
        _,changed=bengali_orthography([dict(text='आज',start=0,end=1)],'hi')
        self.assertFalse(changed)

    def test_bengali_chunks_match_script_without_inventing_missing_speech(self):
        words=split_words([dict(text='আমি বাংলা',start=0,end=1),dict(text='কথা বলি।',start=1,end=2)])
        corrected,report=match('আমি বাংলা ভাষায় কথা বলি।',words)
        self.assertAlmostEqual(report['matchRatio'],.8)
        self.assertEqual(' '.join(w['text'] for w in corrected),'আমি বাংলা কথা বলি।')
        self.assertTrue(all(0<=w['start']<w['end']<=2 for w in corrected))
        _,report=match('পুরোপুরি আলাদা একটি বাক্য',words)
        self.assertLess(report['matchRatio'],.55)

    def test_intentional_repetition_and_uncertain_recognition_are_preserved(self):
        words=[dict(text='না',start=.2,end=.4,probability=.95),dict(text='না',start=.5,end=.8,probability=.95)]
        self.assertEqual(plan_edits(words,'না না',1,5),[])
        self.assertEqual(plan_edits(words,'না',.02,5),[])
        words[0]['probability']=.3
        self.assertEqual(plan_edits(words,'না',1,5),[])

    def test_edits_remap_audio_words_and_reject_nonquiet_pauses(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'original.wav';output=Path(d)/'edited.wav';rate=16000
            data=np.zeros(rate*5,dtype='<i2');data[int(.2*rate):int(.4*rate)]=1000;data[int(.5*rate):int(.8*rate)]=1000;data[rate:rate*3]=900
            with wave.open(str(source),'wb') as w:w.setparams((1,2,rate,0,'NONE','not compressed'));w.writeframes(data.tobytes())
            original=source.read_bytes()
            words=[dict(text='আমি',start=.2,end=.4,probability=.95),dict(text='আমি',start=.5,end=.8,probability=.95),dict(text='বলি',start=3.8,end=4,probability=.95)]
            edits=plan_edits(words,'আমি বলি',1,5)
            self.assertEqual(edits[0]['reason'],'short repeated attempt')
            edits.append(dict(start=1,end=3,reason='long quiet pause',text=''))
            result,applied,duration=apply_edits(source,output,words,edits)
            self.assertEqual(len(applied),1)
            self.assertEqual(len(result),2)
            with wave.open(str(output),'rb') as w:self.assertAlmostEqual(w.getnframes()/rate,duration)
            self.assertLess(duration,5)
            self.assertAlmostEqual(result[-1]['start'],3.8-(5-duration))
            self.assertEqual(source.read_bytes(),original)

if __name__=='__main__':unittest.main()
