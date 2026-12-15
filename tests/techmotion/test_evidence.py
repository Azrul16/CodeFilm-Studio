import pytest
from backend.evidence import allowed_license,image_extension,topics,synthetic_image
from backend.documentary import ass_text,stamp
from backend.transcribe import ctc_words

def test_reference_formats_and_licenses():
    assert synthetic_image('DALL·E realistic server racks')
    assert synthetic_image('AI-generated data center photograph')
    assert not synthetic_image('Photograph of server racks, 2015')
    assert image_extension(b'\x89PNG\r\n\x1a\n')=='png'
    with pytest.raises(ValueError):image_extension(b'<svg onload="bad()">')
    assert allowed_license('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/')
    assert not allowed_license('All rights reserved','')
    assert not allowed_license('CC BY-NC 4.0','https://creativecommons.org/licenses/by-nc/4.0/')

def test_bengali_topics_and_ass_escaping():
    assert ('Domain Name System','https://www.rfc-editor.org/rfc/rfc1034.html') in topics('ডিএনএস')
    assert '\\pos' not in ass_text(r'{\pos(0,0)}')
    assert stamp(3661.234)=='1:01:01.23'

def test_ctc_subword_boundaries():
    result=ctc_words([' আ','পনি',' কি','<blk>'],[.1,.2,.5,.6],1,19)
    assert [w['text'] for w in result]==['আপনি','কি']
    assert result[0]['start']==19.1
    assert all(19<=w['start']<w['end']<=20 for w in result)
