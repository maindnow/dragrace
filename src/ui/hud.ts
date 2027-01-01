/** race HUD. Built once per race; update() only writes transforms, classes and changed text. */
import { QUARTER_MILE, EIGHTH_MILE, RACE_DISTANCE } from '../core/types';
import type { CarState, MissionId, RaceEvent, RaceFormat, RacePhase, RaceSnapshot } from '../core/types';
import { MISSIONS, TIRES_WARM } from '../sim';
import { clamp, h, setText } from './dom';
import { icon } from './icons';
import { t, tr, type Key } from './i18n';
import { RaceInput } from './input';
import { Tach } from './tach';

export interface HudOptions {
  input: RaceInput;
  format: RaceFormat;
  mission?: MissionId;
  redline: number; limiter: number; gears: number; hasNitro: boolean;
  showFps: () => string | null;
  haptic(kind: 'light' | 'medium' | 'heavy' | 'success' | 'error'): void;
  onPause(): void;
  scale: () => number;
  tutorial: boolean;
  onTutorialSkip(): void;
  newcomer: boolean;
  autoStage: boolean;
}

const LIGHTS = ['prestage', 'stage', 'amber1', 'amber2', 'amber3', 'green'] as const;

export class Hud {
  readonly el: HTMLElement;
  private tach = new Tach();
  private hintP = h('p', { role: 'status' });
  private paddle: HTMLButtonElement;
  private paddleTxt = h('span');
  private flash = h('i', { 'aria-hidden': 'true' });
  private downBtn: HTMLButtonElement;
  private nitroBtn: HTMLButtonElement;
  private pedal: HTMLElement;
  private pedalFill = h('i');
  private tree: HTMLElement;
  private lamps: HTMLElement[][] = [];
  private me = h('div', { class: 'car me' }, h('i'));
  private rv: HTMLElement | null = null;
  private track = h('div', { class: 'track' });
  private gap = h('div', { class: 'gap' });
  private callout = h('div', { class: 'callout', 'aria-live': 'polite' }, h('b'), h('span'));
  /** black cover for the cut back to the line */
  private shade = h('i', { class: 'shade', 'aria-hidden': 'true' });
  private fps = h('div', { class: 'fps' });
  private coach: HTMLElement | null = null;
  private coachText = h('p');
  private coachStep = 0;
  private trackW = 0;
  private readonly distance: number;
  private readonly roll: boolean;
  /** what is different in this race, large and early; a missing warm-up must not look like a mistake */
  private banner = h('div', { class: 'banner', role: 'status' });
  private bannerFor = 0;
  /** handicap: seconds until the own lights turn green while the rival is already driving */
  private clock = h('div', { class: 'waitbox' }, h('span'), h('b', { class: 'num' }));
  private sized = false;
  private phase: RacePhase = 'burnout';
  private greenAt = 0;
  private lastPaddle = '';
  private lastHint = '';
  private lastPedal = -1;
  private time = 0;
  private fpsAt = 0;
  private dead: (() => void)[] = [];

