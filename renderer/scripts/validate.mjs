const ids=new Set(['title','network','dns','api','neural','tokens','attention','code','terminal','git','stack','pipeline','cluster','database','cache','timeline','bar','line','donut','comparison','hardware','architecture','flowchart','document']);
export function validateStoryboard(story){
 if(story.schema_version!==1||![24,30,60].includes(story.fps)||!Number.isInteger(story.duration_frames)||story.duration_frames<1||!Array.isArray(story.scenes)||!story.scenes.length)throw new Error('Invalid storyboard metadata');
 let cursor=0;const seen=new Set();
 for(const scene of story.scenes){if(seen.has(scene.id)||scene.start_frame!==cursor||!Number.isInteger(scene.end_frame)||scene.end_frame<=cursor)throw new Error('Invalid scene coverage');seen.add(scene.id);cursor=scene.end_frame;for(const visual of [scene.visual,...(scene.overlays??[])]){if(!ids.has(visual.component))throw new Error('Unknown component');const p=visual.props;if(typeof p.title!=='string'||p.title.length>140||!Array.isArray(p.labels)||p.labels.length>12||p.labels.some(s=>typeof s!=='string'||s.length>80)||!Array.isArray(p.values)||p.values.some(v=>typeof v!=='number'||!Number.isFinite(v)))throw new Error('Invalid graphics properties')}}
 if(cursor!==story.duration_frames)throw new Error('Incomplete timeline');
 for(const c of story.captions??[])if(c.startMs<0||c.endMs<=c.startMs||c.endMs>story.duration_frames/story.fps*1000+1)throw new Error('Caption outside timeline');
 return story;
}
