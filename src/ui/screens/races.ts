/** quick race, daily race, time trial and the versus screen before the start */
import { WEATHERS } from '../../core/types';
import type { MissionId, RaceFormat, RaceSetup, TrackId, Weather } from '../../core/types';
import {
  CAR_SPECS, DAILY_REWARDS, MISSIONS, activeHabit, bestOf, carPerf, claimDaily, dailyRace, formatChf, formatEt, missionOffers, openFormats, openTracks, quickRaces, raceCar,
  timeTrialSetup, unlocked, withBet, sellValue,
} from '../../sim';
import { h } from '../dom';
import { icon } from '../icons';
import { t, tr, trackName, type Key } from '../i18n';
import { btn, item, raceLine, raceTime, screen, stepper, todayIso, topbar, turn, type Ctx, type ScreenFactory } from './common';

const carName = (setup: RaceSetup): string => {
  const s = CAR_SPECS[setup.rival!.car.carId];
  return `${s.brand} ${s.model}`;
};
const fmtEt = (v: number | null) => (v === null ? t('c.none') : `${v.toFixed(2)} s`);

/** format, weather and track; nothing chosen = drawn, as it always was */
function pickers(ctx: Ctx, formats: RaceFormat[], open: TrackId[]): HTMLElement {
  const pick = ctx.mem.pick, set = (p: typeof pick) => { ctx.mem.pick = { ...pick, ...p }; ctx.rerender(); };
  const weathers: (Weather | undefined)[] = [undefined, ...WEATHERS], tracks: (TrackId | undefined)[] = [undefined, ...open];
  return h('div', { class: 'pickers' },
    stepper('pick.format', t(`fmt.${pick.format ?? 'quarter'}` as Key), d => set({ format: turn(formats, pick.format ?? 'quarter', d) })),
    stepper('pick.weather', pick.weather ? t(`wx.${pick.weather}` as Key) : t('pick.any'), d => set({ weather: turn(weathers, pick.weather, d) })),
    stepper('pick.track', pick.track ? trackName(pick.track) : t('pick.any'), d => set({ track: turn(tracks, pick.track, d) })));
}

export const quick: ScreenFactory = ctx => {
  const p = ctx.profile();
  ctx.view(ctx.car().visual, 'hero');
  const open = unlocked(p, 'setup'), formats = openFormats(p);
  if ((ctx.mem.pick.format && !formats.includes(ctx.mem.pick.format)) || (ctx.mem.pick.track && !openTracks(p).includes(ctx.mem.pick.track))) ctx.mem.pick = {};
  const offers = quickRaces(p, p.stats.races + 1, open ? ctx.mem.pick : {});
  const i = Math.min(ctx.mem.quick ?? 1, offers.length - 1);
  const offer = offers[i];
  const bet = offer.bets.includes(ctx.mem.bet) ? ctx.mem.bet : 0;
  const s = offer.setup;
  const el = screen('quick',
    topbar(ctx, t('quick.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' }, h('div', { class: 'scroll', 'data-scroll': 'quick' },
      offers.map((o, k) => item({
        name: o.setup.rival!.name, selected: k === i,
        sub: `${carName(o.setup)} · ${raceTime(o.setup.rival!.car, o.setup)} s`,
        end: h('span', { class: 'col end' }, h('span', { class: `tag ${k === 2 ? 'red' : k === 1 ? 'amber' : 'blue'}` }, t(`diff.${o.difficulty}` as Key)), h('b', { class: 'num price' }, formatChf(o.setup.purse))),
        onClick: () => { ctx.mem.quick = k; ctx.rerender(); },
      })),
      open ? pickers(ctx, formats, openTracks(p)) : h('div', { class: 'small dim' }, `${t('st.et')}: ${raceTime(ctx.car(), s)} s (${t('c.you')})`))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'tagline' }, t('c.quote', { s: tr(s.rival!.taunt) })),
        h('div', { class: 'rowx wraps' }, h('span', { class: 'cap' }, `${t('quick.bet')}`),
          offer.bets.map(b => h('button', { class: 'chip', 'aria-pressed': b === bet ? 'true' : 'false', onclick: () => { ctx.mem.bet = b; ctx.rerender(); } },
            b === 0 ? t('quick.nobet') : formatChf(b)))),
        h('div', { class: 'small dim' }, `${trackName(s.track)} · ${raceLine(s)}${open ? ` · ${t('c.you')} ${raceTime(ctx.car(), s)} s` : ''}`)),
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
        h('div', { class: 'cap' }, `${t('daily.race')} · ${trackName(s.track)} · ${raceLine(s)}`),
        h('p', { class: 'tagline' }, `${s.rival!.name} · ${carName(s)} · ${raceTime(s.rival!.car, s)} s`),
        h('div', { class: 'small dim' }, race.done ? t('daily.done') : `${t('career.purse')} ${formatChf(s.purse)}`)),
      btn(t('c.race'), () => ctx.toVersus(s, 'daily'), { cls: 'primary lg', icon: 'flag' })));
  return { el, orbit: true };
};

