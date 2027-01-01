import { expect, it } from 'vitest';
import { RACE_DISTANCE, type CarId, type RaceFormat, type RaceSetup } from '../../src/core/types';
import { RaceSim, autoTune, defaultTune, fullUpgrades, makeOwnedCar, newProfile, noUpgrades } from '../../src/sim';
import { CARS, OPTS, input } from './helpers';

const car = (id: CarId, full: boolean) => { const upgrades = full ? fullUpgrades() : noUpgrades(); return { ...makeOwnedCar(id), upgrades, tune: full ? autoTune({ carId: id, upgrades }) : defaultTune(id) }; };
const setup = (format: RaceFormat): RaceSetup => ({
  mode: 'quick', track: 'zurich', wet: false, weather: 'clear', format, purse: 1000, bet: 0, pinkSlip: false,
  rival: { id: 'x', name: 'T', crew: '', boss: false, car: car('hibana', false), skill: 0.7, taunt: { de: '', en: '' }, defeat: { de: '', en: '' }, color: '#fff' },
});

it('the scene after the finish ends while there is still street, and a slow opponent is not waited for', () => {
  for (const format of ['quarter', 'sprint', 'kilometre'] as const) for (const id of CARS) {
    const s = new RaceSim(setup(format), car(id, true), OPTS);
    while (!s.snapshot().cars[0].finished) s.step(1 / 60, s.aiInput(0.95));
    for (let i = 0; i < 180; i++) s.step(1 / 60, input());
    const at = s.snapshot().cars[0];
    expect(at.distance - RACE_DISTANCE[format], `${id} ${format}`).toBeLessThan(340);
    expect(at.speed).toBeGreaterThan(5);
    s.settle();
    expect(s.done).toBe(true);
    const r = s.result({ ...newProfile(), cars: [car(id, true)], active: 0 });
    expect(r.win).toBe(true);
    expect(r.rivalEt).toBeGreaterThan(r.et);
  }
}, 60_000);
