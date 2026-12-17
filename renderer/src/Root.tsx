import {Composition} from 'remotion';
import {Video} from './Video';
import {sample} from './sample';
export function Root(){return <>
 <Composition id="YouTube" component={Video} width={1280} height={720} fps={30} durationInFrames={90} defaultProps={{storyboard:sample,portrait:false,safeBottom:.18,captionsEnabled:true}}/>
 <Composition id="Facebook" component={Video} width={720} height={1280} fps={30} durationInFrames={90} defaultProps={{storyboard:sample,portrait:true,safeBottom:.18,captionsEnabled:true}}/>
 <Composition id="Square" component={Video} width={720} height={720} fps={30} durationInFrames={90} defaultProps={{storyboard:sample,portrait:false,safeBottom:.18,captionsEnabled:true}}/>
 <Composition id="Ultrawide" component={Video} width={1680} height={720} fps={30} durationInFrames={90} defaultProps={{storyboard:sample,portrait:false,safeBottom:.18,captionsEnabled:true}}/>
 </>}