export const timetrial: ScreenFactory = ctx => {
  const p = ctx.profile();
  const car = ctx.car();
  const spec = CAR_SPECS[car.carId];
  ctx.view(car.visual, 'side');
  const tracks = openTracks(p), sel = tracks.find(x => x === ctx.mem.city) ?? tracks[0];
  // a head start against nobody makes no sense
  const formats = openFormats(p).filter(f => f !== 'handicap'), format = formats.find(f => f === ctx.mem.pick.format) ?? 'quarter';
  const setup = timeTrialSetup(p, sel, 'clear', format);
  const el = screen('timetrial',
    topbar(ctx, t('tt.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      formats.length > 1 ? stepper('pick.format', t(`fmt.${format}` as Key), d => { ctx.mem.pick = { ...ctx.mem.pick, format: turn(formats, format, d) }; ctx.rerender(); }) : h('div', { class: 'cap' }, t('tt.sub')),
      h('div', { class: 'scroll', 'data-scroll': 'tt' }, tracks.map(id => item({
        icon: 'flag', name: trackName(id), selected: id === sel, onClick: () => { ctx.mem.city = id; ctx.rerender(); },
      })))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' }, h('p', { class: 'tagline' }, `${spec.brand} ${spec.model}`),
        h('div', { class: 'rowx wide' },
          h('div', null, h('div', { class: 'cap' }, t('tt.carBest')), h('div', { class: 'num big' }, fmtEt(bestOf(car, format)))),
          h('div', null, h('div', { class: 'cap' }, t('tt.allBest')), h('div', { class: 'num big' }, fmtEt(bestOf(p.stats, format)))))),
      btn(t('c.start'), () => ctx.toVersus(setup, 'timetrial'), { cls: 'primary lg', icon: 'play' })));
  return { el, orbit: true };
};

function side(cls: string, who: string, sub: string, car: string, et: string, hp: number, ...extra: (HTMLElement | null)[]): HTMLElement {
  return h('section', { class: `vs-card ${cls}` },
    h('div', { class: 'cap' }, sub),
    h('div', { class: 'num who' }, who),
    h('div', { class: 'vcar' }, car),
    h('div', { class: 'figs' }, h('span', null, h('b', { class: 'num' }, et), ' s'), h('span', null, h('b', { class: 'num' }, String(hp)), ` ${t('unit.hp')}`)),
    extra);
}

/** three tasks to choose from; whoever ignores the button just starts */
function missionDialog(ctx: Ctx, offers: MissionId[]): void {
  const choose = (id?: MissionId) => { ctx.mem.mission = id; ctx.closeDialog(); ctx.rerender(); };
  ctx.dialog(t('mis.title'), h('div', { class: 'missions' },
    h('p', { class: 'small dim' }, t('mis.help')),
    offers.map(id => h('button', { class: 'item', 'aria-selected': ctx.mem.mission === id ? 'true' : 'false', onclick: () => choose(id) },
      h('span', { class: 'grow' }, h('div', { class: 'nm' }, tr(MISSIONS[id].name)), h('div', { class: 'small dim' }, tr(MISSIONS[id].help))),
      h('b', { class: 'num price' }, `+${Math.round(MISSIONS[id].pay * 100)} %`)))), [{ label: t('mis.none'), run: () => choose() }]);
}

