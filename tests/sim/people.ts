/** Player models shared by the balance tests: no throttle control, human reaction, touch latency, assist on. */
import { RACE_DISTANCE } from '../../src/core/types';
import type { CarId, OwnedCar, Profile, RaceSetup } from '../../src/core/types';
import { RaceSim, autoTune, fullUpgrades, makeOwnedCar, makeRng, newProfile, type RaceOptions } from '../../src/sim';
import { input } from './helpers';

export interface Person { reaction: number; rev: number; shift: number; nitro: number; /** how often the right gear is in before a rolling start */ gear: number }
/** seconds from seeing to touching incl. 65 ms screen + touch latency; rev = needle error in rpm (sigma) */
export const BEGINNER: Person = { reaction: 0.49, rev: 900, shift: 0.42, nitro: 3, gear: 0.55 };
export const AVERAGE: Person = { reaction: 0.37, rev: 420, shift: 0.33, nitro: 1.5, gear: 0.85 };
/** has played for weeks */
export const GOOD: Person = { reaction: 0.3, rev: 220, shift: 0.24, nitro: 0.9, gear: 0.97 };
export const PEOPLE = { BEGINNER, AVERAGE, GOOD };

export function drive(setup: RaceSetup, profile: Profile, who: Person, seed: number, opts: Partial<RaceOptions> = {}) {
  const rng = makeRng(seed * 7919 + 3), n = () => (rng() + rng() + rng() + rng() - 2) * 1.7;
  const sim = new RaceSim(setup, profile.cars[profile.active], { seed, assist: true, autoStage: true, ...opts });
  const reaction = Math.max(0.1, who.reaction + n() * 0.09), revs = n() * who.rev, warm = 0.66 + n() * 0.1;
  const right = rng() < who.gear;
  let hot = 0, since = 0;
  for (let i = 0; i < 60 * 70 && !sim.done; i++) {
    const s = sim.snapshot(), c = s.cars[0], z = c.zone;
    if (s.phase === 'burnout') sim.step(1 / 60, input({ throttle: 1, launch: c.tireTemp >= warm }));
    else if (!c.launched && sim.rolling) {
      // arrives a gear too high: whoever does not see it stays there
      const go = s.wait![0] <= -reaction, look = right && s.time > 1 && !!z;
      sim.step(1 / 60, input({ throttle: go ? 1 : 0, shiftDown: look && c.rpm < z!.goodLo, shiftUp: look && c.rpm > z!.goodHi }));
    } else if (!c.launched) {
      // steer the needle to the middle of the green band, slightly off
      const want = z ? (z.perfectLo + z.perfectHi) / 2 + revs : 0;
      sim.step(1 / 60, input({ throttle: Math.min(1, Math.max(0, 0.35 + (want - c.rpm) / 1500)), launch: s.wait![0] <= -reaction && s.phase !== 'stage' }));
    } else {
      since += 1 / 60;
      hot = z && !c.shifting && c.rpm >= z.perfectLo ? hot + 1 / 60 : 0;
      // a player with a mission drives for it, as far as a thumb can: lifting is easy, everything else is the usual skill
      const r = s.cars[1], task = setup.mission, lead = r ? c.distance - r.distance : 0, left = RACE_DISTANCE[setup.format] - c.distance, gone = c.distance / (c.distance + left);
      const spare = lead / Math.max(5, c.speed);
      const lift = (task === 'close' && gone > 0.6 && spare > 0.14) || (task === 'slowTrap' && !!r && gone > 0.55 && spare > 0.16 && c.speed > r.speed - 1)
        || (task === 'comeback' && gone > 0.2 && gone < 0.5 && lead > -1.5);
      sim.step(1 / 60, input({ throttle: lift ? 0 : task === 'noSpin' && c.slip > 0.05 ? 0.6 : 1, shiftUp: hot >= who.shift, nitro: task !== 'noNitro' && !lift && since > who.nitro }));
      if (hot >= who.shift) hot = 0;
    }
  }
  return sim.result(profile);
}
export const winRate = (setup: RaceSetup, p: Profile, who: Person, runs = 40): number =>
  Array.from({ length: runs }, (_, i) => drive(setup, p, who, i + 1).win).filter(Boolean).length / runs;
export const garage = (car: OwnedCar): Profile => ({ ...newProfile(), cars: [car] });
export const maxed = (id: CarId): Profile => { const c = makeOwnedCar(id, fullUpgrades()); c.tune = autoTune(c); return garage(c); };

