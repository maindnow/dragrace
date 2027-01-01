/** time slip, bonuses counted up, and the pink slip when a car was won */
import type { RaceResult, RaceSetup } from '../../core/types';
import { CAR_SPECS, MISSIONS, UNLOCKS, careerRaces, formatChf, metres, raceCar } from '../../sim';
import { h, setText } from '../dom';
import { icon } from '../icons';
import { inTrack, t, tr, trackName, type Key } from '../i18n';
import { btn, raceLine, screen, todayIso, wallet, type Ctx, type ScreenFactory } from './common';

const num = (v: number | null, digits: number, min = 0.001) => (v === null || !Number.isFinite(v) || Math.abs(v) < min ? '–' : v.toFixed(digits));

function slip(ctx: Ctx, r: RaceResult, setup: RaceSetup): HTMLElement {
  const rv = ctx.mem.rival;
  const two = !!setup.rival;
  const f = setup.format, final: Key = f === 'sprint' ? 'res.eighth' : f === 'kilometre' ? 'res.kilometre' : 'res.quarter';
  const row = (label: Key, mine: string, theirs: string) => h('tr', label === final ? { class: 'main' } : null, h('th', { scope: 'row' }, t(label)), h('td', null, mine), two ? h('td', null, theirs) : null);
  const d = new Date();
  return h('article', { class: 'slip' },
    h('header', null, h('b', { class: 'num' }, 'NEON 402'), h('span', null, t('res.slip'))),
    h('div', { class: 'meta' }, `${trackName(setup.track)} · ${todayIso().split('-').reverse().join('.')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`),
    f === 'quarter' ? null : h('div', { class: 'meta kind' }, raceLine(setup)),
    h('table', null,
      h('thead', null, h('tr', null, h('td'), h('th', null, t('c.you')), two ? h('th', null, t('res.rival')) : null)),
      h('tbody', null,
        row('res.reaction', num(r.reaction, 3, 0), num(rv.reaction, 3, 0)),
        f === 'roll' ? null : row('res.60', num(r.sixtyFt, 3), num(rv.sixty, 3)),
        f === 'sprint' ? null : row('res.eighth', num(r.eighth, 3), num(rv.eighth, 3)),
        f === 'kilometre' ? row('res.quarter', num(r.quarter, 3), num(rv.quarter, 3)) : null,
        row(final, num(r.et, 3), num(r.rivalEt, 3)),
        row('res.trap', num(r.trapKmh, 1), rv.trap === null ? '' : num(rv.trap, 1)))),
    h('div', { class: 'meta' }, `${t('res.shifts')}: ${r.perfectShifts}/${r.shifts}`));
}

