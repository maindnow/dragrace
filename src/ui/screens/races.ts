/** quick race, daily race, time trial and the versus screen before the start */
import { TRACK_IDS } from '../../core/types';
import type { RaceSetup, TrackId } from '../../core/types';
import { CAR_SPECS, DAILY_REWARDS, carPerf, claimDaily, dailyRace, formatChf, quickRaces, timeTrialSetup, wetEt, withBet, sellValue } from '../../sim';
import { h } from '../dom';
import { icon } from '../icons';
import { t, tr, type Key } from '../i18n';
import { btn, item, screen, todayIso, topbar, type Ctx, type ScreenFactory } from './common';

const carName = (setup: RaceSetup): string => {
  const s = CAR_SPECS[setup.rival!.car.carId];
  return `${s.brand} ${s.model}`;
};
const city = (id: TrackId) => t(`city.${id}` as Key);
const fmtEt = (v: number | null) => (v === null ? t('c.none') : `${v.toFixed(2)} s`);

export const quick: ScreenFactory = ctx => {
  const p = ctx.profile();
  ctx.view(ctx.car().visual, 'hero');
  const offers = quickRaces(p, p.stats.races + 1);
  const i = Math.min(ctx.mem.quick ?? 1, offers.length - 1);
  const offer = offers[i];
  const bet = offer.bets.includes(ctx.mem.bet) ? ctx.mem.bet : 0;
  const s = offer.setup;
  const el = screen('quick',
    topbar(ctx, t('quick.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      offers.map((o, k) => item({
        name: o.setup.rival!.name, selected: k === i,
        sub: `${carName(o.setup)} · ${(o.setup.wet ? wetEt(o.setup.rival!.car) : o.rivalEt).toFixed(2)} s`,
        end: h('span', { class: 'col end' }, h('span', { class: `tag ${k === 2 ? 'red' : k === 1 ? 'amber' : 'blue'}` }, t(`diff.${o.difficulty}` as Key)), h('b', { class: 'num price' }, formatChf(o.setup.purse))),
        onClick: () => { ctx.mem.quick = k; ctx.rerender(); },
      })),
      h('div', { class: 'small dim' }, `${t('st.et')}: ${(s.wet ? wetEt(ctx.car()) : carPerf(ctx.car()).et).toFixed(2)} s (${t('c.you')})`)),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'tagline' }, t('c.quote', { s: tr(s.rival!.taunt) })),
        h('div', { class: 'rowx wraps' }, h('span', { class: 'cap' }, `${t('quick.bet')}`),
          offer.bets.map(b => h('button', { class: 'chip', 'aria-pressed': b === bet ? 'true' : 'false', onclick: () => { ctx.mem.bet = b; ctx.rerender(); } },
            b === 0 ? t('quick.nobet') : formatChf(b)))),
        h('div', { class: 'small dim' }, `${city(s.track)} · ${s.wet ? t('c.wet') : t('c.dry')}`)),
      btn(t('c.race'), () => ctx.toVersus(withBet(s, bet, p.cash), 'quick'), { cls: 'primary lg', icon: 'flag' })));
  return { el, orbit: true };
};

export const daily: ScreenFactory = ctx => {
  const p = ctx.profile();
  ctx.view(ctx.car().visual, 'hero');
  const date = todayIso();
  // pure preview of what claiming would give today
  const preview = claimDaily(p, date);
  const day = preview.claimed ? preview.streak : p.daily.streak;
  const race = dailyRace(p, date);
  const s = race.setup;
  const claim = () => {
    const r = ctx.host.claimDaily(date);
    if (r.claimed) { ctx.host.sfx('cash'); ctx.host.haptic('success'); ctx.toast(t('daily.got', { cash: formatChf(r.reward) })); ctx.rerender(); }
  };
  const el = screen('daily',
    topbar(ctx, t('daily.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'cap' }, t('daily.bonus')),
      h('div', { class: 'week' }, DAILY_REWARDS.map((reward, k) => {
        const n = k + 1;
        const got = n < day || (n === day && !preview.claimed);
        return h('div', { class: `day${got ? ' got' : ''}${n === day && preview.claimed ? ' today' : ''}` },
          h('span', { class: 'cap' }, t('daily.day', { n })), h('b', { class: 'num' }, formatChf(reward).replace('CHF ', '')), got ? icon('check', 14) : null);
      })),
      preview.claimed ? btn(t('daily.claim'), claim, { cls: 'primary', icon: 'cash' }) : h('p', { class: 'small dim' }, t('daily.claimed'))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('div', { class: 'cap' }, `${t('daily.race')} · ${city(s.track)} · ${s.wet ? t('c.wet') : t('c.dry')}`),
        h('p', { class: 'tagline' }, `${s.rival!.name} · ${carName(s)} · ${(s.wet ? wetEt(s.rival!.car) : carPerf(s.rival!.car).et).toFixed(2)} s`),
        h('div', { class: 'small dim' }, race.done ? t('daily.done') : `${t('career.purse')} ${formatChf(s.purse)}`)),
      btn(t('c.race'), () => ctx.toVersus(s, 'daily'), { cls: 'primary lg', icon: 'flag' })));
  return { el, orbit: true };
};

