import pytest
from backend.director import fallback_visual,parse_direction
from backend.storage import safe_path,fingerprint
from backend.research import validate_url

def test_meaningful_dns_selection():
    v=fallback_visual('The browser asks DNS to resolve a domain.')
    assert v.component=='dns' and 'DNS resolver' in v.props.labels

def test_ai_invalid_response_rejected():
    for raw in ('{}','{"visuals":[]}','{"visuals":[{"component":"shell","props":{}}]}'):
        with pytest.raises(ValueError):parse_direction(raw,1)

def test_safe_path(tmp_path):
    with pytest.raises(ValueError):safe_path(tmp_path,'../private.txt')
    assert safe_path(tmp_path,'input/voice.wav').is_relative_to(tmp_path)

def test_cache_invalidation(tmp_path):
    p=tmp_path/'script';p.write_text('first');old=fingerprint(p,{'fps':30});p.write_text('second')
    assert old!=fingerprint(p,{'fps':30})
    assert fingerprint(p,{'fps':24})!=fingerprint(p,{'fps':30})

@pytest.mark.parametrize('url',['http://127.0.0.1/','http://192.168.1.2/','file:///etc/passwd','https://user:pass@example.com/','http://[::1]/'])
def test_research_private_network_blocked(url):
    with pytest.raises(ValueError):validate_url(url)
