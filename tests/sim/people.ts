/** Player models shared by the balance tests: no throttle control, human reaction, touch latency, assist on. */
import type { CarId, OwnedCar, Profile, RaceSetup } from '../../src/core/types';
import { RaceSim, autoTune, fullUpgrades, makeOwnedCar, makeRng, newProfile, type RaceOptions } from '../../src/sim';
import { input } from './helpers';

export interface Person { reaction: number; rev: number; shift: number; nitro: number }
/** seconds from seeing to touching incl. 65 ms screen + touch latency; rev = needle error in rpm (sigma) */
export const BEGINNER: Person = { reaction: 0.49, rev: 900, shift: 0.42, nitro: 3 };
export const AVERAGE: Person = { reaction: 0.37, rev: 420, shift: 0.33, nitro: 1.5 };

export function drive(setup: RaceSetup, profile: Profile, who: Person, seed: number, opts: Partial<RaceOptions> = {}) {
  const rng = makeRng(seed * 7919 + 3), n = () => (rng() + rng() + rng() + rng() - 2) * 1.7;
  const sim = new RaceSim(setup, profile.cars[profile.active], { seed, assist: true, autoStage: true, ...opts });
  const reaction = Math.max(0.1, who.reaction + n() * 0.09), revs = n() * who.rev, warm = 0.66 + n() * 0.1;
  let hot = 0, since = 0;
  for (let i = 0; i < 60 * 70 && !sim.done; i++) {
    const s = sim.snapshot(), c = s.cars[0], z = c.zone;
    if (s.phase === 'burnout') sim.step(1 / 60, input({ throttle: 1, launch: c.tireTemp >= warm }));
    else if (!c.launched) {
      // steer the needle to the middle of the green band, slightly off
      const want = z ? (z.perfectLo + z.perfectHi) / 2 + revs : 0;
      sim.step(1 / 60, input({ throttle: Math.min(1, Math.max(0, 0.35 + (want - c.rpm) / 1500)), launch: s.phase === 'race' && s.raceTime >= reaction }));
    } else {
      since += 1 / 60;
      hot = z && !c.shifting && c.rpm >= z.perfectLo ? hot + 1 / 60 : 0;
      sim.step(1 / 60, input({ throttle: 1, shiftUp: hot >= who.shift, nitro: since > who.nitro }));
      if (hot >= who.shift) hot = 0;
    }
  }
  return sim.result(profile);
}
export const winRate = (setup: RaceSetup, p: Profile, who: Person, runs = 40): number =>
  Array.from({ length: runs }, (_, i) => drive(setup, p, who, i + 1).win).filter(Boolean).length / runs;
export const garage = (car: OwnedCar): Profile => ({ ...newProfile(), cars: [car] });
export const maxed = (id: CarId): Profile => { const c = makeOwnedCar(id, fullUpgrades()); c.tune = autoTune(c); return garage(c); };

