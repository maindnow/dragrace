/** NEON 402 user interface: HTML/CSS overlay above the WebGL canvas. */
import '@fontsource/barlow/latin-500.css';
import '@fontsource/barlow/latin-600.css';
import '@fontsource/barlow-condensed/latin-600.css';
import '@fontsource/barlow-condensed/latin-700-italic.css';
import '@fontsource/barlow-condensed/latin-800-italic.css';
import '@fontsource/barlow-condensed/latin-700.css';
import './styles/base.css';
import './styles/screens.css';
import './styles/hud.css';
import type { DriverInput, RaceEvent, RaceResult, RaceSetup, RaceSnapshot } from '../core/types';
import { CAR_SPECS, applyUpgrades, forFormat, raceCar, timeTrialSetup } from '../sim';
import type { Screen, UiHost } from './host';
import { h, clamp, type Child } from './dom';
import { icon } from './icons';
import { setLang, t, type Key } from './i18n';
import { RaceInput } from './input';
import { Hud } from './hud';
import type { Ctx, DialogAction, Memory, ScreenFactory, ScreenView } from './screens/common';
import { home, starter, title } from './screens/menu';
import { dealer } from './screens/dealer';
import { upgrades } from './screens/upgrades';
import { finetune } from './screens/finetune';
import { style } from './screens/style';
import { career } from './screens/career';
import { daily, quick, timetrial, versus } from './screens/races';
import { result } from './screens/result';
import { settings } from './screens/settings';
import { cup } from './screens/cup';

export type { UiHost, Screen, ActionResult, ActionError, Haptic } from './host';

const SCREENS: Record<Exclude<Screen, 'race'>, ScreenFactory> = {
  title, starter, home, dealer, upgrades, finetune, style, career, quick, daily, timetrial, versus, result, settings, cup,
};
/** ms */
const TAP_GUARD = 280;
const EMPTY_INPUT: DriverInput = { throttle: 0, shiftUp: false, shiftDown: false, nitro: false, launch: false };

export class UI {
  private el = h('div', { class: 'nui' });
  private layer = h('div');
  private overlay = h('div');
  private toasts = h('div', { class: 'toasts', 'aria-live': 'polite' });
  private loader: HTMLElement | null = null;
  private current: Screen | null = null;
  private view: ScreenView | null = null;
  private hudView: Hud | null = null;
  private input = new RaceInput();
  private paused = false;
  private viewKey = '';
  private zoom = 1;
  private ctx: Ctx;
  private off: (() => void)[] = [];
  /** clicks before this time belong to a double tap on the previous screen or the last purchase */
  private deafUntil = 0;

  constructor(root: HTMLElement, private host: UiHost) {
    this.el.append(this.layer, this.overlay, this.toasts);
    root.append(this.el);
    const mem: Memory = { returnTo: 'home', rival: { reaction: null, sixty: null, eighth: null, quarter: null, trap: null }, pick: {}, bet: 0, pink: false, tutorial: false, pinkSeen: false };
    this.ctx = {
      host, mem,
      profile: () => host.getProfile(),
      car: () => { const p = host.getProfile(); return p.cars[p.active] ?? p.cars[0]; },
      show: s => this.show(s),
      rerender: () => this.rerender(),
      toast: (m, bad) => this.toast(m, bad),
      dialog: (ti, body, actions) => this.dialog(ti, body, actions),
      closeDialog: () => this.overlay.replaceChildren(),
      act: (r, sfx, okMsg) => {
        if (r.ok) { if (r.cost) this.deafUntil = performance.now() + TAP_GUARD; host.sfx(sfx); host.haptic('success'); if (okMsg) this.toast(okMsg); return true; }
        host.sfx('uiDeny'); host.haptic('error'); this.toast(t(`err.${r.error ?? 'invalid'}` as Key), true);
        return false;
      },
      view: (visual, focus) => {
        const key = focus + JSON.stringify(visual);
        if (key === this.viewKey) return;
        this.viewKey = key;
        host.showCar(visual, focus);
      },
      toVersus: (setup, returnTo) => { mem.setup = setup; mem.returnTo = returnTo; mem.mission = undefined; this.show('versus'); },
      startRace: setup => this.startRace(setup),
      startTutorial: () => {
        mem.tutorial = true;
        mem.returnTo = 'home';
        this.startRace(timeTrialSetup(host.getProfile(), 'zurich'));
      },
    };

    const on = <K extends keyof WindowEventMap>(type: K, fn: (e: WindowEventMap[K]) => void) => {
      window.addEventListener(type, fn);
      this.off.push(() => window.removeEventListener(type, fn));
    };
    on('resize', () => this.resize());
    on('keydown', e => this.key(e, true));
    on('keyup', e => this.key(e, false));
    on('blur', () => this.input.reset());
    this.el.addEventListener('click', e => {
      if (e.isTrusted && performance.now() < this.deafUntil) { e.stopPropagation(); e.preventDefault(); }
    }, true);
    this.el.addEventListener('click', e => {
      const b = (e.target as Element).closest('button');
      if (!b || b.hasAttribute('data-silent') || (b as HTMLButtonElement).disabled) return;
      host.sfx(b.getAttribute('data-sfx') === 'uiBack' ? 'uiBack' : 'uiTap');
      host.haptic('light');
    });
    this.el.addEventListener('contextmenu', e => e.preventDefault());
    this.resize();
  }

