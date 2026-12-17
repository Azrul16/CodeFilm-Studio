from backend.director import direct
from backend.editing import _crossfade_transition
from backend.schemas import Settings


def test_short_narration_does_not_drop_scenes_for_minimum_shot_duration(tmp_path):
    alignment={'warnings':[],'captions':[{'text':'First idea.','startMs':0,'endMs':1000},{'text':'Second idea.','startMs':1000,'endMs':2000}]}
    story=direct('a'*32,'First idea. Second idea.',alignment,Settings(ai=False),2,tmp_path)
    assert len(story.scenes)==2
    assert [(s.start_frame,s.end_frame) for s in story.scenes]==[(0,30),(30,60)]


def test_transition_metadata_never_shortens_or_moves_narration_clips():
    clips=[{'start_frame':0,'end_frame':10},{'start_frame':10,'end_frame':90}]
    result=_crossfade_transition(clips,30)
    assert [(c['start_frame'],c['end_frame']) for c in result]==[(0,10),(10,90)]
    assert result[0]['transition_in']['duration_frames']<=3
    assert 'transition_in' not in clips[0]
