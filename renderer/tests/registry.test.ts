import {describe,it,expect} from 'vitest';
import {registry} from '../src/Graphics';
import {seeded,themes} from '../src/themes';
import {sample} from '../src/sample';
import {expandedIds} from '../src/expanded';
import contract from '../contracts/registry.json';

it('keeps the schema registry and specialized renderers in sync',()=>{expect(contract.components.map(c=>c.id)).toEqual([...registry]);expect([...registry].filter(id=>expandedIds.has(id))).toHaveLength(76);expect(new Set(contract.target_catalog.map(t=>t.component_id)).size).toBe(100)});
describe('renderer contracts',()=>{it('has unique implementations and known sample components',()=>{expect(new Set(registry).size).toBe(100);expect(registry).toContain(sample.scenes[0].visual.component)});it('random access is deterministic',()=>{expect(seeded(42,500)).toBe(seeded(42,500));expect(seeded(42,500)).not.toBe(seeded(43,500))});it('ships six themes',()=>expect(Object.keys(themes)).toHaveLength(6));it('sample covers its complete half-open timeline',()=>expect(sample.scenes.at(-1)?.end_frame).toBe(sample.duration_frames))});