  constructor(private o: HudOptions) {
    const inp = o.input;
    this.distance = RACE_DISTANCE[o.format];
    this.roll = o.format === 'roll';
    this.paddle = h('button', { class: 'paddle wait', 'data-silent': true }, this.flash, this.paddleTxt);
    this.downBtn = h('button', { class: 'downbtn', 'data-silent': true }, icon('down', 18), t('hud.down'));
    this.nitroBtn = h('button', { class: 'nitrobtn', 'data-silent': true, disabled: !o.hasNitro }, icon('nitro', 26), t('hud.nitro'));
    this.pedal = h('div', { class: 'pedal', role: 'slider', 'aria-label': t('hud.gas'), 'aria-valuemin': 0, 'aria-valuemax': 100 },
      this.pedalFill, h('div', { class: 'up' }, icon('up', 26)), h('div', { class: 'lbl' }, t('hud.gas')));

    // launch, shift and nitro vibrate through the race events in the shell
    this.press(this.paddle, () => { if (inp.launched || this.roll) inp.shiftUp(); else inp.launch(); this.blink(); });
    this.press(this.downBtn, () => { inp.shiftDown(); o.haptic('light'); });
    this.press(this.nitroBtn, () => { inp.nitroTouch = true; }, () => { inp.nitroTouch = false; });
    this.bindPedal();

    // two lanes are built; the rival column shows once the snapshot has a second car
    this.tree = h('div', { class: 'tree solo off' });
    this.lamps = [[], []];
    for (const light of LIGHTS) {
      this.lamps.forEach((l, lane) => {
        const cls = light === 'prestage' || light === 'stage' ? 'stg' : light === 'green' ? 'g' : 'a';
        const i = h('i', { class: lane ? `${cls} l1` : cls });
        l.push(i);
        this.tree.append(i);
      });
    }

    const mk = (m: number, label: string, end = false) => [
      h('div', { class: end ? 'mk end' : 'mk', style: `left:${(m / this.distance) * 100}%` }),
      h('div', { class: 'mkl', style: `left:${(m / this.distance) * 100}%` }, label),
    ];
    this.track.append(h('div', { class: 'mk', style: 'left:0' }), ...[EIGHTH_MILE, QUARTER_MILE, 1000].filter(m => m <= this.distance + 0.01).flatMap(m => mk(m, `${Math.floor(m)} m`, m > this.distance - 0.01)), this.me);

    const pause = h('button', { class: 'btn icon pausebtn', 'aria-label': t('hud.pause'), onclick: () => o.onPause() }, icon('pause', 22));
    this.el = h('div', { class: 'hud' }, this.shade,
      h('div', { class: 'progress' }, this.track), this.gap, this.tree, this.callout, this.banner, this.clock,
      o.mission ? h('div', { class: 'task' }, icon('star', 14), tr(MISSIONS[o.mission].name)) : null,
      this.tach.el, h('div', { class: 'hint' }, this.hintP),
      this.pedal, this.nitroBtn, this.downBtn, this.paddle, pause, this.fps);

    if (this.roll) this.el.classList.add('roll');
    this.announce();
    if (o.tutorial) {
      this.coach = h('div', { class: 'coachbox' }, h('div', { class: 'cap' }, t('tut.title')), this.coachText,
        h('button', { class: 'btn sm', onclick: () => { this.coach?.remove(); this.coach = null; this.el.classList.remove('tutoring'); this.highlight(null); o.onTutorialSkip(); } }, t('tut.skip')));
      this.el.append(this.coach);
      this.el.classList.add('tutoring');
    }
  }

  /** which kind of race this is, for everything but the classic run */
  private announce(): void {
    const f = this.o.format;
    this.bannerFor = f === 'quarter' || f === 'handicap' ? 0 : this.roll ? 4.2 : 3.2;
    if (this.bannerFor) this.banner.replaceChildren(h('b', { class: 'num' }, t(`fmt.${f}` as Key)), h('span', null, t(`hud.${f}.sub` as Key)));
    this.banner.classList.toggle('on', this.bannerFor > 0);
  }

  /** both head start messages need the snapshot, so the handicap banner waits for the first one */
  private handicap(wait: [number, number]): void {
    const lead = wait[1] - wait[0];
    if (!this.banner.childElementCount && Math.abs(lead) > 0.005) {
      this.banner.replaceChildren(h('b', { class: 'num' }, t('fmt.handicap')), h('span', null, t(lead > 0 ? 'vs.ahead' : 'vs.behind', { s: Math.abs(lead).toFixed(2) })));
      this.bannerFor = 3.2;
      this.banner.classList.add('on');
    }
    // the numbers count only once the first car is away
    const mine = wait[1] <= 0 && wait[0] > 0, theirs = wait[0] <= 0 && wait[1] > 0;
    if (mine !== this.clock.classList.contains('on')) this.clock.classList.toggle('on', mine);
    if (mine) { setText(this.clock.children[0] as HTMLElement, t('hud.waiting')); setText(this.clock.children[1] as HTMLElement, wait[0].toFixed(1)); }
    if (theirs !== this.clock.classList.contains('them')) this.clock.classList.toggle('them', theirs);
    if (theirs) { setText(this.clock.children[0] as HTMLElement, t('hud.waits')); setText(this.clock.children[1] as HTMLElement, wait[1].toFixed(1)); }
  }

  private press(el: HTMLElement, down: () => void, up?: () => void): void {
    let id: number | null = null;
    el.addEventListener('pointerdown', e => {
      e.preventDefault();
      if (id !== null) return;
      id = e.pointerId;
      try { el.setPointerCapture(e.pointerId); } catch { /* synthetic events */ }
      el.classList.add('press', 'held');
      down();
    });
    const end = (e: PointerEvent) => {
      if (e.pointerId !== id) return;
      id = null;
      el.classList.remove('press', 'held');
      up?.();
    };
    el.addEventListener('pointerup', end);
    el.addEventListener('pointercancel', end);
    el.addEventListener('lostpointercapture', end);
    el.addEventListener('contextmenu', e => e.preventDefault());
  }

