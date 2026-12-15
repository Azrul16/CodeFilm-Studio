import {it,expect} from 'vitest';
// @ts-expect-error Standalone worker boundary is JavaScript.
import {validateStoryboard} from '../scripts/validate.mjs';
import {sample} from '../src/sample';
it('accepts a complete registered storyboard',()=>expect(validateStoryboard(sample)).toBe(sample));
it('rejects unknown graphics, gaps and nonfinite chart data',()=>{for(const mutate of [(s:typeof sample)=>s.scenes[0].start_frame=1,(s:typeof sample)=>s.scenes[0].visual.props.values=[Infinity],(s:typeof sample)=>s.duration_frames=100]){const s=structuredClone(sample);mutate(s);expect(()=>validateStoryboard(s)).toThrow()}});
