import {Cinematic,cinematicIds} from './Cinematic';
import {Programming,programmingIds} from './Programming';
import {AI,aiIds} from './AI';
import {Infrastructure,infrastructureIds} from './Infrastructure';
import {Hardware,hardwareIds} from './Hardware';
import {Information,informationIds} from './Information';
import type {Props} from './common';
const families=[{ids:cinematicIds,render:Cinematic},{ids:programmingIds,render:Programming},{ids:aiIds,render:AI},{ids:infrastructureIds,render:Infrastructure},{ids:hardwareIds,render:Hardware},{ids:informationIds,render:Information}];
const implementations=new Map(families.flatMap(f=>f.ids.map(id=>[id,f.render] as const)));
export const expandedIds=new Set(implementations.keys());
export function ExpandedGraphic(props:Props){const Component=implementations.get(props.visual.component);if(!Component)throw new Error('Unimplemented graphic: '+props.visual.component);return <Component {...props}/>;}