  /* ───────────── public API ───────────── */

  show(screen: Screen): void {
    this.loader?.remove();
    this.loader = null;
    const prev = this.current;
    if (screen !== 'race') this.deafUntil = performance.now() + TAP_GUARD;
    this.teardown();
    this.current = screen;
    setLang(this.ctx.profile().settings.lang);
    document.documentElement.lang = this.ctx.profile().settings.lang;
    if (screen !== 'style') this.ctx.mem.draft = undefined;
    if (prev === 'race' || screen === 'race') this.viewKey = '';
    if (screen === 'race') this.buildHud();
    else this.build(true);
    this.host.screenChanged(screen);
  }

  loading(progress: number, label: string): void {
    setLang(this.ctx.profile().settings.lang);
    document.documentElement.lang = this.ctx.profile().settings.lang;
    if (!this.loader) {
      this.loader = h('div', { class: 'loader' },
        h('div', { class: 'logo num' }, 'NEON ', h('em', null, '402')),
        h('div', { class: 'loadbar' }, h('i')),
        h('div', { class: 'cap' }));
      this.el.append(this.loader);
    }
    (this.loader.children[1].firstChild as HTMLElement).style.transform = `scaleX(${clamp(progress)})`;
    this.loader.children[2].textContent = `${label || t('load.label')} · ${Math.round(clamp(progress) * 100)} %`;
  }

  /** removes the loading screen without changing the screen below */
  loaded(): void { this.loader?.remove(); this.loader = null; }

  hud(snapshot: RaceSnapshot, dt: number): void {
    if (this.current === 'race' && !this.paused) this.hudView?.update(snapshot, dt);
  }

  raceEvent(e: RaceEvent): void {
    const r = this.ctx.mem.rival;
    if (e.t === 'launch' && e.lane === 1) r.reaction = e.reaction;
    if (e.t === 'split' && e.lane === 1) {
      if (e.mark === '60ft') r.sixty = e.time;
      if (e.mark === '1/8') r.eighth = e.time;
      if (e.mark === '1/4') r.quarter = e.time;
    }
    if (e.t === 'finish' && e.lane === 1) r.trap = e.trap * 3.6;
    this.hudView?.event(e);
  }

  /** fades the race picture to black; restage() brings it back */
  blackout(seconds: number): void { this.hudView?.blackout(seconds); }

  /** the race starts again from the line after a false start */
  restage(): void {
    this.ctx.mem.rival = { reaction: null, sixty: null, eighth: null, quarter: null, trap: null };
    this.input.restage();
    this.hudView?.restage();
  }

  /** the host must have applied the result to the profile before calling this */
  result(res: RaceResult, setup: RaceSetup): void {
    const mem = this.ctx.mem;
    mem.result = { result: res, setup };
    mem.pinkSeen = false;
    if (mem.tutorial) { mem.tutorial = false; this.host.setTutorialDone(); }
    this.show('result');
  }

  toast(msg: string, bad = false): void {
    const el = h('div', { class: bad ? 'toast bad' : 'toast' }, msg);
    this.toasts.append(el);
    while (this.toasts.children.length > 2) this.toasts.firstElementChild!.remove();
    setTimeout(() => el.remove(), 2400);
  }

  readInput(): DriverInput {
    return this.paused ? { ...EMPTY_INPUT } : this.input.read();
  }

