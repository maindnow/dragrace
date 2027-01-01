/** knock-out tournament: entry, bracket, and the way to the next round */
import type { Cup } from '../../core/types';
import { CAR_SPECS, CUP_ROUNDS, cupBracket, cupField, cupOffer, cupPrize, cupSetup, enterCup, formatChf } from '../../sim';
import { h } from '../dom';
import { t, trackName, type Key } from '../i18n';
import { btn, raceLine, raceTime, screen, topbar, type ScreenFactory } from './common';

/** «Nickname» is enough in the narrow boxes: 'Nina «Nitro» Keller' → 'Nina Keller' */
const short = (name: string): string => name.replace(/\s*«[^»]*»\s*/, ' ').trim();
const roundName = (n: number): string => t(`cup.r${n}` as Key);

function bracket(c: Cup, entered: boolean): HTMLElement {
  const field = cupField(c), rounds = cupBracket(c), wet = c.weather === 'rain';
  const row = (place: number | undefined, time: number | undefined, won: boolean | null) =>
    h('div', { class: `bro${place === 0 ? ' me' : ''}${won === null ? '' : won ? ' won' : ' out'}` },
      h('span', null, place === undefined ? '–' : place === 0 ? t('c.you') : short(field[place - 1].name)),
      time === undefined ? null : h('b', { class: 'num' }, time.toFixed(2)));
  return h('div', { class: 'bracket' }, Array.from({ length: CUP_ROUNDS }, (_, n) => h('div', { class: `bcol${entered && c.state === 'open' && n === c.round ? ' now' : ''}` },
    h('div', { class: 'cap' }, roundName(n), h('span', { class: 'amber' }, formatChf(cupPrize(c, n)))),
    h('div', { class: 'bpairs' }, Array.from({ length: 4 >> n }, (_, i) => {
      const x = rounds[n]?.[i];
      // before the first race the ideal times tell who is strong
      const ideal = (place: number) => (n === 0 && x && x.winner === null ? Number(raceTime(place ? field[place - 1].car : c.car, { format: c.format, wet })) : undefined);
      return h('div', { class: 'bpair' }, x ? [row(x.a, x.times?.[0] ?? ideal(x.a), x.winner === null ? null : x.winner === x.a), row(x.b, x.times?.[1] ?? ideal(x.b), x.winner === null ? null : x.winner === x.b)]
        : [row(undefined, undefined, null), row(undefined, undefined, null)]);
    })))));
}

export const cup: ScreenFactory = ctx => {
  const p = ctx.profile();
  if (!p.seen.includes('info:cup')) ctx.host.markSeen('info:cup');
  if (p.cup?.state === 'open') ctx.mem.cupNext = false;
  const running = p.cup && !ctx.mem.cupNext ? p.cup : null;
  const offer = cupOffer(p), c = running ?? enterCup({ ...p, cash: offer.fee }, offer).cup!;
  const spec = CAR_SPECS[c.car.carId];
  ctx.view(c.car.visual, 'hero');
  const join = () => { if (ctx.act(ctx.host.joinCup(), 'uiBuy')) { ctx.mem.cupNext = false; ctx.rerender(); } };
  const over = running && running.state !== 'open';
  const head = !running ? t('cup.info') : running.state === 'won' ? t('cup.won') : running.state === 'lost' ? t('cup.lost', { round: roundName(running.round) }) : t('c.quote', { s: cupSetup(running).rival!.taunt[p.settings.lang] });
  const el = screen('cup',
    h('div', { class: 'backdrop' }),
    bracket(c, !!running),
    topbar(ctx, t('cup.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'cap' }, trackName(c.track)),
      h('div', { class: 'small' }, raceLine(c)),
      h('div', { class: 'ticks' }),
      h('div', { class: 'cap' }, t('cup.car')),
      h('div', { class: 'num cupcar' }, `${spec.brand} ${spec.model}`),
      h('div', { class: 'figs' }, h('span', null, h('b', { class: 'num amber' }, raceTime(c.car, { format: c.format, wet: c.weather === 'rain' })), ' s')),
      running ? null : h('p', { class: 'small dim' }, t('cup.info')),
      running?.state === 'open' ? h('p', { class: 'tagline quote' }, head) : null,
      p.cups.won ? h('div', { class: 'small amber' }, t('cup.stats', { n: p.cups.won })) : null),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        running?.state === 'open'
          ? [h('p', { class: 'tagline cut' }, `vs ${cupSetup(running).rival!.name}`), h('div', { class: 'small dim cut' }, `${t('career.purse')} ${formatChf(cupSetup(running).purse)}`)]
          : h('p', { class: `tagline one${over ? (running.state === 'won' ? ' amber' : ' red') : ''}` }, running ? head : `${t('cup.fee')} ${formatChf(c.fee)}`),
        !running && p.cash < c.fee ? h('div', { class: 'small red' }, t('dealer.missing', { cash: formatChf(c.fee - p.cash) })) : null),
      over ? btn(t('cup.again'), () => { ctx.mem.cupNext = true; ctx.rerender(); }, { cls: 'primary lg' })
        : running ? btn(t('cup.go', { round: roundName(running.round) }), () => ctx.toVersus(cupSetup(running), 'cup'), { cls: 'primary lg', icon: 'flag' })
          : btn(t('cup.join', { cash: formatChf(c.fee) }), join, { cls: 'primary lg', disabled: p.cash < c.fee })));
  return { el };
};
