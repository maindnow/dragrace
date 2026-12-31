import type { CarPerf, FineTune } from '../../core/types';
import { CAR_SPECS, TUNE_LIMITS, applyUpgrades, autoTune, carPerf, defaultTune, timeTrialSetup } from '../../sim';
import { h, setText } from '../dom';
import { t } from '../i18n';
import { btn, screen, topbar, type ScreenFactory } from './common';

export const finetune: ScreenFactory = ctx => {
  const car = ctx.car();
  const spec = CAR_SPECS[car.carId];
  ctx.view(car.visual, 'side');
  const tune: FineTune = { ...car.tune, gears: [...car.tune.gears] };
  const base = carPerf(car);
  // the gearbox is matched to the build, so ratios are shown as the car really has them
  const built = applyUpgrades(spec, car.upgrades, defaultTune(car.carId));

  const canvas = h('canvas', { class: 'dyno', role: 'img', 'aria-label': t('ft.dyno') });
  const et = h('b'), trap = h('b'), hp = h('b'), delta = h('span', { class: 'delta' });
  let raf = 0;

  const refresh = () => {
    raf = 0;
    const perf = carPerf({ carId: car.carId, upgrades: car.upgrades, tune });
    setText(et, perf.et.toFixed(2));
    setText(trap, String(Math.round(perf.trapKmh)));
    setText(hp, String(perf.hp));
    const d = perf.et - base.et;
    setText(delta, Math.abs(d) < 0.005 ? '' : `${d > 0 ? '+' : '−'}${Math.abs(d).toFixed(2)}`);
    delta.className = `delta ${d < 0 ? 'up-good' : 'up-bad'}`;
    drawDyno(canvas, perf, base, spec.engine.redline);
  };
  const schedule = () => { raf ||= requestAnimationFrame(refresh); };
  const commit = () => { ctx.act(ctx.host.setTune(ctx.profile().active, { ...tune, gears: [...tune.gears] }), 'wrench'); };

  const slider = (label: string, limits: readonly [number, number], value: number, step: number, fmt: (v: number) => string, set: (v: number) => void, disabled = false) => {
    const out = h('b', null, disabled ? '—' : fmt(value));
    const input = h('input', { type: 'range', min: limits[0], max: limits[1], step, 'aria-label': label, disabled });
    input.value = String(value);
    input.addEventListener('input', () => { const v = Number(input.value); set(v); setText(out, fmt(v)); schedule(); });
    input.addEventListener('change', commit);
    return h('label', { class: 'slider' }, h('span', { class: 'lab' }, h('span', null, label), out), input);
  };

  const turbo = spec.engine.turbo || car.upgrades.turbo > 0;
  const nitro = car.upgrades.nitro > 0;
  const percent = (v: number) => `${Math.round(v * 100)} %`;
  const help = (s: string) => h('p', { class: 'small dim' }, s);

  const load = (next: FineTune) => {
    if (ctx.act(ctx.host.setTune(ctx.profile().active, next), 'wrench', t('ft.saved'))) ctx.rerender();
  };

  const el = screen('finetune',
    topbar(ctx, t('ft.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'scroll', 'data-scroll': 'ft' },
        h('p', { class: 'small dim' }, t('ft.intro')),
        slider(t('ft.final'), TUNE_LIMITS.finalDrive, tune.finalDrive, 0.01, v => (built.finalDrive * v).toFixed(2), v => { tune.finalDrive = v; }),
        help(t('ft.final.help')),
        slider(t('ft.pressure'), TUNE_LIMITS.tirePressure, tune.tirePressure, 0.05, v => `${v.toFixed(2)} bar`, v => { tune.tirePressure = v; }),
        help(t('ft.pressure.help')),
        slider(t('ft.boost'), TUNE_LIMITS.boost, tune.boost, 0.01, percent, v => { tune.boost = v; }, !turbo),
        help(turbo ? t('ft.boost.help') : t('ft.noBoost')),
        slider(t('ft.shot'), TUNE_LIMITS.nitroShot, tune.nitroShot, 0.01, percent, v => { tune.nitroShot = v; }, !nitro),
        help(nitro ? t('ft.shot.help') : t('ft.noNitro')),
        help(t('ft.gears.help')),
        spec.gears.map((g, i) => slider(t('ft.gear', { n: i + 1 }), TUNE_LIMITS.gears, tune.gears[i] ?? 1, 0.01, v => (g * v).toFixed(2), v => { tune.gears[i] = v; })))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow dynobox' }, h('div', { class: 'cap' }, t('ft.dyno'), h('span', { class: 'legend' }, h('i', { class: 'l-hp' }), t('unit.hp'), h('i', { class: 'l-nm' }), 'Nm')), canvas),
      h('div', { class: 'col est' },
        h('div', { class: 'cap' }, t('ft.est')),
        h('div', { class: 'big num' }, et, h('small', null, ' s'), delta),
        h('div', { class: 'num mid' }, trap, h('small', null, ' km/h')),
        h('div', { class: 'num mid' }, hp, h('small', null, ` ${t('unit.hp')}`))),
      h('div', { class: 'col actions' },
        btn(t('ft.auto'), () => load(autoTune(car)), { cls: 'primary', icon: 'bolt' }),
        btn(t('ft.test'), () => { ctx.mem.returnTo = 'finetune'; ctx.startRace(timeTrialSetup(ctx.profile(), 'zurich')); }, { icon: 'play' }),
        btn(t('ft.reset'), () => load(defaultTune(car.carId)), { cls: 'sm', icon: 'retry' }))));

  // canvas needs its layout size first
  raf = requestAnimationFrame(refresh);
  return { el, orbit: true, destroy: () => cancelAnimationFrame(raf) };
};

