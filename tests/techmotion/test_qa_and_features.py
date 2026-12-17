import io
import wave
from PIL import Image
import pytest
from fastapi.testclient import TestClient

from backend.audio import decoded_duration, mix, prepare
from backend.config import binary
from backend.process import Runner
from backend.qa import inspect_and_correct
from backend.schemas import Caption, Scene, Settings, Storyboard, Visual, VisualProps, output_dimensions
from backend import storage


@pytest.fixture
def client(tmp_path, monkeypatch):
    from backend import config
    monkeypatch.setattr(config, 'STATE', tmp_path)
    monkeypatch.setattr(config, 'PROJECTS', tmp_path / 'projects')
    monkeypatch.setattr(config, 'DATA', tmp_path / 'data')
    monkeypatch.setattr(config, 'EXPORTS', tmp_path / 'exports')
    monkeypatch.setattr(storage, 'PROJECTS', tmp_path / 'projects')
    monkeypatch.setattr(storage, 'DATA', tmp_path / 'data')
    monkeypatch.setenv('TECHMOTION_NO_WORKER', '1')
    from backend.main import app
    with TestClient(app, headers={'X-TechMotion': 'local'}) as c:
        yield c


def _wav_bytes(seconds: float = 0.2) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b'\0\0' * int(16000 * seconds))
    return buf.getvalue()


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new('RGB', (32, 32), (10, 120, 200)).save(buf, format='PNG')
    return buf.getvalue()


def test_output_dimensions_and_presets():
    assert output_dimensions('youtube', 1440) == (2560, 1440)
    assert output_dimensions('facebook', 1440) == (1440, 2560)
    assert output_dimensions('square', 1080) == (1080, 1080)
    assert output_dimensions('ultrawide', 1440) == (3360, 1440)
    assert output_dimensions('youtube', 2160) == (3840, 2160)
    s = Settings(quality_preset='cinematic', camera_intensity=1.4, review_mode=True, outputs=['youtube', 'square'])
    assert s.quality_preset == 'cinematic' and s.review_mode is True


def test_qa_inspect_and_correct_clamps_long_text_and_varies_cameras():
    long_title = 'DNS resolution ' + ' '.join(['explainer'] * 25)
    long_label = 'Very long network label ' + ' '.join(['node'] * 15)
    scenes = [
        Scene(
            id=f'scene_{i + 1:03}',
            start_frame=i * 30,
            end_frame=(i + 1) * 30,
            narration='DNS maps names.',
            camera='push_in',
            visual=Visual(
                component='dns',
                props=VisualProps(title=long_title[:140], labels=[long_label[:80], 'Resolver', 'IP address']),
            ),
        )
        for i in range(4)
    ]
    story = Storyboard(
        project_id='a' * 32,
        title='QA test',
        duration_frames=120,
        scenes=scenes,
        captions=[Caption(text='DNS maps names.', startMs=0, endMs=4000)],
    )
    report = inspect_and_correct(story, Settings())
    assert report['passed'] is True
    assert all(len(s.visual.props.title) <= 115 for s in story.scenes)
    assert all(len(lbl) <= 60 for s in story.scenes for lbl in s.visual.props.labels)
    assert len(set(s.camera for s in story.scenes)) >= 2
    assert report['corrections']


def test_optional_asset_music_uploads_and_review_approval_flow(client):
    pid = client.post('/api/v1/projects', json={'name': 'Review flow', 'settings': {'review_mode': True}}).json()['id']
    assert client.post(f'/api/v1/projects/{pid}/script', data={'text': 'DNS resolves domain names.'}).status_code == 200
    assert client.post(f'/api/v1/projects/{pid}/voiceover', files={'file': ('voice.wav', _wav_bytes(), 'audio/wav')}).status_code == 200
    assert client.post(f'/api/v1/projects/{pid}/assets', files={'file': ('ref.png', _png_bytes(), 'image/png')}).status_code == 200
    assert client.post(f'/api/v1/projects/{pid}/assets', files={'file': ('bad.png', b'not-an-image', 'image/png')}).status_code == 422
    assert client.post(f'/api/v1/projects/{pid}/music', files={'file': ('bgm.wav', _wav_bytes(0.5), 'audio/wav')}).status_code == 200
    assert client.post(f'/api/v1/projects/{pid}/music', files={'file': ('bad.wav', b'not-audio', 'audio/wav')}).status_code == 422
    assert client.post(f'/api/v1/projects/{pid}/approve').status_code == 409

    plan = Storyboard(
        project_id=pid,
        title='DNS',
        duration_frames=30,
        scenes=[Scene(id='scene_001', start_frame=0, end_frame=30, narration='DNS resolves domain names.', camera='dolly_out', visual=Visual(component='dns', props=VisualProps(title='DNS', labels=['Browser', 'Resolver', 'IP'])))],
        captions=[Caption(text='DNS resolves domain names.', startMs=0, endMs=1000)],
    )
    assert client.put(f'/api/v1/projects/{pid}/storyboard', json=plan.model_dump()).status_code == 200
    approved = client.post(f'/api/v1/projects/{pid}/approve')
    assert approved.status_code == 200 and approved.json()['state'] == 'queued'

    # Check awaiting_approval transition in storage journal.
    jid = approved.json()['id']
    storage.transition(jid, 'running')
    storage.transition(jid, 'awaiting_approval')
    assert client.get(f'/api/v1/jobs/{jid}').json()['state'] == 'awaiting_approval'


