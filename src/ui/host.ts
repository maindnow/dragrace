/** Everything the UI needs from the game shell. The UI never talks to View/GameAudio/RaceSim directly. */
import type { CarId, CarVisual, FineTune, GarageFocus, Profile, RaceSetup, Settings, Sfx, UpgradeId, ViewStats } from '../core/types';

export type Screen =
  | 'title' | 'starter' | 'home' | 'dealer' | 'upgrades' | 'finetune' | 'style'
  | 'career' | 'quick' | 'daily' | 'timetrial' | 'versus' | 'race' | 'result' | 'settings' | 'cup';

export type ActionError = 'cash' | 'owned' | 'max' | 'lastCar' | 'invalid' | 'restore' | 'wait';
export interface ActionResult { ok: boolean; cost?: number; error?: ActionError }
export type Haptic = 'light' | 'medium' | 'heavy' | 'success' | 'error';

export interface UiHost {
  /* ── profile: the host applies the sim profile functions and persists ── */
  getProfile(): Profile;
  buyCar(carId: CarId): ActionResult;
  sellCar(index: number): ActionResult;
  /** hands in the active car for this one */
  tradeCar(carId: CarId): ActionResult;
  selectCar(index: number): ActionResult;
  buyUpgrade(index: number, id: UpgradeId): ActionResult;
  applyVisual(index: number, visual: CarVisual): ActionResult;
  setTune(index: number, tune: FineTune): ActionResult;
  declineChallenge(id: string): void;
  /** entry to the next tournament with the active car */
  joinCup(): ActionResult;
  buyBarn(): ActionResult;
  skipBarn(): void;
  /** pays for the next step of a restoration */
  restoreCar(index: number): ActionResult;
  /** an explanation was shown */
  markSeen(key: string): void;
  claimDaily(date: string): { claimed: boolean; reward: number; streak: number };
  updateSettings(patch: Partial<Settings>): void;
  setTutorialDone(): void;
  resetProfile(): void;

  /* ── 3D view ── */
  /** show this car in the garage (also previews parts that are not bought) */
  showCar(visual: CarVisual, focus: GarageFocus): void;
  orbit(dx: number, dy: number, zoom: number): void;
  /** screen px covered by UI panels, so the view can centre the car in the free area */
  viewInsets?(left: number, bottom: number): void;

  /* ── race ── */
  /** host builds the sim + view, calls ui.show('race') and then ui.hud()/ui.raceEvent()/ui.result() */
  startRace(setup: RaceSetup): void;
  /** the race that is running; the shell may start one without the UI */
  raceSetup(): RaceSetup | null;
  pauseRace(paused: boolean): void;
  /** both cars are through: the result stands, so there is nothing to restart */
  raceDecided?(): boolean;
  /** abort or leave a race; the host drops the sim and returns to the garage view */
  leaveRace(): void;

  /* ── device ── */
  unlockAudio(): void;
  /** fired on every screen change (music selection etc.) */
  screenChanged(screen: Screen): void;
  sfx(name: Sfx): void;
  haptic(kind: Haptic): void;
  /** share the result (the host attaches the view snapshot) */
  share(text: string): void;
  exit(): void;
  stats?(): ViewStats & { slowest?: number };
}