/** torque + power over rpm; the faint lines are the state when the screen was opened */
function drawDyno(canvas: HTMLCanvasElement, perf: CarPerf, base: CarPerf, redline: number): void {
  const w = canvas.clientWidth, hgt = canvas.clientHeight;
  if (!w || !hgt) return;
  const k = Math.min(3, window.devicePixelRatio || 1);
  if (canvas.width !== Math.round(w * k)) { canvas.width = Math.round(w * k); canvas.height = Math.round(hgt * k); }
  const c = canvas.getContext('2d')!;
  c.setTransform(k, 0, 0, k, 0, 0);
  c.clearRect(0, 0, w, hgt);
  const all = [...perf.curve, ...base.curve];
  const x0 = perf.curve[0].rpm, x1 = Math.max(...all.map(p => p.rpm));
  const top = Math.ceil(Math.max(...all.map(p => Math.max(p.hp, p.nm))) / 100) * 100;
  const L = 34, B = 17;
  const X = (r: number) => L + ((r - x0) / (x1 - x0)) * (w - L - 4);
  const Y = (v: number) => hgt - B - (v / top) * (hgt - B - 6);
  c.font = "600 12px 'Barlow Condensed', sans-serif";
  c.fillStyle = '#93A3BA'; c.strokeStyle = 'rgba(220,235,255,.12)'; c.lineWidth = 1;
  c.textAlign = 'right'; c.textBaseline = 'middle';
  const stepV = top > 500 ? 200 : 100;
  for (let v = 0; v <= top; v += stepV) { c.beginPath(); c.moveTo(L, Y(v) + 0.5); c.lineTo(w, Y(v) + 0.5); c.stroke(); c.fillText(String(v), L - 5, Y(v)); }
  c.textAlign = 'center'; c.textBaseline = 'alphabetic';
  for (let r = Math.ceil(x0 / 1000) * 1000; r <= x1; r += 1000) { c.fillText(`${r / 1000}k`, X(r), hgt - 3); }
  if (redline < x1) { c.fillStyle = 'rgba(255,59,48,.22)'; c.fillRect(X(redline), 6, w - 4 - X(redline), hgt - B - 6); }
  const line = (pts: CarPerf['curve'], key: 'hp' | 'nm', color: string, width: number) => {
    c.beginPath();
    pts.forEach((p, i) => (i ? c.lineTo(X(p.rpm), Y(p[key])) : c.moveTo(X(p.rpm), Y(p[key]))));
    c.strokeStyle = color; c.lineWidth = width; c.lineJoin = 'round'; c.stroke();
  };
  line(base.curve, 'nm', 'rgba(79,179,255,.35)', 1);
  line(base.curve, 'hp', 'rgba(255,176,46,.35)', 1);
  line(perf.curve, 'nm', '#4FB3FF', 2);
  line(perf.curve, 'hp', '#FFB02E', 2.5);
}
