import json
from pathlib import Path
import pytest
from backend import hyperframes as hf
from backend.schemas import Settings,Storyboard,Scene,Visual,VisualProps


def story(component='dns',title='DNS resolution'):
    return Storyboard(project_id='a'*32,title='Test',duration_frames=90,scenes=[Scene(id='scene_001',start_frame=0,end_frame=90,narration='A domain name.',visual=Visual(component=component,props=VisualProps(title=title,labels=['Browser','Resolver','Address'])))])


@pytest.fixture
def assets(tmp_path,monkeypatch):
    monkeypatch.setattr(hf,'ROOT',tmp_path)
    for name in ['renderer/node_modules/gsap/dist/gsap.min.js','renderer/public/fonts/inter-latin-700-normal.ttf','renderer/public/fonts/noto-sans-bengali.ttf']:
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'test asset')
    themes=tmp_path/'renderer/contracts/themes.json';themes.parent.mkdir(parents=True)
    themes.write_text(json.dumps({'cinematic-tech':{'bg':'#080d16','panel':'#142033','text':'#ffffff','muted':'#94a3b8','accent':'#00d9ff','secondary':'#f5bb45'}}))
    return tmp_path


def test_hyperframes_setting_is_separate_from_visual_direction():
    s=Settings(render_engine='hyperframes',visual_mode='documentary')
    assert s.render_engine=='hyperframes' and Settings().render_engine=='remotion'
    with pytest.raises(ValueError):Settings(render_engine='generated-python')


@pytest.mark.parametrize('orientation,width,height',[('youtube',2560,1440),('facebook',1440,2560)])
def test_composition_uses_actual_qhd_dimensions_and_local_assets(assets,orientation,width,height):
    target=hf.build(story(),orientation,1440,assets/'composition',Settings())
    html=(target/'index.html').read_text()
    assert f'data-width="{width}"' in html and f'data-height="{height}"' in html
    assert 'data-fps="30"' in html and 'assets/gsap.min.js' in html
    assert 'https://' not in html and (target/'assets/fonts/noto-sans-bengali.ttf').exists()
    assert 'paused:true' in (target/'compositions/scene_001.html').read_text()


def test_script_and_reference_text_cannot_inject_html_or_javascript(assets):
    target=hf.build(story(title='</script><img src=x onerror=alert(1)>'),'youtube',720,assets/'composition',Settings())
    html=(target/'compositions/scene_001.html').read_text()
    assert '<img src=x' not in html
    assert '&lt;/script&gt;' in html
    assert 'Date.now' not in html and 'Math.random' not in html


def test_unsupported_graphics_are_explicitly_rejected(assets):
    with pytest.raises(ValueError,match='Choose Remotion'):
        hf.build(story('neural'),'youtube',720,assets/'composition',Settings())


def test_atomic_render_preserves_previous_output_on_cli_failure(assets,monkeypatch):
    monkeypatch.setattr(hf,'command',lambda *args:['hf',*map(str,args)])
    monkeypatch.setattr(hf,'environment',lambda:{'HYPERFRAMES_NO_TELEMETRY':'1'})
    output=assets/'generated/video.mp4';output.parent.mkdir();output.write_bytes(b'previous validated video')
    class Failure:
        def run(self,*args,**kwargs):raise RuntimeError('Renderer failed')
    with pytest.raises(RuntimeError):hf.render(story(),'youtube',720,output,Failure(),Settings())
    assert output.read_bytes()==b'previous validated video'


@pytest.mark.parametrize('frames,fps',[(31,30),(100,30),(123,24),(181,60),(1,60)])
def test_fractional_duration_cannot_round_up_to_an_extra_frame(assets,frames,fps):
    import math,re
    plan=story();plan.fps=fps;plan.duration_frames=frames;plan.scenes[0].end_frame=frames
    target=hf.build(plan,'youtube',720,assets/'composition',Settings(fps=fps))
    duration=float(re.search(r'id="main"[^>]*data-duration="([^"]+)"',(target/'index.html').read_text()).group(1))
    assert math.ceil(duration*fps)==frames
