import { CAR_SPECS, STARTER_CARS, carPerf, careerUnlocked, cupOpen, defaultVisual, formatChf, isOneOff, makeOwnedCar, nextCareerRace, stepReady, unlocked, workshopCar } from '../../sim';
import type { CarId } from '../../core/types';
import { h } from '../dom';
import { icon } from '../icons';
import { inTrack, t, tr, trackName, type Key } from '../i18n';
import { btn, item, screen, specStats, todayIso, wallet, type Ctx, type ScreenFactory } from './common';

const logo = (cls: string) => h('div', { class: `logo num ${cls}` }, 'NEON ', h('em', null, '402'));

export const title: ScreenFactory = ctx => {
  const p = ctx.profile();
  ctx.view(p.cars.length ? ctx.car().visual : defaultVisual('akatombo'), 'title');
  const go = () => {
    ctx.host.unlockAudio();
    ctx.show(ctx.profile().cars.length ? 'home' : 'starter');
  };
  const el = screen('title-screen',
    h('button', { class: 'tapzone', onclick: go },
      h('span', { class: 'brand' }, logo('xl'), h('span', { class: 'cap sub' }, t('app.sub')), h('span', { class: 'ticks' })),
      h('span', { class: 'tap num' }, t('title.tap')),
      h('span', { class: 'small dim legal' }, t('title.legal'))));
  return { el };
};

export const starter: ScreenFactory = ctx => {
  const sel = (ctx.mem.starter as CarId | undefined) ?? STARTER_CARS[0];
  const spec = CAR_SPECS[sel];
  ctx.view(defaultVisual(sel), 'hero');
  const take = () => {
    if (!ctx.act(ctx.host.buyCar(sel), 'uiBuy')) return;
    ctx.show('home');
    offerTutorial(ctx);
  };
  const el = screen('starter',
    h('header', { class: 'topbar' },
      h('button', { class: 'btn icon', 'aria-label': t('c.back'), 'data-sfx': 'uiBack', onclick: () => ctx.show('title') }, icon('back')),
      h('h1', { class: 'title' }, t('starter.title')), wallet(ctx)),
    h('aside', { class: 'panel-left' },
      STARTER_CARS.map(id => {
        const s = CAR_SPECS[id];
        return h('div', { class: 'col' }, h('div', { class: 'cap' }, t(`scene.${s.scene}` as Key)),
          item({ name: `${s.brand} ${s.model}`, sub: `${s.year} · ${s.engine.label}`, end: h('b', { class: 'num price' }, formatChf(s.price)), selected: id === sel,
            onClick: () => { ctx.mem.starter = id; ctx.rerender(); } }));
      }),
      h('p', { class: 'small dim' }, t('starter.hint'))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' }, h('p', { class: 'tagline' }, tr(spec.tagline)), specStats(spec, carPerf(makeOwnedCar(sel)))),
      btn(t('starter.take'), take, { cls: 'primary lg wrap' })));
  return { el, orbit: true };
};

function offerTutorial(ctx: Ctx): void {
  if (ctx.profile().tutorialDone) return;
  ctx.dialog(t('tut.ask'), t('tut.askText'), [
    { label: t('tut.skip'), run: () => ctx.host.setTutorialDone() },
    { label: t('tut.yes'), kind: 'primary', run: () => ctx.startTutorial() },
  ]);
}

