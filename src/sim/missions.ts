/** Optional tasks before a race: pick one of three, win and do it, and the purse grows. Missing it costs nothing. */
import type { Lang, LaunchGrade, MissionId, OwnedCar, Profile, RaceSetup } from '../core/types';
import { hashString, makeRng } from './rng';

type L = Record<Lang, string>;
export interface RaceFacts { win: boolean; margin: number | null; perfect: number; shifts: number; spin: number; nitro: number; grade: LaunchGrade | null; reaction: number; trap: number; rivalTrap: number; behind: boolean }
interface Mission { pay: number; name: L; help: L; done(f: RaceFacts): boolean; fits?(s: RaceSetup, c: OwnedCar): boolean }
/** every task needs the win; `pay` is the share of the purse on top, measured with simulated players (tests/sim/missions.test.ts) */
export const MISSIONS: Record<MissionId, Mission> = {
  noNitro: { pay: 0.3, name: { de: 'Ohne Nitro', en: 'No nitro' }, help: { de: 'Gewinne, ohne die Flasche zu öffnen.', en: 'Win without opening the bottle.' },
    done: f => f.nitro === 0, fits: (_, c) => c.upgrades.nitro > 0 },
  allPerfect: { pay: 0.3, name: { de: 'Alles perfekt', en: 'All perfect' }, help: { de: 'Gewinne und schalte jeden Gang im Grünen.', en: 'Win with every shift in the green.' },
    done: f => f.shifts >= 2 && f.perfect === f.shifts },
  close: { pay: 0.6, name: { de: 'Knapp', en: 'Close call' }, help: { de: 'Gewinne mit weniger als 0.2 s Vorsprung.', en: 'Win by less than 0.2 s.' },
    done: f => f.margin !== null && f.margin < 0.2 },
  noSpin: { pay: 0.15, name: { de: 'Kein Radschlupf', en: 'No wheelspin' }, help: { de: 'Gewinne, ohne dass die Räder durchdrehen.', en: 'Win without spinning the wheels.' },
    done: f => f.spin < 0.05, fits: s => s.format !== 'roll' },
  slowTrap: { pay: 0.35, name: { de: 'Langsamer im Ziel', en: 'Slower at the line' }, help: { de: 'Gewinne, obwohl der Gegner mit mehr Tempo ins Ziel fährt.', en: 'Win although your rival crosses the line faster.' },
    done: f => f.trap < f.rivalTrap },
  launch: { pay: 0.2, name: { de: 'Perfekter Start', en: 'Perfect launch' }, help: { de: 'Gewinne nach einem perfekten Start.', en: 'Win after a perfect launch.' },
    done: f => f.grade === 'perfect' },
  comeback: { pay: 0.8, name: { de: 'Von hinten', en: 'From behind' }, help: { de: 'Liege bei halber Strecke zurück und gewinne trotzdem.', en: 'Be behind at half distance and still win.' },
    done: f => f.behind, fits: s => s.format !== 'handicap' },
  reaction: { pay: 0.4, name: { de: 'Hellwach', en: 'Wide awake' }, help: { de: 'Gewinne mit einer Reaktion unter 0.35 s.', en: 'Win with a reaction below 0.35 s.' },
    done: f => f.reaction >= 0 && f.reaction < 0.35 },
};
export const missionDone = (id: MissionId, f: RaceFacts): boolean => f.win && MISSIONS[id].done(f);

/** three tasks that fit the race; the same ones until the next race is over, so leaving and coming back does not help */
export function missionOffers(p: Profile, setup: RaceSetup, car: OwnedCar): MissionId[] {
  if (!setup.rival || setup.purse <= 0 || setup.mode === 'timetrial' || setup.mode === 'cup') return [];
  const rng = makeRng(hashString(`mission:${setup.stageId ?? setup.track + setup.rival.id}:${p.stats.races}`));
  const pool = (Object.keys(MISSIONS) as MissionId[]).filter(id => MISSIONS[id].fits?.(setup, car) ?? true);
  const out: MissionId[] = [];
  while (out.length < 3 && pool.length) out.push(pool.splice(Math.floor(rng() * pool.length), 1)[0]);
  return out;
}