  /** short amber fill on tap; the paddle stays see-through otherwise */
  private blink(): void {
    const timing = { duration: 140, easing: 'ease-out' };
    this.flash.animate([{ opacity: 1 }, { opacity: 1, offset: 0.5 }, { opacity: 0 }], timing);
    this.paddleTxt.animate([{ color: '#0B0D10', textShadow: 'none' }, { color: '#0B0D10', textShadow: 'none', offset: 0.5 }, {}], timing);
  }

  private bindPedal(): void {
    const inp = this.o.input;
    let top = 0, height = 1;
    const read = (e: PointerEvent) => { inp.pedal = clamp((top + height * 0.9 - e.clientY) / (height * 0.75)); };
    let id: number | null = null;
    this.pedal.addEventListener('pointerdown', e => {
      e.preventDefault();
      if (id !== null) return;
      id = e.pointerId;
      const r = this.pedal.getBoundingClientRect();
      top = r.top; height = r.height;
      try { this.pedal.setPointerCapture(e.pointerId); } catch { /* synthetic events */ }
      read(e);
    });
    this.pedal.addEventListener('pointermove', e => { if (e.pointerId === id) read(e); });
    const end = (e: PointerEvent) => { if (e.pointerId === id) { id = null; inp.release(); } };
    this.pedal.addEventListener('pointerup', end);
    this.pedal.addEventListener('pointercancel', end);
    this.pedal.addEventListener('lostpointercapture', end);
  }

  /** call after the element is in the document and on resize */
  measure(): void {
    const h_ = this.el.clientHeight || 427;
    const small = h_ < 390;
    this.tach.setup(small ? 222 : 250, this.o.redline, this.o.limiter, this.o.scale());
    this.trackW = this.track.clientWidth;
    this.sized = true;
  }

  destroy(): void { for (const d of this.dead) d(); this.el.remove(); }

  blackout(seconds: number): void {
    this.shade.getAnimations().forEach(a => a.cancel());
    this.shade.animate([{ opacity: 0 }, { opacity: 1 }], { duration: seconds * 1000, easing: 'ease-in', fill: 'forwards' });
  }

