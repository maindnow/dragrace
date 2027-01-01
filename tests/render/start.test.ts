import { describe, expect, it } from 'vitest';
import { StartTree } from '../../src/render/trackside';

describe('start tree with a head start', () => {
  it('the lane that still waits keeps its lights when the other one is away', () => {
    const t = new StartTree(); t.event({ t: 'tree', lane: 'both', light: 'stage' });
    for (const light of ['amber1', 'green'] as const) t.event({ t: 'tree', lane: 0, light });
    for (let i = 0; i < 60; i++) t.update(1 / 60, [true, false]);
    expect(t.level(0, 1)).toBeLessThan(0.05); expect(t.level(0, 5)).toBe(1); expect(t.level(1, 1)).toBe(1); expect(t.level(1, 5)).toBe(0);
    t.event({ t: 'tree', lane: 1, light: 'green' }); expect(t.level(1, 5)).toBe(1); t.dispose();
  });
});
