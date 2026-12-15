from backend.schemas import Storyboard,Scene,Visual,VisualProps,EvidenceImage,Settings
from backend.editing import shots,edit_timeline
from backend.documentary import subtitles

def fixture():
    image=EvidenceImage(asset='jobs/'+'a'*32+'/evidence/'+'b'*64+'.png',title='Reference',source_url='https://commons.wikimedia.org/wiki/File:Example.png',source_title='DNS',license='CC0',author='Contributor',caption='A reference')
    scene=Scene(id='scene_001',start_frame=0,end_frame=360,narration='DNS',visual=Visual(component='dns',props=VisualProps(title='DNS',labels=['Browser','Resolver','Address'])),evidence=[image])
    return Storyboard(project_id='a'*32,title='Hybrid',duration_frames=360,scenes=[scene])

def test_reference_and_motion_tracks_cover_exact_timeline():
    story=fixture();plan=list(shots(story))
    assert [technical for _,_,_,technical in plan]==[False,False,True]
    tracks=edit_timeline(story,Settings(),[])['tracks']
    clips=sorted(tracks[0]['clips']+tracks[1]['clips'],key=lambda c:c['start_frame'])
    assert [(c['start_frame'],c['end_frame']) for c in clips]==[(0,120),(120,240),(240,360)]

def test_technical_cutaway_credit_is_not_presented_as_a_photo(tmp_path):
    story=fixture();story.theme='light';out=tmp_path/'captions.ass'
    subtitles(story,False,Settings(),out,{240})
    data=out.read_text(encoding='utf-8-sig')
    assert 'TECHNICAL ANIMATION / REFERENCE' in data
    assert '&h003c2411' in data.casefold()
    assert '0:00:08.00,0:00:12.00,Source' in data