export const timetrial: ScreenFactory = ctx => {
  const p = ctx.profile();
  const car = ctx.car();
  const spec = CAR_SPECS[car.carId];
  ctx.view(car.visual, 'side');
  const sel = TRACK_IDS.find(x => x === ctx.mem.city) ?? 'zurich';
  const setup = timeTrialSetup(p, sel);
  const el = screen('timetrial',
    topbar(ctx, t('tt.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'cap' }, t('tt.sub')),
      h('div', { class: 'scroll', 'data-scroll': 'tt' }, TRACK_IDS.map(id => item({
        icon: 'flag', name: city(id), selected: id === sel, onClick: () => { ctx.mem.city = id; ctx.rerender(); },
      })))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' }, h('p', { class: 'tagline' }, `${spec.brand} ${spec.model}`),
        h('div', { class: 'rowx wide' },
          h('div', null, h('div', { class: 'cap' }, t('tt.carBest')), h('div', { class: 'num big' }, fmtEt(car.bestEt))),
          h('div', null, h('div', { class: 'cap' }, t('tt.allBest')), h('div', { class: 'num big' }, fmtEt(p.stats.bestEt))))),
      btn(t('c.start'), () => ctx.toVersus(setup, 'timetrial'), { cls: 'primary lg', icon: 'play' })));
  return { el, orbit: true };
};

function side(cls: string, who: string, sub: string, car: string, et: number, hp: number, extra?: HTMLElement): HTMLElement {
  return h('section', { class: `vs-card ${cls}` },
    h('div', { class: 'cap' }, sub),
    h('div', { class: 'num who' }, who),
    h('div', { class: 'vcar' }, car),
    h('div', { class: 'figs' }, h('span', null, h('b', { class: 'num' }, et.toFixed(2)), ' s'), h('span', null, h('b', { class: 'num' }, String(hp)), ` ${t('unit.hp')}`)),
    extra);
}

export const versus: ScreenFactory = (ctx: Ctx) => {
  const setup = ctx.mem.setup!;
  const car = ctx.car();
  const spec = CAR_SPECS[car.carId];
  const perf = carPerf(car);
  ctx.view(car.visual, 'hero');
  const rival = setup.rival;
  const rp = rival ? carPerf(rival.car) : null;
  const stake = setup.pinkSlip ? t('vs.pink') : rival ? t('vs.purse', { cash: formatChf(setup.purse) }) : t('vs.tt');
  const el = screen('versus',
    h('button', { class: 'btn icon vsback', 'aria-label': t('c.back'), 'data-sfx': 'uiBack', onclick: () => ctx.show(ctx.mem.returnTo) }, icon('back')),
    h('header', { class: 'vs-head' },
      h('div', { class: 'num vs-city' }, city(setup.track)),
      h('div', { class: 'cap' }, [t('vs.distance'), setup.wet ? t('c.wet') : t('c.dry')].join(' · ')),
      h('div', { class: `tag ${setup.pinkSlip ? 'red' : 'amber'}` }, stake + (setup.bet ? ` · ${t('quick.bet')} ${formatChf(setup.bet)}` : ''))),
    side('me', t('c.you'), `${spec.brand}`, spec.model, setup.wet ? wetEt(car) : perf.et, perf.hp),
    rival && rp ? side('them', rival.name, rival.crew, `${CAR_SPECS[rival.car.carId].brand} ${CAR_SPECS[rival.car.carId].model}`, setup.wet ? wetEt(rival.car) : rp.et, rp.hp,
      h('p', { class: 'taunt' }, setup.pinkSlip && ctx.profile().cars.some(c => c.carId === rival.car.carId)
        ? t('vs.owned', { cash: formatChf(sellValue(rival.car)) }) : t('c.quote', { s: tr(rival.taunt) }))) : null,
    rival ? h('div', { class: 'num vsmark' }, 'VS') : null,
    btn(t('vs.go'), () => ctx.startRace(setup), { cls: 'primary lg go', icon: 'flag' }));
  return { el, orbit: true };
};
