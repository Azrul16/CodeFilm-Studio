import {it,expect} from 'vitest';
import {captionAt} from '../src/timeline';
it('looks up exact half-open boundaries and gaps',()=>{
 const captions=[{startMs:0,endMs:10},{startMs:15,endMs:25}];
 expect(captionAt(captions,-1)).toBeUndefined();
 expect(captionAt(captions,0)).toBe(captions[0]);
 expect(captionAt(captions,10)).toBeUndefined();
 expect(captionAt(captions,15)).toBe(captions[1]);
 expect(captionAt(captions,25)).toBeUndefined();
 expect(captionAt([],0)).toBeUndefined();
});