  restage(): void {
    for (const lane of this.lamps) for (const l of lane) l.classList.remove('on');
    for (const [k, light] of LIGHTS.entries()) if (light === 'green') for (const lane of this.lamps) lane[k].className = lane === this.lamps[1] ? 'g l1' : 'g';
    this.greenAt = 0;
    this.banner.replaceChildren();
    this.announce();
    this.el.classList.remove('over', 'foul');
    this.shade.getAnimations().forEach(a => a.cancel());
    this.shade.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 350, easing: 'ease-out' });
  }

  update(snap: RaceSnapshot, dt: number): void {
    if (!this.sized) this.measure();
    const s = snap.cars[0], r = snap.cars[1];
    this.time += dt;
    // the own lights count: in a handicap race the other car may already be on its way
    const waiting = snap.phase === 'race' && !s.launched && (snap.wait?.[0] ?? 0) > 0;
    this.phase = waiting ? 'countdown' : snap.phase;
    // the tree is about to light up behind the banner
    if (this.roll && snap.phase === 'countdown') this.bannerFor = Math.min(this.bannerFor, 0.01);
    if (this.bannerFor > 0 && ((this.bannerFor -= dt) <= 0 || s.launched)) { this.bannerFor = 0; this.banner.classList.remove('on'); }
    if (snap.wait && this.o.format === 'handicap') this.handicap(snap.wait);
    this.o.input.launched = s.launched;
    this.tach.draw(s, this.o.gears);

    this.me.style.transform = `translate3d(${clamp(s.distance / this.distance) * this.trackW}px,0,0)`;
    if (r) {
      if (!this.rv) {
        this.rv = h('div', { class: 'car rv' }, h('i'));
        this.track.append(this.rv);
        this.tree.classList.remove('solo');
      }
      this.rv.style.transform = `translate3d(${clamp(r.distance / this.distance) * this.trackW}px,0,0)`;
      const d = Math.round(s.distance - r.distance);
      const show = snap.phase === 'race' || snap.phase === 'finish';
      setText(this.gap, show && d !== 0 ? `${d > 0 ? '+' : '−'}${t('hud.gap', { m: Math.abs(d) })}` : '');
      const col = d >= 0 ? 'gap amber' : 'gap blue';
      if (this.gap.className !== col) this.gap.className = col;
    }

    const th = Math.round(this.o.input.throttle * 50) / 50;
    if (th !== this.lastPedal) {
      this.lastPedal = th;
      this.pedalFill.style.transform = `scaleY(${th})`;
      this.pedal.setAttribute('aria-valuenow', String(Math.round(th * 100)));
    }

    this.updatePaddle(s, this.phase);
    this.updateHint(s, this.phase, waiting);
    // the tree only matters for the countdown; it lingers just long enough to show green or red
    const off = this.phase !== 'countdown' && !(this.greenAt > 0 && this.time - this.greenAt < 1.2);
    if (off !== this.tree.classList.contains('off')) this.tree.classList.toggle('off', off);
    if (this.coach) this.updateCoach(s);

    if (this.time - this.fpsAt > 0.5) {
      this.fpsAt = this.time;
      setText(this.fps, this.o.showFps() ?? '');
    }
  }

  private updatePaddle(s: CarState, phase: RacePhase): void {
    const z = s.zone;
    let label: Key, cls: string;
    if (!s.launched && this.roll) {
      label = 'hud.up';
      cls = z && s.rpm > z.goodHi ? 'paddle hot' : 'paddle';
    } else if (!s.launched) {
      // the launch button also ends the burnout and, without auto staging, rolls to the line
      label = phase === 'burnout' ? (s.tireTemp >= TIRES_WARM ? 'hud.ready' : 'hud.warm') : phase === 'stage' ? 'hud.roll' : 'hud.launch';
      cls = phase === 'race' ? 'paddle hot' : phase === 'countdown' ? 'paddle ready'
        : phase === 'burnout' && s.tireTemp >= TIRES_WARM ? 'paddle ready' : 'paddle';
      if ((phase === 'stage' && this.o.autoStage) || label === 'hud.warm') cls = 'paddle wait';
    } else {
      label = 'hud.shift';
      const can = s.gear < this.o.gears;
      cls = !can || s.finished ? 'paddle wait' : z && s.rpm >= z.perfectLo ? 'paddle hot' : z && s.rpm >= z.goodLo ? 'paddle ready' : 'paddle';
    }
    const key = label + cls;
    if (key !== this.lastPaddle) {
      this.lastPaddle = key;
      const press = this.paddle.classList.contains('press');
      this.paddle.className = press ? `${cls} press` : cls;
      setText(this.paddleTxt, t(label));
    }
  }

  /** rolling start: first the gear, then the gas */
  private rollHint(s: CarState, phase: RacePhase): Key {
    const z = s.zone, low = !!z && s.rpm < z.goodLo;
    this.downBtn.classList.toggle('hot', low && phase !== 'race');
    if (phase === 'race') return 'hint.rollGo';
    if (this.o.input.throttle > 0.1) return 'hint.rollLift';
    return low ? 'hint.rollDown' : z && s.rpm > z.goodHi ? 'hint.rollUp' : 'hint.rollReady';
  }

  private updateHint(s: CarState, phase: RacePhase, waiting: boolean): void {
    let k: Key | null = null;
    let urgent = false;
    const z = s.zone;
    if (this.roll && s.launched) this.downBtn.classList.remove('hot');
    if (this.roll && !s.launched && phase !== 'finish') { k = this.rollHint(s, phase); urgent = phase === 'race'; } else switch (phase) {
      case 'burnout': k = s.tireTemp > 0.9 ? 'hint.burnoutHot' : s.tireTemp >= TIRES_WARM ? 'hint.burnoutOk' : 'hint.burnout'; break;
      case 'stage': k = this.o.autoStage ? 'hint.stage' : 'hint.stageManual'; break;
      case 'countdown':
        if (this.o.input.throttle < 0.03) k = 'hint.countdown';
        else if (z && s.rpm < z.goodLo) k = 'hint.more';
        else if (z && s.rpm > z.goodHi) k = 'hint.less';
        else k = waiting ? 'hint.wait' : 'hint.hold';
        break;
      case 'race':
        if (!s.launched) { k = 'hint.go'; urgent = true; }
        else if (s.finished) k = 'hint.finish';
        else if (s.gear < this.o.gears && z && s.rpm >= z.perfectLo) { k = 'hint.shiftNow'; urgent = true; }
        else if (s.slip > 0.55) k = 'hint.slip';
        else if (this.o.newcomer && s.gear >= 2 && s.nitroLeft > 0.5 && !s.nitroActive && this.o.hasNitro) k = 'hint.nitro';
        else if (this.o.newcomer && s.gear < this.o.gears) k = 'hint.shift';
        break;
      case 'finish': k = 'hint.finish'; break;
    }
    const txt = k ? t(k) : '';
    if (txt !== this.lastHint) {
      this.lastHint = txt;
      this.hintP.textContent = txt;
      this.hintP.classList.toggle('urgent', urgent);
    }
    const noNitro = !this.o.hasNitro || (s.launched && s.nitroLeft <= 0);
    if (this.nitroBtn.disabled !== noNitro) this.nitroBtn.disabled = noNitro;
  }

  private highlight(el: HTMLElement | null): void {
    for (const c of [this.pedal, this.paddle, this.nitroBtn]) c.classList.toggle('coach', c === el);
  }

  private updateCoach(s: CarState): void {
    let step: number;
    if (this.phase === 'burnout' || this.phase === 'stage') step = 1;
    else if (this.phase === 'countdown' || !s.launched) step = 2;
    else if (s.gear < 3 || !this.o.hasNitro) step = 3;
    else step = 4;
    if (step === this.coachStep) return;
    this.coachStep = step;
    setText(this.coachText, t((`tut.${step}`) as Key));
    this.highlight([this.pedal, this.paddle, this.paddle, this.nitroBtn][step - 1]);
  }

  private say(main: string, sub: string, cls: string): void {
    const [b, s] = this.callout.children as unknown as HTMLElement[];
    b.textContent = main;
    s.textContent = sub;
    this.callout.className = `callout ${cls}`;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.callout.getAnimations().forEach(a => a.cancel());
    this.callout.animate([
      { opacity: 0, transform: reduced ? 'none' : 'scale(1.35) skewX(-6deg)' },
      { opacity: 1, transform: 'none', offset: 0.14 },
      { opacity: 1, transform: 'none', offset: 0.78 },
      { opacity: 0, transform: reduced ? 'none' : 'translateY(-10px)' },
    ], { duration: cls === 'bad' && sub ? 1700 : 1100, easing: 'ease-out', fill: 'forwards' });
  }

  event(e: RaceEvent): void {
    if (e.t === 'tree') {
      this.lamps.forEach((l, lane) => {
        if (e.lane !== 'both' && e.lane !== lane) return;
        if (e.light === 'red') { const g = l[5]; g.className = 'r on'; return; }
        l[LIGHTS.indexOf(e.light)]?.classList.add('on');
      });
      if (e.light === 'green' && e.lane !== 1) { this.greenAt = this.time || 0.001; this.o.haptic('medium'); }
      return;
    }
    if (e.t === 'phase') { this.phase = e.phase; return; }
    if (e.t === 'finish' && e.lane === 0) this.el.classList.add('over'); // nothing left to press: free view of the finish
    if (e.t === 'streak') {
      if (e.count >= 2) {
        const sub = this.callout.children[1] as HTMLElement;
        sub.textContent = t('hud.streak', { n: e.count });
      }
      return;
    }
    if (e.t === 'launch' && e.lane === 1 && e.grade === 'foul') { this.say(t('g.foul'), t('hud.theirFoul'), 'good'); return; }
    if (!('lane' in e) || e.lane !== 0) return;
    if (e.t === 'launch') {
      const cls = e.grade === 'perfect' ? 'perfect' : e.grade === 'good' ? 'good' : e.grade === 'foul' ? 'bad' : 'warn';
      if (e.grade === 'foul') this.el.classList.add('foul');
      const what = this.roll && e.grade === 'bog' ? 'gearHigh' : this.roll && e.grade === 'spin' ? 'gearLow' : e.grade;
      this.say(t(`g.${what}` as Key), e.grade === 'foul' ? t('g.foulAgain') : t('hud.react', { s: e.reaction.toFixed(3) }), cls);
      this.greenAt ||= this.time || 0.001;
    } else if (e.t === 'shift') {
      const cls = e.grade === 'perfect' ? 'perfect' : e.grade === 'good' ? 'good' : e.grade === 'limiter' ? 'bad' : 'warn';
      this.say(t(`g.${e.grade}` as Key), '', cls);
    } else if (e.t === 'limiter') {
      this.o.haptic('heavy');
    }
  }
}