export const result: ScreenFactory = ctx => {
  const { result: r, setup } = ctx.mem.result!;
  const car = raceCar(ctx.profile(), setup) ?? null;
  if (car) ctx.view(car.visual, 'hero');
  const solo = !setup.rival, two = !solo;
  const head: Key = r.foul ? 'res.foul' : solo ? 'res.run' : r.win ? 'res.win' : 'res.lose';
  const good = !r.foul && (r.win || solo);
  const timers: number[] = [];
  let raf = 0;

  // bonuses: rows appear one by one, then the total counts up
  const rows = r.bonuses.map((b, i) => h('li', { style: `animation-delay:${200 + i * 140}ms` }, h('span', null, tr(b.label)), h('b', { class: b.cash < 0 ? 'red' : '' }, `${b.cash < 0 ? '−' : '+'}${formatChf(Math.abs(b.cash))}`)));
  const extra = r.cash - r.bonuses.reduce((s, b) => s + b.cash, 0);
  if (extra > 0) rows.push(h('li', { style: `animation-delay:${200 + rows.length * 140}ms` }, h('span', null, t('career.purse')), h('b', null, `+${formatChf(extra)}`)));
  const total = h('b', { class: 'num total' }, formatChf(0));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const delay = reduced ? 0 : 200 + rows.length * 140;
  const count = () => {
    const start = performance.now();
    const step = (now: number) => {
      const f = reduced ? 1 : Math.min(1, (now - start) / 600);
      setText(total, `${r.cash < 0 ? '−' : ''}${formatChf(Math.abs(r.cash * (1 - (1 - f) ** 3)))}`);
      if (f < 1) raf = requestAnimationFrame(step);
      else if (r.cash > 0 && setup.rival) ctx.host.sfx('cash');
    };
    raf = requestAnimationFrame(step);
  };
  timers.push(window.setTimeout(count, delay));

  const margin = r.margin !== null && !r.foul ? t(r.margin >= 0 ? 'res.margin' : 'res.behind', { s: Math.abs(r.margin).toFixed(3) }) : '';
  const p = ctx.profile();
  // the race that just ended may have brought a new challenger, or the next season
  const fresh = setup.mode === 'timetrial' ? undefined : p.challenges.find(c => c.id === `c${p.stats.races}`);
  const newSeason = setup.mode === 'career' && r.win && p.season.n > 1 && !careerRaces(p).some(x => p.careerDone.includes(x.id));
  const counted = setup.mode !== 'timetrial';
  const news = counted ? (Object.keys(UNLOCKS) as (keyof typeof UNLOCKS)[]).find(k => k !== 'barn' && UNLOCKS[k] === p.stats.races) : undefined;
  const find = counted && !!p.barn && p.barnAt === p.stats.races;
  const cupTag = setup.mode === 'cup' && p.cup ? t(p.cup.state === 'won' ? 'cup.won' : p.cup.state === 'lost' ? 'cup.lost' : 'cup.through', { round: t(`cup.r${p.cup.state === 'open' ? p.cup.round - 1 : p.cup.round}` as Key) }) : '';
  const cont = () => {
    if (r.win) ctx.mem.stage = ctx.mem.district = undefined;
    ctx.host.leaveRace();
    ctx.show(ctx.mem.returnTo);
  };
  const retry = () => { ctx.host.leaveRace(); ctx.startRace(setup); };
  const share = () => {
    const spec = car ? CAR_SPECS[car.carId] : null;
    ctx.host.share(t(setup.format === 'roll' ? 'res.shareRoll' : 'res.shareText', { et: r.et.toFixed(3), m: metres(setup.format), in: inTrack(setup.track), car: spec ? `${spec.brand} ${spec.model}` : '' }));
  };
  // a lost pink slip or a finished daily race cannot simply be repeated
  const canRetry = !setup.pinkSlip && setup.mode !== 'cup' && !(setup.mode === 'challenge' && r.win) && !newSeason && !(setup.mode === 'daily' && r.win) && !!car && setup.bet <= ctx.profile().cash;

  const el = screen(`result ${good ? 'won' : 'lost'}`,
    h('div', { class: 'shade' }),
    h('header', { class: 'res-head' },
      h('h1', { class: 'num' }, t(head)),
      h('div', { class: 'sub' }, two && !r.foul && (ctx.mem.rival.reaction ?? 0) < 0 ? h('span', null, t('res.theirFoul')) : margin ? h('span', null, margin) : null,
        cupTag ? h('span', { class: `tag ${r.win ? 'amber' : 'red'}` }, cupTag) : null,
        r.mission && !r.mission.ok ? h('span', { class: 'tag' }, t('mis.failed', { name: tr(MISSIONS[r.mission.id].name) })) : null,
        r.personalBest ? h('span', { class: 'tag amber' }, t('res.pb')) : null,
        r.levelUp ? h('span', { class: 'tag blue' }, t('res.levelUp')) : null,
        newSeason ? h('span', { class: 'tag amber' }, t('res.season', { n: p.season.n })) : null,
        fresh ? h('span', { class: 'tag blue' }, t('res.dare', { in: inTrack(fresh.track) })) : null,
        find ? h('span', { class: 'tag blue' }, t('new.barn')) : null,
        news ? h('span', { class: 'tag blue' }, t(`new.${news}` as Key)) : null)),
    wallet(ctx),
    h('aside', { class: 'panel-left' }, h('div', { class: 'scroll', 'data-scroll': 'res' }, slip(ctx, r, setup))),
    h('section', { class: 'earn' },
      h('ul', null, rows),
      h('div', { class: 'sum' }, h('span', { class: 'cap' }, `${t('res.total')} · ${t('res.respect')} +${r.respect}`), total)),
    h('footer', { class: 'resbar' },
      btn(t('res.share'), share, { icon: 'share' }),
      canRetry ? btn(t('res.retry'), retry, { icon: 'retry' }) : null,
      btn(t('c.continue'), cont, { cls: 'primary lg', icon: 'next' })));

  if (r.carWon && !ctx.mem.pinkSeen) {
    const spec = CAR_SPECS[r.carWon];
    const idx = ctx.profile().cars.findIndex(c => c.carId === r.carWon), won = ctx.profile().cars[idx];
    const sold = r.bonuses.find(b => b.id === 'carSold');
    const close = () => { ctx.mem.pinkSeen = true; veil.remove(); };
    const veil = h('div', { class: 'veil pinkveil' },
      h('article', { class: 'pinkslip' },
        h('header', null, h('span', { class: 'ch' }), h('b', null, t('pink.title')), h('span', null, 'CH')),
        h('h2', { class: 'num' }, t('pink.won')),
        h('dl', null,
          h('dt', null, t('pink.car')), h('dd', null, `${spec.brand} ${spec.model} (${spec.year})`),
          sold ? [h('dt', null, t('pink.price')), h('dd', null, formatChf(sold.cash))]
            : [h('dt', null, t('pink.holder')), h('dd', null, t('c.you')), h('dt', null, t('pink.plate')), h('dd', null, won?.visual.plate ?? '')]),
        h('p', null, t(sold ? 'pink.sold' : 'pink.text', { car: spec.model })),
        h('div', { class: 'rowx' },
          h('button', { class: 'btn primary lg', onclick: close }, icon('check'), t('c.ok')),
          !sold && won ? h('button', { class: 'btn lg', onclick: () => { if (ctx.act(ctx.host.selectCar(idx), 'uiTap')) ctx.view(won.visual, 'hero'); close(); } }, icon('dealer'), t('pink.drive')) : null)));
    el.append(veil);
    ctx.host.sfx('crowd');
  }
  return { el, back: () => { cont(); return true; }, destroy: () => { timers.forEach(clearTimeout); cancelAnimationFrame(raf); } };
};
