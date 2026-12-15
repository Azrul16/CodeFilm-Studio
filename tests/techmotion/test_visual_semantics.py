import pytest
from backend.schemas import Visual,VisualProps
from backend.director import fallback_visual

def test_empty_headings_and_under_specified_dns_are_rejected():
    with pytest.raises(ValueError):VisualProps(title=' ')
    with pytest.raises(ValueError):Visual(component='dns',props=VisualProps(title='DNS',labels=['Lookup']))
    with pytest.raises(ValueError):Visual(component='api',props=VisualProps(title='API',labels=['Client','']))

def test_charts_and_code_require_real_content():
    with pytest.raises(ValueError):Visual(component='bar',props=VisualProps(title='Results'))
    with pytest.raises(ValueError):Visual(component='code',props=VisualProps(title='Program'))

def test_short_unknown_concept_uses_title_instead_of_empty_diagram():
    assert fallback_visual('Hi.').component=='title'

def test_abstract_narration_does_not_turn_stopwords_into_a_flowchart():
    visual=fallback_visual('মাত্র কয়েক মুহূর্তের মধ্যেই শুরু হয় এক অসাধারণ যাত্রা।')
    assert visual.component=='title'
    assert visual.props.labels==[visual.props.title]
    assert fallback_visual('যোগাযোগের জন্য একটি IP Address প্রয়োজন।').component=='network'
