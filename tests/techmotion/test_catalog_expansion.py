import json
from pathlib import Path
import pytest
from backend.schemas import COMPONENTS,Visual,VisualProps
from backend.text import align

def test_registry_target_coverage_and_data_contracts():
    catalog=json.loads(Path('renderer/contracts/registry.json').read_text(encoding='utf8'))
    assert len(COMPONENTS)==len(set(COMPONENTS))==100
    assert all(t['component_id'] in COMPONENTS for t in catalog['target_catalog'])
    for component in ('probability','loss','benchmark','percentage','code_typing'):
        with pytest.raises(ValueError):Visual(component=component,props=VisualProps(title='Source needed'))
    with pytest.raises(ValueError):Visual(component='pie',props=VisualProps(title='Zero',values=[0,0]))
    with pytest.raises(ValueError):Visual(component='progress',props=VisualProps(title='Outside',values=[101]))

def test_bengali_spoken_technical_aliases_remain_approximate():
    words=[{'text':'ডিএনএস','start':.1,'end':.6},{'text':'কাজ','start':.7,'end':.9},{'text':'করে','start':1,'end':1.3}]
    result=align('DNS কাজ করে।',words,2)
    assert result['alias_matched_tokens']==1
    assert result['captions'][0]['text']=='DNS কাজ করে।'
    assert result['captions'][0]['approximate']
    assert result['captions'][0]['words']==[]
