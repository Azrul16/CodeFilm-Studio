"""Export the actual edit as named visual and audio layers."""
from .schemas import Storyboard,Settings

def edit_timeline(story:Storyboard,settings:Settings,audio_cues:list[dict]) -> dict:
    visual=[];references=[];motion=[]
    for scene in story.scenes:
        if scene.evidence:
            for start in range(scene.start_frame,scene.end_frame,story.fps*4):
                image=scene.evidence[((start-scene.start_frame)//(story.fps*4))%len(scene.evidence)]
                visual.append({'scene_id':scene.id,'start_frame':start,'end_frame':min(scene.end_frame,start+story.fps*4),'asset':image.asset,'source_url':image.source_url,'license':image.license})
            references.append({'scene_id':scene.id,'start_frame':scene.start_frame,'end_frame':scene.end_frame,'sources':[image.model_dump() for image in scene.evidence]})
        if not scene.evidence or settings.visual_mode=='motion':
            motion.append({'scene_id':scene.id,'start_frame':scene.start_frame,'end_frame':scene.end_frame,'component':scene.visual.component,'role':'primary'})
    fx=[];outro=[]
    for cue in audio_cues:
        start=round(cue['time']*story.fps);end=min(story.duration_frames,round((cue['time']+cue['duration'])*story.fps))
        clip={**cue,'start_frame':start,'end_frame':end,'source_start_frame':start,'source_end_frame':end,'file':'audio/effects.wav'}
        (outro if cue['kind']=='outro' else fx).append(clip)
    return {'schema_version':1,'fps':story.fps,'duration_frames':story.duration_frames,
            'tracks':[{'id':'V1','name':'Reference images','clips':visual},
                      {'id':'V2','name':'Technical explanation','clips':motion},
                      {'id':'V3','name':'Source citations','clips':references},
                      {'id':'V4','name':'Captions','clips':[c.model_dump() for c in story.captions] if settings.captions else []},
                      {'id':'A1','name':'Enhanced narration','file':'audio/narration-clean.wav'},
                      {'id':'A2','name':'Ducked ambience','enabled':settings.music},
                      {'id':'A3','name':'Ducked sound effects','clips':fx},
                      {'id':'A4','name':'Short outro','clips':outro}],
            'notes':['Sources are references, not automatic factual certification.','Audio is mixed on separate buses before the final measured loudness pass.']}
