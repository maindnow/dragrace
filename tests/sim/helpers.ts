import type { CarId, DriverInput, Profile, RaceEvent, RaceResult, RaceSetup } from '../../src/core/types';
import { RaceSim } from '../../src/sim';
import type { RaceOptions } from '../../src/sim';

export const OPTS: RaceOptions = { seed: 1, assist: false, autoStage: true };

/** runs a whole race with a bot at the wheel */
export function race(setup: RaceSetup, profile: Profile, skill: number, seed = 1, opts: Partial<RaceOptions> = {}): { result: RaceResult; events: RaceEvent[]; sim: RaceSim } {
  const sim = new RaceSim(setup, profile.cars[profile.active], { ...OPTS, seed, ...opts });
  const events: RaceEvent[] = [];
  for (let i = 0; i < 60 * 90 && !sim.done; i++) events.push(...sim.step(1 / 60, sim.aiInput(skill)));
  return { result: sim.result(profile), events, sim };
}

export const input = (p: Partial<DriverInput> = {}): DriverInput => ({ throttle: 0, shiftUp: false, shiftDown: false, nitro: false, launch: false, ...p });

export const CARS: CarId[] = ['hibana', 'stormjaw', 'kagero', 'duskrider', 'yamori', 'gravelhorn', 'akatombo', 'kumotori', 'vexhammer', 'amagumo', 'tsumuji', 'oboro', 'coldharrow', 'slagrunner', 'bramblefang', 'gallowmane', 'yoarashi', 'nightrasp', 'tetsuarashi'];