  /** Android back button / Escape. Returns false if there is nothing left to go back to. */
  back(): boolean {
    if (this.loader) return true; // a race or the game is still loading
    if (this.overlay.childElementCount) {
      if (this.paused) this.resume();
      else this.overlay.replaceChildren();
      this.host.sfx('uiBack');
      return true;
    }
    if (this.current === 'race') { this.pause(); return true; }
    if (this.view?.back?.()) return true;
    const mem = this.ctx.mem;
    switch (this.current) {
      case null:
      case 'title': return false;
      case 'home': this.dialog(t('set.exit'), null, [{ label: t('c.no') }, { label: t('c.yes'), kind: 'primary', run: () => this.host.exit() }]); break;
      case 'starter': this.show('title'); break;
      case 'versus': this.show(mem.returnTo); break;
      case 'result': this.host.leaveRace(); this.show(mem.returnTo); break;
      default: this.show('home');
    }
    this.host.sfx('uiBack');
    return true;
  }

  /** pause a running race (also call this when the app goes to the background) */
  pause(): void {
    if (this.current !== 'race' || this.paused) return;
    this.paused = true;
    this.input.reset();
    this.host.pauseRace(true);
    const mem = this.ctx.mem;
    // leaving a race with money or cars on the line counts as a defeat, so no free restart
    const stakes = !!mem.setup && (mem.setup.bet > 0 || mem.setup.pinkSlip || mem.setup.mode === 'cup');
    const camLabel = () => t(this.host.getProfile().settings.raceCam === 'low' ? 'pause.camLow' : 'pause.camChase');
    const cam = h('span', null, camLabel());
    this.overlay.replaceChildren(h('div', { class: 'veil' }, h('div', { class: 'dialog pausebox' },
      h('h2', { class: 'title' }, t('pause.title')), h('div', { class: 'ticks' }),
      h('button', { class: 'btn primary lg', onclick: () => this.resume() }, icon('play', 20), t('pause.resume')),
      stakes ? h('p', { class: 'small red' }, t('pause.stakes')) : this.host.raceDecided?.() ? null : h('button', { class: 'btn', onclick: () => { const s = mem.setup; if (!s) return; this.closePause(); this.host.leaveRace(); this.startRace(s); } }, icon('retry', 20), t('pause.restart')),
      h('button', { class: 'btn cambtn', onclick: () => { this.host.updateSettings({ raceCam: this.host.getProfile().settings.raceCam === 'low' ? 'chase' : 'low' }); cam.textContent = camLabel(); } }, icon('camera', 20), cam),
      h('button', { class: 'btn danger', onclick: () => {
        this.closePause();
        if (mem.tutorial) { mem.tutorial = false; this.host.setTutorialDone(); }
        this.host.leaveRace();
        this.show(mem.returnTo);
      } }, icon('close', 20), t('pause.quit')))));
  }

  destroy(): void {
    this.teardown();
    for (const f of this.off) f();
    this.el.remove();
  }

  /* ───────────── internals ───────────── */

  private closePause(): void {
    this.paused = false;
    this.overlay.replaceChildren();
  }

  private resume(): void {
    this.closePause();
    this.host.pauseRace(false);
  }

  private startRace(setup: RaceSetup): void {
    const mem = this.ctx.mem;
    mem.setup = setup;
    this.input.reset();
    this.host.startRace(setup);
  }

  private teardown(): void {
    this.paused = false;
    this.overlay.replaceChildren();
    this.view?.destroy?.();
    this.view = null;
    this.hudView?.destroy();
    this.hudView = null;
    this.layer.replaceChildren();
    this.input.reset();
  }

  private buildHud(): void {
    const mem = this.ctx.mem;
    const p = this.ctx.profile();
    const setup = this.host.raceSetup();
    if (setup) mem.setup = setup;
    const format = setup?.format ?? 'quarter';
    const car = (setup && raceCar(p, setup)) ?? this.ctx.car();
    const eff = forFormat(applyUpgrades(CAR_SPECS[car.carId], car.upgrades, car.tune), format);
    // here, not in startRace(): the shell may start a race without going through the UI
    mem.rival = { reaction: null, sixty: null, eighth: null, quarter: null, trap: null };
    this.hudView = new Hud({
      input: this.input,
      redline: eff.engine.redline,
      limiter: eff.engine.limiter,
      gears: eff.gears.length,
      hasNitro: car.upgrades.nitro > 0,
      format,
      mission: setup?.mission,
      newcomer: p.stats.races < 6 || mem.tutorial,
      autoStage: p.settings.autoStage,
      tutorial: mem.tutorial,
      scale: () => this.zoom,
      showFps: () => {
        const s = this.ctx.profile().settings;
        const st = s.showFps ? this.host.stats?.() : undefined;
        return st ? `${Math.round(st.fps)} FPS · max ${Math.round(st.slowest ?? 0)} ms · ${st.quality}` : null;
      },
      haptic: k => this.host.haptic(k),
      onPause: () => this.pause(),
      onTutorialSkip: () => { mem.tutorial = false; this.host.setTutorialDone(); },
    });
    this.layer.append(this.hudView.el);
    this.hudView.measure();
    this.host.viewInsets?.(0, 0);
  }

