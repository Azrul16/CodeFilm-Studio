import pytest
from pydantic import ValidationError
from backend.text import normalize,units,align,group_captions
from backend.schemas import *

def test_bengali_preserved():
    text='বাংলা যুক্তাক্ষর: প্রযুক্তি ও জ্ঞান। API কাজ করে!'
    assert normalize(text)==text
    assert len(units(text))==2

def test_alignment_no_fabricated_word_times():
    result=align('One sentence. Another sentence.',[],4)
    assert result['confidence']==0
    assert all(c['approximate'] and not c['words'] for c in result['captions'])
    assert result['captions'][-1]['endMs']==4000

def test_alignment_anchors():
    words=[{'text':'Hello','start':.2,'end':.7},{'text':'world','start':.8,'end':1.4}]
    result=align('Hello world.',words,2)
    assert result['confidence']==1
    assert result['captions'][0]['words'][0]['start']==.2

def test_scene_gaps_rejected():
    scene=Scene(id='scene_001',start_frame=1,end_frame=30,narration='x',visual=Visual(component='dns',props=VisualProps(title='DNS',labels=['Browser','Resolver','Address'])))
    with pytest.raises(ValidationError):Storyboard(project_id='x',title='x',duration_frames=30,scenes=[scene])

def test_unknown_component_rejected():
    with pytest.raises(ValidationError):Visual(component='execute_shell',props={})

def test_frame_ceiling():
    assert frames(1.01,30)==31
    assert frames(2,30)==60

def test_caption_grouping_keeps_graphemes():
    text='প্রযুক্তি জ্ঞান বাংলা ভাষা '*12
    groups=group_captions([Caption(text=text,startMs=0,endMs=10000)],35)
    assert ' '.join(c.text for c in groups)==text.strip()
    assert all(c.approximate for c in groups)
