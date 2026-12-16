import importlib
import io
import os
import wave
import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path,monkeypatch):
    # Modules capture state paths; tests explicitly replace only the test database roots.
    from backend import config,storage
    monkeypatch.setattr(config,'STATE',tmp_path);monkeypatch.setattr(config,'PROJECTS',tmp_path/'projects');monkeypatch.setattr(config,'DATA',tmp_path/'data');monkeypatch.setattr(config,'EXPORTS',tmp_path/'exports')
    monkeypatch.setattr(storage,'PROJECTS',tmp_path/'projects');monkeypatch.setattr(storage,'DATA',tmp_path/'data')
    monkeypatch.setenv('TECHMOTION_NO_WORKER','1')
    from backend.main import app
    with TestClient(app,headers={'X-TechMotion':'local'}) as c:yield c

def audio():
    data=io.BytesIO()
    with wave.open(data,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\0\0'*1600)
    return data.getvalue()


def test_save_and_persistent_export_download(client):
    from backend import storage,config
    pid=client.post('/api/v1/projects',json={'name':'Saved film'}).json()['id']
    assert client.post(f'/api/v1/projects/{pid}/save').status_code==409
    base=storage.project_dir(pid);(base/'output').mkdir()
    (base/'output/youtube_720.mp4').write_bytes(b'unit-test fixture')
    storage.write_json(base/'output/quality_report.json',{'passed':True,'outputs':[{'file':'youtube_720.mp4','passed':True}]})
    response=client.post(f'/api/v1/projects/{pid}/save');assert response.status_code==200
    sid=response.json()['id']
    assert client.get('/api/v1/saved').json()[0]['id']==sid
    assert client.get(f'/api/v1/saved/{sid}/youtube_720.mp4').content==b'unit-test fixture'
    assert client.get('/api/v1/saved/'+'a'*32+'/youtube_720.mp4').status_code==404

def test_scene_picker_saves_validated_motion_override(client):
    from backend import storage
    project=client.post('/api/v1/projects',json={'name':'Graphic picker'}).json();pid=project['id']
    assert client.post(f'/api/v1/projects/{pid}/script',data={'text':'A measured value is 23.'}).status_code==200
    assert client.post(f'/api/v1/projects/{pid}/voiceover',files={'file':('voice.wav',audio(),'audio/wav')}).status_code==200
    base=storage.project_dir(pid)
    storage.write_json(base/'storyboard/scenes.json',{'scenes':[{'id':'scene_001','narration':'A measured value is 23.'}]})
    response=client.post(f'/api/v1/projects/{pid}/scenes/scene_001/regenerate',json={'mode':'motion','visual':{'component':'counter','props':{'title':'Measured value','values':[23]}}})
    assert response.status_code==200
    saved=storage.read_json(base/'storyboard/overrides.json')['scene_001']
    assert saved['mode']=='motion' and saved['visual']['component']=='counter'
    assert saved['visual']['props']['values']==[23]

def test_project_upload_queue_cancel_retry(client):
    p=client.post('/api/v1/projects',json={'name':'বাংলা API'});assert p.status_code==200
    pid=p.json()['id']
    assert client.post(f'/api/v1/projects/{pid}/script',data={'text':'বাংলা প্রযুক্তি। API returns data.'}).status_code==200
    assert client.post(f'/api/v1/projects/{pid}/voiceover',files={'file':('voice.wav',audio(),'audio/wav')}).status_code==200
    j=client.post(f'/api/v1/projects/{pid}/generate').json()['id']
    assert client.post(f'/api/v1/projects/{pid}/generate').status_code==409
    assert client.post(f'/api/v1/jobs/{j}/cancel').json()['state']=='cancelled'
    retried=client.post(f'/api/v1/jobs/{j}/retry');assert retried.status_code==200 and retried.json()['id']!=j
    assert client.get(f'/api/v1/projects/{pid}').json()['script'].startswith('বাংলা')

def test_invalid_audio_and_origin(client):
    pid=client.post('/api/v1/projects',json={}).json()['id']
    assert client.post(f'/api/v1/projects/{pid}/voiceover',files={'file':('bad.wav',b'not audio')}).status_code==422
    assert client.post('/api/v1/projects',json={},headers={'Origin':'https://attacker.example'}).status_code==403
    assert client.get('/api/v1/artifacts/missing').status_code==404
    assert client.get('/api/v1/projects/invalid').status_code==404

def test_input_missing_and_state_transition(client):
    from backend import storage
    pid=client.post('/api/v1/projects',json={}).json()['id']
    assert client.post(f'/api/v1/projects/{pid}/generate').status_code==422
    with pytest.raises(ValueError):storage.transition('missing','completed')

def test_local_web(client):
    assert 'TechMotion Studio' in client.get('/').text
    assert client.get('/style.css').status_code==200
