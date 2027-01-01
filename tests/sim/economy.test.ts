/** Three kinds of player from the first race on: when they change cars, what they earn, and whether the extras break the economy. */
import { describe, expect, it, vi } from 'vitest';
import {
  CAR_SPECS, DEALER_CARS, applyResult, autoTune, buyBarn, buyCar, buyUpgrade, careerRaces, careerSetup, carPerf, cupOffer, cupOpen, cupSetup, joinCup, missionOffers, newProfile,
  nextCareerRace, quickRaces, restoreCar, setTune, tradeCar, upgradePrice, workshopCar,
} from '../../src/sim';
import { UPGRADE_IDS } from '../../src/core/types';
import type { CarId, MissionId, Profile, RaceSetup } from '../../src/core/types';
import { PEOPLE, drive, type Person } from './people';

// simulated races: slow on a busy machine
vi.setConfig({ testTimeout: 300000 });

const et = (p: Profile) => carPerf(p.cars[p.active]).et;
function parts(p: Profile, stage: number): Profile {
  for (;;) {
    const c = p.cars[p.active], now = carPerf(c).et;
    if (workshopCar(c)) return p;
    const best = UPGRADE_IDS.map(id => ({ id, n: c.upgrades[id] + 1 })).filter(x => x.n <= stage && upgradePrice(c.carId, x.id, x.n) <= p.cash)
      .map(x => ({ ...x, value: (now - carPerf({ ...c, upgrades: { ...c.upgrades, [x.id]: x.n } }).et + 0.004) / upgradePrice(c.carId, x.id, x.n) })).sort((a, b) => b.value - a.value)[0];
    if (!best) return setTune(p, p.active, autoTune(c)).profile;
    p = buyUpgrade(p, p.active, best.id).profile;
  }
}
/** buys the quickest thing the money allows, a new car if it is clearly quicker */
function shop(p: Profile): Profile {
  const keep = parts(p, 2), now = et(keep);
  const cars = DEALER_CARS.map(id => tradeCar(p, id)).filter(o => o.ok).map(o => parts(o.profile, 2)).sort((a, b) => et(a) - et(b))[0];
  return cars && et(cars) < now - 0.15 ? cars : keep;
}

interface Life { change: number[]; cash: number[]; races: number; won: number; career: number; cups: number; titles: number; earned: number; barn: CarId | null }
function live(who: Person, seed: number, extras: boolean, max: number): Life {
  let p = buyCar(newProfile(), 'hibana').profile, lost = 0;
  const out: Life = { change: [], cash: [], races: 0, won: 0, career: 0, cups: 0, titles: 0, earned: 0, barn: null };
  const go = (setup: RaceSetup) => {
    const offers = extras ? missionOffers(p, setup, p.cars[p.active]) : [], easy: MissionId[] = ['noNitro', 'noSpin', 'launch', 'allPerfect'];
    const s = { ...setup, mission: offers.find(m => easy.includes(m)) }, r = drive(s, p, who, seed * 1000 + out.races), before = p.cash;
    p = applyResult(p, s, r);
    out.cash.push(p.cash - before); out.races++; if (r.win) out.won++;
    return r.win;
  };
  while (out.races < max) {
    const model = p.cars[p.active].carId;
    if (extras) {
      // a find is taken when it does not eat up everything, and worked on next to the racing
      if (p.barn && p.barn.price < p.cash * 0.7) { out.barn ??= p.barn.carId; const a = p.active; p = { ...buyBarn(p).profile, active: a }; }
      const i = p.cars.findIndex(workshopCar);
      if (i >= 0) { p = restoreCar(p, i).profile; if (!workshopCar(p.cars[i]) && carPerf(p.cars[i]).et < et(p)) p = { ...p, active: i }; }
    }
    p = shop(p);
    if (p.cars[p.active].carId !== model) out.change.push(out.races + 1);
    if (extras && p.stats.races >= 6 && out.races % 8 === 0 && cupOffer(p).fee < p.cash) {
      p = joinCup(p).profile; out.cups++; out.cash[out.cash.length - 1] -= p.cup!.fee;
      while (cupOpen(p)) go(cupSetup(p.cup!));
      if (p.cup!.state === 'won') out.titles++;
      continue;
    }
    const next = nextCareerRace(p);
    if (next && lost < 1) { if (!go(careerSetup(next.id, {}, careerRaces(p)))) lost = 2; }
    else { go(quickRaces(p, seed * 77 + out.races)[1].setup); lost--; }
  }
  out.career = p.careerDone.length;
  out.earned = p.stats.earned;
  return out;
}
const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / Math.max(1, v.length);

describe('a player’s first weeks', () => {
  const MAX = 30, SEEDS = [1, 2, 3];
  const report: string[] = [], all: Record<string, Life[]> = {};
  for (const [name, who] of Object.entries(PEOPLE)) it(`${name.toLowerCase()}: first car change around race 4, the next one not long after`, () => {
    for (const extras of [false, true]) {
      const lives = SEEDS.map(s => live(who, s, extras, MAX));
      all[name + (extras ? '+' : '')] = lives;
      const nth = (n: number) => mean(lives.map(l => l.change[n] ?? MAX));
      report.push(`${name.padEnd(8)} ${extras ? 'extras' : 'plain '} 2nd car race ${nth(0).toFixed(1)}, 3rd ${nth(1).toFixed(1)}, won ${(mean(lives.map(l => l.won / l.races)) * 100).toFixed(0)} %, career ${mean(lives.map(l => l.career)).toFixed(1)}/25 after ${MAX}, `
        + `CHF/race 1-10 ${mean(lives.map(l => mean(l.cash.slice(0, 10)))).toFixed(0)}, 11-25 ${mean(lives.map(l => mean(l.cash.slice(10, 25)))).toFixed(0)}, 26-30 ${mean(lives.map(l => mean(l.cash.slice(25, 30)))).toFixed(0)}, cups ${mean(lives.map(l => l.cups)).toFixed(1)}/${mean(lives.map(l => l.titles)).toFixed(1)}`);
      expect(nth(0), `${name} first change`).toBeGreaterThanOrEqual(2);
      expect(nth(0), `${name} first change`).toBeLessThanOrEqual(name === 'BEGINNER' ? 9 : 6);
      expect(nth(1), `${name} second change`).toBeLessThanOrEqual(name === 'BEGINNER' ? 22 : 15);
    }
    console.log(report.splice(0).join('\n'));
  });
  it('tournaments, missions and barn finds add something, but plain racing stays a way to get on', () => {
    for (const name of Object.keys(PEOPLE)) {
      const cash = (k: string) => mean(all[k].map(l => mean(l.cash.slice(5))));
      const ratio = cash(name + '+') / cash(name);
      expect(ratio, name).toBeGreaterThan(0.6);
      expect(ratio, name).toBeLessThan(1.7);
    }
    expect(CAR_SPECS.hibana.price).toBe(9000);
  });
});
