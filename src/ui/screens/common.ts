import type { CarPerf, CarSpec, CarVisual, GarageFocus, OwnedCar, Profile, RaceResult, RaceSetup, Sfx } from '../../core/types';
import { formatChf, levelProgress } from '../../sim';
import type { ActionResult, Screen, UiHost } from '../host';
import { h, type Child } from '../dom';
import { icon } from '../icons';
import { t, type Key } from '../i18n';

export interface DialogAction { label: string; kind?: 'primary' | 'danger'; run?: () => void }

/** selections that survive re-rendering and screen changes */
export interface Memory {
  setup?: RaceSetup;
  returnTo: Screen;
  result?: { result: RaceResult; setup: RaceSetup };
  rival: { reaction: number | null; sixty: number | null; eighth: number | null; trap: number | null /* km/h */ };
  dealerTab?: 'asia' | 'muscle';
  dealerCar?: string;
  starter?: string;
  upgrade?: string;
  draft?: CarVisual;
  styleTab?: string;
  custom?: string;
  slot?: string;
  district?: number;
  stage?: string;
  quick?: number;
  bet: number;
  pink: boolean;
  city?: string;
  tutorial: boolean;
  pinkSeen: boolean;
}

export interface Ctx {
  host: UiHost;
  mem: Memory;
  profile(): Profile;
  car(): OwnedCar;
  show(s: Screen): void;
  rerender(): void;
  toast(msg: string, bad?: boolean): void;
  dialog(title: string, body: Child, actions: DialogAction[]): void;
  /** plays feedback for a host action; true if it worked */
  act(r: ActionResult, sfx: Sfx, okMsg?: string): boolean;
  /** show a car in the 3D garage (only calls the host when something changed) */
  view(visual: CarVisual, focus: GarageFocus): void;
  toVersus(setup: RaceSetup, returnTo: Screen): void;
  startRace(setup: RaceSetup): void;
  startTutorial(): void;
}

export interface ScreenView {
  el: HTMLElement;
  /** panels float above the 3D car: empty space rotates the camera */
  orbit?: boolean;
  /** share of the viewport covered by panels: [left px, bottom px] */
  insets?: boolean;
  destroy?(): void;
  /** return true if the screen handled "back" itself */
  back?(): boolean;
}
export type ScreenFactory = (ctx: Ctx) => ScreenView;

export function screen(cls: string, ...children: Child[]): HTMLElement {
  return h('div', { class: `screen ${cls}` }, children);
}

export function btn(label: Child, onClick: () => void, opts: { cls?: string; icon?: string; disabled?: boolean; aria?: string; back?: boolean } = {}): HTMLButtonElement {
  return h('button', { class: `btn ${opts.cls ?? ''}`.trim(), disabled: opts.disabled, onclick: onClick, 'aria-label': opts.aria, 'data-sfx': opts.back ? 'uiBack' : undefined },
    opts.icon ? icon(opts.icon, 20) : null, label);
}

export function wallet(ctx: Ctx): HTMLElement {
  const p = ctx.profile();
  const lp = levelProgress(p);
  return h('div', { class: 'wallet' },
    h('div', { class: 'num cash' }, formatChf(p.cash)),
    h('div', { class: 'lvl' }, h('div', { class: 'num amber' }, t('c.lv', { n: lp.level })),
      h('div', { class: 'meter' }, h('i', { style: `transform:scaleX(${Math.max(0, Math.min(1, lp.frac))})` }))));
}

export function topbar(ctx: Ctx, title: string, back: () => void, extra?: Child): HTMLElement {
  return h('header', { class: 'topbar' },
    h('button', { class: 'btn icon', 'aria-label': t('c.back'), 'data-sfx': 'uiBack', onclick: back }, icon('back', 22)),
    h('h1', { class: 'title' }, title), extra, wallet(ctx));
}

export function item(o: { icon?: string; name: string; sub?: Child; end?: Child; selected?: boolean; locked?: boolean; onClick: () => void }): HTMLButtonElement {
  return h('button', { class: `item${o.locked ? ' locked' : ''}`, 'aria-selected': o.selected ? 'true' : 'false', onclick: o.onClick },
    o.icon ? icon(o.icon, 24) : null,
    h('span', { class: 'grow' }, h('div', { class: 'nm' }, o.name), o.sub ? h('div', { class: 'small dim' }, o.sub) : null),
    o.end ? h('span', { class: 'end' }, o.end) : null);
}

/** one spec value with an optional comparison; `lowerIsBetter` flips the colour */
export function stat(label: Key, value: string, unit: string, cmp?: { now: number; ref: number; digits?: number; lowerIsBetter?: boolean }, bar?: number): HTMLElement {
  let delta: HTMLElement | null = null;
  if (cmp) {
    const d = cmp.now - cmp.ref;
    const digits = cmp.digits ?? 0;
    if (Math.abs(d) >= 0.5 * 10 ** -digits) {
      const good = cmp.lowerIsBetter ? d < 0 : d > 0;
      delta = h('span', { class: `delta ${good ? 'up-good' : 'up-bad'}` }, `${d > 0 ? '+' : '−'}${Math.abs(d).toFixed(digits)}`);
    }
  }
  return h('div', { class: 'stat' }, h('div', { class: 'cap' }, t(label)),
    h('div', { class: 'val' }, h('b', null, value), unit ? h('small', null, unit) : null, delta),
    bar === undefined ? null : h('div', { class: 'bar' }, h('i', { style: `transform:scaleX(${Math.max(0.03, Math.min(1, bar))})` })));
}

export function specStats(spec: CarSpec, perf: CarPerf, ref?: CarPerf): HTMLElement {
  return h('div', { class: 'stats grow' },
    stat('st.hp', String(perf.hp), t('unit.hp'), ref && { now: perf.hp, ref: ref.hp }, perf.hp / 900),
    stat('st.nm', String(perf.nm), 'Nm', ref && { now: perf.nm, ref: ref.nm }, perf.nm / 1100),
    stat('st.kg', String(perf.massKg), 'kg', ref && { now: perf.massKg, ref: ref.massKg, lowerIsBetter: true }, perf.massKg / 2000),
    stat('st.et', perf.et.toFixed(2), 's', ref && { now: perf.et, ref: ref.et, digits: 2, lowerIsBetter: true }, (18 - perf.et) / 10),
    stat('st.zero', perf.zeroTo100.toFixed(1), 's', ref && { now: perf.zeroTo100, ref: ref.zeroTo100, digits: 1, lowerIsBetter: true }, (9 - perf.zeroTo100) / 7),
    stat('st.drive', t(`drive.${spec.drivetrain}` as Key), ''));
}

export const todayIso = (): string => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