export const versus: ScreenFactory = (ctx: Ctx) => {
  const setup = ctx.mem.setup!, p = ctx.profile();
  const car = raceCar(p, setup) ?? ctx.car();
  const spec = CAR_SPECS[car.carId];
  ctx.view(car.visual, 'hero');
  const rival = setup.rival;
  const stake = setup.pinkSlip ? t('vs.pink') : rival ? t('vs.purse', { cash: formatChf(setup.purse) }) : t('vs.tt');
  const offers = unlocked(p, 'mission') ? missionOffers(p, setup, car) : [];
  const mission = offers.find(id => id === ctx.mem.mission);
  // in a handicap race the head start matters more than the two times
  const head = rival && setup.format === 'handicap' ? formatEt(rival.car, 'quarter', setup.wet) - formatEt(car, 'quarter', setup.wet) : 0;
  const habit = rival?.who && p.met.includes(rival.who) ? activeHabit(rival, setup.wet) : undefined;
  const owned = !!rival && setup.pinkSlip && p.cars.some(c => c.carId === rival.car.carId);
  const info = `info:${setup.format}`;
  const explain = () => ctx.dialog(t(`fmt.${setup.format}` as Key), t(`info.${setup.format}` as Key), [{ label: t('c.ok'), kind: 'primary' }]);
  if (setup.format !== 'quarter' && !p.seen.includes(info)) { ctx.host.markSeen(info); explain(); }
  // the first time outside the cities: what is different there. The rules of an unknown format come first
  const place = `info:${setup.track}`;
  if (setup.track === 'tunnel' || setup.track === 'airfield') {
    if (!p.seen.includes(place) && (setup.format === 'quarter' || p.seen.includes(info))) {
      ctx.host.markSeen(place);
      ctx.dialog(trackName(setup.track), t(`info.${setup.track}`), [{ label: t('c.ok'), kind: 'primary' }]);
    }
  }
  const el = screen('versus',
    h('button', { class: 'btn icon vsback', 'aria-label': t('c.back'), 'data-sfx': 'uiBack', onclick: () => ctx.show(ctx.mem.returnTo) }, icon('back')),
    h('header', { class: 'vs-head' },
      h('div', { class: 'num vs-city' }, trackName(setup.track)),
      setup.format === 'quarter' ? h('div', { class: 'cap' }, raceLine(setup))
        : h('button', { class: 'cap vs-format', onclick: explain }, raceLine(setup), h('i', { 'aria-hidden': 'true' }, '?')),
      h('div', { class: `tag ${setup.pinkSlip ? 'red' : 'amber'}` }, stake + (setup.bet ? ` · ${t('quick.bet')} ${formatChf(setup.bet)}` : '')),
      head ? h('div', { class: 'num vs-lead' }, t(head < 0 ? 'vs.behind' : 'vs.ahead', { s: Math.abs(head).toFixed(2) })) : null),
    side('me', t('c.you'), `${spec.brand}`, spec.model, raceTime(car, setup), carPerf(car).hp),
    rival ? side('them', rival.name, rival.crew, carName(setup), raceTime(rival.car, setup), carPerf(rival.car).hp,
      habit ? h('p', { class: 'habit' }, t(`habit.${habit}` as Key)) : null,
      habit && !owned ? null : h('p', { class: 'taunt' }, owned
        ? t('vs.owned', { cash: formatChf(sellValue(rival.car)) }) : t('c.quote', { s: tr(rival.taunt) }))) : null,
    rival ? h('div', { class: `num vsmark${offers.length ? ' up' : ''}` }, 'VS') : null,
    offers.length ? h('button', { class: 'chip mission', 'aria-pressed': mission ? 'true' : 'false', onclick: () => missionDialog(ctx, offers) },
      icon(mission ? 'check' : 'star', 16), mission ? `${tr(MISSIONS[mission].name)} +${Math.round(MISSIONS[mission].pay * 100)} %` : t('mis.pick')) : null,
    btn(t('vs.go'), () => ctx.startRace(mission ? { ...setup, mission } : setup), { cls: 'primary lg go', icon: 'flag' }));
  return { el, orbit: true };
};
