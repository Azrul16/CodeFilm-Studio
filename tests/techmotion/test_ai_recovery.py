import httpx
from backend.director import direct
from backend.schemas import Settings
from backend.text import align
from backend.director import direction_schema
import json

def test_structured_schema_requires_complete_scene_properties():
    schema=direction_schema(2)
    assert schema['properties']['visuals']['minItems']==schema['properties']['visuals']['maxItems']==2
    assert schema['$defs']['VisualProps']['properties']['labels']['minItems']==3

def test_ungrounded_technology_is_rejected_before_fallback(monkeypatch,tmp_path):
    value={'visuals':[{'component':'api','props':{'title':'API request','labels':['Client','API','Response']}}]}
    class Response:
        def raise_for_status(self):pass
        def json(self):return {'message':{'content':json.dumps(value)}}
    monkeypatch.setattr('backend.director.httpx.post',lambda *a,**kw:Response())
    story=direct('example','DNS resolves a domain.',align('DNS resolves a domain.',[],3),Settings(),3,tmp_path)
    assert story.scenes[0].visual.component=='dns'
    assert any('deterministic direction' in warning for warning in story.warnings)

def test_failed_ai_recovers_to_valid_storyboard(monkeypatch,tmp_path):
    calls=[]
    def fail(*args,**kwargs):calls.append(kwargs['json']['model']);raise httpx.ConnectError('Local service unavailable')
    monkeypatch.setattr('backend.director.httpx.post',fail)
    alignment=align('The browser asks DNS. The API returns data.',[],6)
    story=direct('example','The browser asks DNS. The API returns data.',alignment,Settings(),6,tmp_path)
    assert story.scenes[0].visual.component=='dns'
    assert story.scenes[-1].end_frame==180
    assert len(calls)<=4
    assert any('deterministic direction' in w for w in story.warnings)

def test_offline_direction_does_not_contact_ai(monkeypatch,tmp_path):
    def forbidden(*args,**kw):raise AssertionError('AI disabled but contacted')
    monkeypatch.setattr('backend.director.httpx.post',forbidden)
    story=direct('example','An API request.',align('An API request.',[],2),Settings(ai=False,offline=True),2,tmp_path)
    assert story.scenes[0].visual.component=='api'