def test_custom_music_mix_preserves_duration(tmp_path):
    runner = Runner(tmp_path / 'cancel', tmp_path / 'log')
    base = tmp_path / 'proj'
    (base / 'input').mkdir(parents=True)
    voice = tmp_path / 'voice.wav'
    custom_music = base / 'input/custom-music.wav'
    runner.run([binary('ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=2:sample_rate=48000', str(voice)])
    runner.run([binary('ffmpeg'), '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1:sample_rate=48000', str(custom_music)])
    settings = Settings(music=True, sfx=False, outro=False)
    res = prepare(voice, base / 'audio', settings, runner)
    mix(base / 'audio', settings, res['duration_seconds'], runner)
    assert (base / 'audio/music-bed.wav').is_file()
    assert abs(decoded_duration(base / 'audio/final-mix.wav', runner) - 2.0) < 0.05


def test_multi_broll_attach_supports_balanced_and_rich_densities(tmp_path, monkeypatch):
    from backend import evidence
    monkeypatch.setattr(evidence, 'ROOT', tmp_path)
    scenes = [
        Scene(
            id=f'scene_{i + 1:03}',
            start_frame=i * 120,
            end_frame=(i + 1) * 120,
            narration='DNS and server infrastructure.',
            visual=Visual(component='dns', props=VisualProps(title='DNS', labels=['Browser', 'Resolver', 'IP'])),
        )
        for i in range(6)
    ]
    story = Storyboard(project_id='d' * 32, title='B-roll', duration_frames=720, scenes=scenes)
    d = tmp_path / 'ev'
    d.mkdir()
    assets = []
    for i in range(4):
        name = f'{i}' * 64 + '.png'
        (d / name).write_bytes(b'img')
        assets.append({'topic': 'Domain Name System', 'file': name, 'title': f'Photo {i}', 'source_url': f'https://commons.wikimedia.org/wiki/File:P{i}.png', 'license': 'CC0', 'author': 'Author', 'caption': 'Cap'})
    evidence.attach(story, {'assets': assets, 'warnings': []}, d, max_images=4)
    assert sum(len(s.evidence) for s in story.scenes) == 4


def test_layered_sfx_synthesizes_impact_riser_chime_whoosh_click_and_outro(tmp_path):
    from backend.sound import RATE, cues, synthesize
    scenes = [
        Scene(id='scene_001', start_frame=0, end_frame=90, narration='Hook', transition='fade', visual=Visual(component='title', props=VisualProps(title='Hook', labels=['Hook']))),
        Scene(id='scene_002', start_frame=90, end_frame=180, narration='Metrics', transition='zoom', visual=Visual(component='bar', props=VisualProps(title='Metrics', labels=['A', 'B'], values=[10, 20]))),
        Scene(id='scene_003', start_frame=180, end_frame=270, narration='Network', transition='slide', visual=Visual(component='dns', props=VisualProps(title='DNS', labels=['A', 'B', 'C']))),
    ]
    ev = cues(9.0, scenes, 30, True, True)
    kinds = {e['kind'] for e in ev}
    assert {'impact', 'riser', 'whoosh', 'chime', 'click', 'outro'}.issubset(kinds)
    out = tmp_path / 'sfx.wav'
    synthesize(out, 9.0, ev)
    with wave.open(str(out)) as w:
        assert w.getnframes() == 9 * RATE


def test_presenter_attaches_voice_synced_sprites(tmp_path, monkeypatch):
    from backend import presenter
    from backend.config import ROOT
    assert presenter.available()
    # Reuse real kit directory while writing generated sprites to tmp_path.
    monkeypatch.setattr(presenter, 'ROOT', tmp_path)
    (tmp_path / 'renderer/public').mkdir(parents=True)
    story = Storyboard(
        project_id='e' * 32,
        title='Presenter test',
        duration_frames=180,
        scenes=[
            Scene(id='scene_001', start_frame=0, end_frame=90, narration='Intro', visual=Visual(component='dns', props=VisualProps(title='Intro', labels=['A', 'B', 'C']))),
            Scene(id='scene_002', start_frame=90, end_frame=180, narration='End', visual=Visual(component='conclusion', props=VisualProps(title='End', labels=['Done']))),
        ],
    )
    presenter.attach_presenter(story, ROOT / 'tests/fixtures/techmotion/voice.wav', Settings(presenter=True))
    assert story.scenes[0].presenter is not None
    assert story.scenes[1].presenter is not None
    assert len(story.scenes[0].presenter.visemes) > 1
    first_sprite = next(iter(story.scenes[0].presenter.sprites.values()))
    assert (tmp_path / 'renderer/public' / first_sprite).is_file()