export const home: ScreenFactory = ctx => {
  const p = ctx.profile();
  const car = ctx.car();
  const spec = CAR_SPECS[car.carId];
  const perf = carPerf(car);
  ctx.view(car.visual, 'hero');
  const next = nextCareerRace(p);
  const hasNext = !!next && careerUnlocked(p, next.id);
  const bonus = p.daily.lastClaim !== todayIso();
  const menu = (ic: string, label: Key, go: () => void, sub?: string, cls = '') =>
    h('button', { class: `btn menu ${cls}`, onclick: go }, icon(ic, 24), h('span', { class: 'col' }, h('span', null, t(label)), sub ? h('small', null, sub) : null));
  // a wreck in the workshop gets no parts and no paint before it is finished
  const wreck = workshopCar(car);
  const go = (to: 'upgrades' | 'finetune' | 'style' | 'dealer') => {
    if (wreck && (to === 'upgrades' || to === 'style')) { ctx.toast(t('err.restore')); ctx.mem.dealerTab = 'barn'; ctx.mem.barnCar = undefined; to = 'dealer'; }
    ctx.show(to);
  };
  const barn = !!p.barn || p.cars.some(c => workshopCar(c) && stepReady(p, c));
  const tile = (ic: string, label: Key, screenName: 'upgrades' | 'finetune' | 'style' | 'dealer', dot = false) =>
    h('button', { class: 'btn tile', onclick: () => { if (dot) { ctx.mem.dealerTab = 'barn'; ctx.mem.barnCar = undefined; } go(screenName); } }, icon(ic, 26), h('span', null, t(label)), dot ? h('span', { class: 'dot', 'aria-label': t('barn.find') }) : null);
  const cup = unlocked(p, 'cup'), fresh = cup && !p.seen.includes('info:cup');
  const daily = (cls = '') => menu('calendar', 'home.daily', () => ctx.show('daily'), bonus ? t('home.bonusReady') : undefined, `${cls}${bonus ? ' hasbonus' : ''}`);
  const trial = (cls = '') => menu('clock', 'home.tt', () => ctx.show('timetrial'), undefined, cls);
  const cycle = (d: number) => {
    const n = p.cars.length;
    if (ctx.act(ctx.host.selectCar((p.active + d + n) % n), 'uiTap')) ctx.rerender();
  };
  const el = screen('home',
    h('header', { class: 'topbar' }, logo('sm'), h('span', { class: 'grow' }), wallet(ctx),
      h('button', { class: 'btn icon', 'aria-label': t('home.settings'), onclick: () => ctx.show('settings') }, icon('gear', 24))),
    h('nav', { class: 'mainmenu' },
      menu('map', 'home.career', () => ctx.show('career'), [hasNext ? t('home.next', { city: trackName(next.track), in: inTrack(next.track) }) : t('home.allDone'), p.challenges.length ? t(p.challenges.length > 1 ? 'home.dares' : 'home.dare', { n: p.challenges.length }) : ''].filter(Boolean).join(' · '), 'primary'),
      menu('flag', 'home.quick', () => ctx.show('quick')),
      ...(cup ? [
        menu('star', 'cup.title', () => ctx.show('cup'), cupOpen(p) ? t('cup.go', { round: t(`cup.r${p.cup!.round}` as Key) }) : fresh ? t('new.tag') : undefined, fresh || cupOpen(p) ? 'hasbonus' : ''),
        h('div', { class: 'half' }, daily(), trial())]
        : [daily(), trial()])),
    h('section', { class: 'nameplate' },
      p.cars.length > 1 ? h('button', { class: 'btn icon', 'aria-label': t('home.prevCar'), onclick: () => cycle(-1) }, icon('back', 20)) : null,
      h('div', { class: 'col' },
        h('div', { class: 'cap' }, `${spec.brand} · ${spec.year}`, isOneOff(car) ? h('span', { class: 'tag amber oneoff' }, t('barn.one')) : null),
        h('div', { class: 'num model' }, spec.model),
        h('div', { class: 'figs' }, h('span', null, h('b', { class: 'num' }, String(perf.hp)), ` ${t('unit.hp')}`),
          h('span', null, h('b', { class: 'num' }, String(perf.massKg)), ' kg'),
          h('span', null, h('b', { class: 'num amber' }, perf.et.toFixed(2)), ' s / 402 m'))),
      p.cars.length > 1 ? h('button', { class: 'btn icon', 'aria-label': t('home.nextCar'), onclick: () => cycle(1) }, icon('next', 20)) : null),
    h('nav', { class: 'workshop' },
      tile('turbo', 'home.upgrades', 'upgrades'), tile('sliders', 'home.finetune', 'finetune'),
      tile('spray', 'home.style', 'style'), tile('dealer', 'home.dealer', 'dealer', barn)));
  return { el, orbit: true };
};
