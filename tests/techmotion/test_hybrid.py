from backend.schemas import Storyboard,Scene,Visual,VisualProps,EvidenceImage,Settings
from backend.editing import shots,edit_timeline
from backend.documentary import subtitles

def fixture():
    image=EvidenceImage(asset='jobs/'+'a'*32+'/evidence/'+'b'*64+'.png',title='Reference',source_url='https://commons.wikimedia.org/wiki/File:Example.png',source_title='DNS',license='CC0',author='Contributor',caption='A reference')
    scene=Scene(id='scene_001',start_frame=0,end_frame=360,narration='DNS',visual=Visual(component='dns',props=VisualProps(title='DNS',labels=['Browser','Resolver','Address'])),evidence=[image])
    return Storyboard(project_id='a'*32,title='Hybrid',duration_frames=360,scenes=[scene])

def test_animation_track_covers_every_frame_with_one_subordinate_inset():
    story=fixture();plan=list(shots(story))
    assert [(start,count,technical) for _,start,count,technical in plan]==[(0,360,True)]
    tracks=edit_timeline(story,Settings(),[])['tracks']
    assert [(c['start_frame'],c['end_frame']) for c in tracks[1]['clips']]==[(0,360)]
    assert len(tracks[0]['clips'])==1
    inset=tracks[0]['clips'][0]
    assert inset['role']=='context_inset' and inset['end_frame']-inset['start_frame']<=120
    assert tracks[2]['clips']==[]


def test_citations_and_reference_excerpts_are_never_burned_into_video(tmp_path):
    story=fixture();story.theme='light';out=tmp_path/'captions.ass'
    subtitles(story,False,Settings(),out,{240})
    data=out.read_text(encoding='utf-8-sig')
    assert 'SOURCE REFERENCE' not in data and 'REFERENCE EXCERPT' not in data
    assert 'TECHNICAL ANIMATION' not in data and ',Source,' not in data
    assert '&h003c2411' in data.casefold()


def test_evidence_attach_is_limited_to_one_contextual_scene(tmp_path,monkeypatch):
    from backend import evidence
    monkeypatch.setattr(evidence,'ROOT',tmp_path)
    story=fixture();template=story.scenes[0]
    story.scenes=[template.model_copy(update={'id':f'scene_{i+1:03}','start_frame':i*360,'end_frame':(i+1)*360},deep=True) for i in range(4)]
    story.duration_frames=1440
    directory=tmp_path/'input';directory.mkdir();name='b'*64+'.png';(directory/name).write_bytes(b'fixture')
    collected={'assets':[{'topic':'Domain Name System','file':name,'title':'DNS architecture diagram','source_url':'https://commons.wikimedia.org/wiki/File:Example.png','license':'CC0','author':'Contributor','caption':'A reference'}],'warnings':[]}
    evidence.attach(story,collected,directory)
    assert sum(len(scene.evidence) for scene in story.scenes)==1
    assert not story.scenes[0].evidence and not story.scenes[-1].evidence
