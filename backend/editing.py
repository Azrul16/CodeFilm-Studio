"""Export the actual edit as named visual and audio layers."""
from .schemas import Storyboard,Settings

def shots(story:Storyboard):
    for scene in story.scenes:
        yield scene,scene.start_frame,scene.end_frame-scene.start_frame,True

def _crossfade_transition(clips:list[dict],fps:int,crossfade_duration:float=0.5) -> list[dict]:
    """Apply crossfade transitions between consecutive clips of the same role."""
    result=[]
    for clip in clips:
        item=dict(clip)
        fade_frames=min(round(crossfade_duration*fps),max(0,(item['end_frame']-item['start_frame'])//3))
        item['transition_in']={'type':'fade','duration_frames':fade_frames}
        item['transition_out']={'type':'fade','duration_frames':fade_frames}
        result.append(item)
    return result

def edit_timeline(story:Storyboard,settings:Settings,audio_cues:list[dict]) -> dict:
    visual=[];references=[];motion=[]
    for scene,start,count,technical in shots(story):
        motion.append({'scene_id':scene.id,'start_frame':start,'end_frame':start+count,'component':scene.visual.component,'role':'primary'})
        if scene.evidence:
            begin=start+round(story.fps*.65);end=min(start+count-round(story.fps*.4),begin+story.fps*4)
            if end>begin:
                image=scene.evidence[0]
                visual.append({'scene_id':scene.id,'start_frame':begin,'end_frame':end,'asset':image.asset,'source_url':image.source_url,'license':image.license,'role':'context_inset','screen_fraction_max':.24})
    fx=[];outro=[]
    for cue in audio_cues:
        start=round(cue['time']*story.fps);end=min(story.duration_frames,round((cue['time']+cue['duration'])*story.fps))
        clip={**cue,'start_frame':start,'end_frame':end,'source_start_frame':start,'source_end_frame':end,'file':'audio/effects.wav'}
        (outro if cue['kind']=='outro' else fx).append(clip)
    # Apply crossfade transitions to motion clips
    motion=_crossfade_transition(motion,story.fps,0.5)
    # Apply crossfade transitions to visual insets
    visual=_crossfade_transition(visual,story.fps,0.8)
    return {'schema_version':1,'fps':story.fps,'duration_frames':story.duration_frames,
            'tracks':[{'id':'V1','name':'Context image inset','clips':visual},
                      {'id':'V2','name':'Technical explanation','clips':motion},
                      {'id':'V3','name':'Source metadata (off-screen)','clips':references},
                      {'id':'V4','name':'Captions','clips':[c.model_dump() for c in story.captions] if settings.captions else []},
                      {'id':'A1','name':'Enhanced narration','file':'audio/narration-clean.wav'},
                      {'id':'A2','name':'Ducked ambience','enabled':settings.music},
                      {'id':'A3','name':'Ducked sound effects','clips':fx},
                      {'id':'A4','name':'Short outro','clips':outro}],
            'notes':['Sources are references, not automatic factual certification.','Audio is mixed on separate buses before the final measured loudness pass.','Scene fades preserve frame boundaries and narration duration.']}
