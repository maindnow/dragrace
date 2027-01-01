/**
 * One readable habit per named rival, carried out by the driver AI. A habit has a strong and a weak side;
 * `skill` and `react` are measured so that a rival with it is as strong on average as one without (see tests/sim/habits.test.ts).
 */
import type { HabitId, Rival } from '../core/types';

export interface HabitRule {
  /** added to the skill behind the wheel (launch, shifts, throttle), not to the reaction; both depend on the skill of the rival */
  skill(s: number): number;
  /** seconds added to the reaction */
  react(s: number): number;
  /** pointless without the bottle */
  nitro?: boolean;
}
export const HABITS: Record<HabitId, HabitRule> = {
  /** fires the nitro at once, lifts over the last 150 m */
  hothead: { skill: () => 0, react: () => -0.08, nitro: true },
  /** reacts at lightning speed, now and then before the green; the rest is hectic */
  jumpy: { skill: s => -0.28 - 0.9 * Math.max(0, 0.7 - s), react: () => 0 },
  /** misses a shift when the player leads after 200 m */
  nervy: { skill: () => 0, react: () => -0.03 },
  /** weak start, perfect shifts */
  slowpoke: { skill: () => 0, react: s => Math.max(0, 0.95 * (0.73 - s)) },
  /** keeps the nitro for the end */
  saver: { skill: () => 0, react: () => -0.1, nitro: true },
  /** shifts far too early in the wet */
  rainshy: { skill: () => 0.3, react: s => -0.1 + 0.2 * (0.5 - s) },
};
export const HABIT_IDS = Object.keys(HABITS) as HabitId[];
/** share of races a jumpy rival gives away with a false start */
export const JUMP_CHANCE = 0.05;
/** metres before the finish where a hothead runs out of nerve, and metres after which a nervy rival looks across; less on short races */
export const FADE = 150, LOOK = 200;
/** the habit shows only where it can: no nitro habit without a bottle, no fear of rain in the dry */
export const activeHabit = (r: Rival, wet: boolean): HabitId | undefined =>
  (!r.habit || (r.habit === 'rainshy' && !wet) || (HABITS[r.habit].nitro && r.car.upgrades.nitro < 1) ? undefined : r.habit);