  private build(animate: boolean): void {
    const s = this.current;
    if (!s || s === 'race') return;
    const v = SCREENS[s](this.ctx);
    this.view = v;
    if (animate) v.el.classList.add('enter');
    if (v.orbit) v.el.prepend(this.orbitLayer());
    this.layer.append(v.el);
    const left = v.el.querySelector<HTMLElement>('.panel-left');
    const strip = v.el.querySelector<HTMLElement>('.strip');
    this.host.viewInsets?.((left?.offsetWidth ?? 0) * this.zoom, (strip?.offsetHeight ?? 0) * this.zoom);
  }

  private rerender(): void {
    if (!this.view || this.current === 'race') return;
    const scrolls = new Map<string, number>();
    this.layer.querySelectorAll<HTMLElement>('[data-scroll]').forEach(e => scrolls.set(e.dataset.scroll!, e.scrollTop));
    this.view.destroy?.();
    this.layer.replaceChildren();
    this.build(false);
    this.layer.querySelectorAll<HTMLElement>('[data-scroll]').forEach(e => { e.scrollTop = scrolls.get(e.dataset.scroll!) ?? 0; });
  }

  private dialog(titleText: string, body: Child, actions: DialogAction[]): void {
    this.overlay.replaceChildren(h('div', { class: 'veil', role: 'dialog', 'aria-modal': 'true' }, h('div', { class: 'dialog' },
      h('h2', { class: 'title' }, titleText), h('div', { class: 'ticks' }),
      typeof body === 'string' ? h('p', null, body) : body,
      h('div', { class: 'rowx' }, actions.map(a => h('button', {
        class: `btn ${a.kind ?? ''}`, onclick: () => { this.overlay.replaceChildren(); a.run?.(); },
      }, a.label))))));
  }

  private orbitLayer(): HTMLElement {
    const el = h('div', { class: 'orbit' });
    const pts = new Map<number, [number, number]>();
    const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    el.addEventListener('pointerdown', e => {
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      try { el.setPointerCapture(e.pointerId); } catch { /* synthetic events */ }
    });
    el.addEventListener('pointermove', e => {
      const p = pts.get(e.pointerId);
      if (!p) return;
      const before = pts.size === 2 ? dist() : 0;
      const dx = e.clientX - p[0], dy = e.clientY - p[1];
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 2) this.host.orbit(0, 0, dist() - before);
      else if (pts.size === 1) this.host.orbit(dx, dy, 0);
    });
    const end = (e: PointerEvent) => { pts.delete(e.pointerId); };
    el.addEventListener('pointerup', end);
    el.addEventListener('pointercancel', end);
    el.addEventListener('wheel', e => this.host.orbit(0, 0, -e.deltaY * 0.5), { passive: true });
    return el;
  }

  /** phones use 1:1 CSS px; larger windows are scaled up so the layout keeps its proportions */
  private resize(): void {
    this.zoom = clamp(Math.min(window.innerWidth / 952, window.innerHeight / 427), 1, 1.6);
    this.el.style.zoom = String(this.zoom);
    this.hudView?.measure();
  }

  private key(e: KeyboardEvent, down: boolean): void {
    if (e.key === 'Escape') { if (down && !e.repeat) this.back(); return; }
    if (this.current !== 'race' || this.paused) return;
    const inp = this.input;
    const code = e.code;
    if (code === 'Space' || code === 'ArrowUp') inp.keyGas = down;
    else if (code === 'KeyN') inp.nitroKey = down;
    else if (down && !e.repeat) {
      if (code === 'Enter') inp.launch();
      else if (code === 'ShiftLeft' || code === 'ShiftRight' || code === 'ArrowRight') inp.shiftUp();
      else if (code === 'ArrowLeft') inp.shiftDown();
      else return;
    } else return;
    e.preventDefault();
  }
}
