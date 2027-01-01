import { RESTORE_STEPS } from '../../core/types';
import type { CarId, CarScene } from '../../core/types';
import { CAR_SPECS, CLASSICS, DEALER_CARS, barnTotal, buyFind, carPerf, defaultVisual, formatChf, isOneOff, makeOwnedCar, nextStep, sellValue, stepPrice, stepReady, unlocked, workshopCar } from '../../sim';
import { h } from '../dom';
import { icon } from '../icons';
import { t, tr, type Key } from '../i18n';
import { silhouette } from '../silhouettes';
import { btn, item, screen, specStats, topbar, type Ctx, type ScreenFactory, type ScreenView } from './common';

type Shelf = Exclude<CarScene, 'classic'>;
type Tab = Shelf | 'barn';
const inBarn = (ctx: Ctx): boolean => { const p = ctx.profile(); return !!p.barn || p.cars.some(workshopCar); };
const hasBarn = (ctx: Ctx): boolean => inBarn(ctx) || ctx.profile().found.length > 0 || unlocked(ctx.profile(), 'barn');
/** the barn is a third shelf that opens with the first find */
function tabs(ctx: Ctx, now: Tab): HTMLElement {
  const all: Tab[] = ['asia', 'muscle', ...(hasBarn(ctx) ? ['barn' as const] : [])];
  return h('div', { class: 'tabs' }, all.map(s => btn(t((all.length > 2 ? `tab.${s}` : `scene.${s}`) as Key), () => { ctx.mem.dealerTab = s; ctx.mem.dealerCar = ctx.mem.barnCar = undefined; ctx.rerender(); }, { cls: s === now ? 'on' : '' })));
}
const count = (ctx: Ctx): string => t('barn.count', { n: ctx.profile().found.length, all: CLASSICS.length });

/** a car the player has: take the wheel or sell it */
function ownedActions(ctx: Ctx, idx: number): HTMLElement[] {
  const p = ctx.profile(), car = p.cars[idx], spec = CAR_SPECS[car.carId], name = `${spec.brand} ${spec.model}`, value = formatChf(sellValue(car));
  return [
    idx === p.active ? h('span', { class: 'tag amber' }, t('c.active'))
      : btn(t('dealer.select'), () => { if (ctx.act(ctx.host.selectCar(idx), 'uiTap')) ctx.rerender(); }, { cls: 'primary lg' }),
    ...(p.cars.length > 1 ? [btn(t('dealer.sell', { price: value }), () => ctx.dialog(name, t(spec.barnOnly ? 'barn.sellAsk' : 'dealer.sellAsk', { car: name, price: value }), [
      { label: t('c.no') },
      { label: t('c.yes'), kind: 'danger', run: () => { if (ctx.act(ctx.host.sellCar(idx), 'cash')) ctx.rerender(); } },
    ]), { cls: 'sm' })] : []),
  ];
}

/** the card with the story of a classic */
function story(ctx: Ctx, id: CarId): void {
  const s = CAR_SPECS[id];
  ctx.dialog(`${s.brand} ${s.model} · ${s.year}`, h('div', { class: 'col' }, h('p', null, tr(s.story!)), h('p', { class: 'small amber' }, count(ctx))), [{ label: t('c.ok'), kind: 'primary' }]);
}

/** the six classics that no dealer has: found ones with their story, the others as an outline */
function collection(ctx: Ctx): ScreenView {
  const p = ctx.profile(), sel = CLASSICS.find(id => id === ctx.mem.barnCar) ?? CLASSICS.find(id => p.found.includes(id)) ?? CLASSICS[0];
  const spec = CAR_SPECS[sel], known = p.found.includes(sel), idx = p.cars.findIndex(c => c.carId === sel), own = p.cars[idx], mine = ctx.car();
  ctx.view(own?.visual ?? (known ? defaultVisual(sel) : mine.visual), 'hero');
  const decade = (id: CarId) => t('barn.decade', { y: Math.floor(CAR_SPECS[id].year / 10) * 10 });
  const el = screen('dealer barn',
    known ? null : h('div', { class: 'backdrop' }), known ? null : h('div', { class: 'unknown' }, silhouette(sel), h('div', { class: 'cap' }, decade(sel))),
    topbar(ctx, t('dealer.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' }, tabs(ctx, 'barn'),
      h('div', { class: 'cap counter' }, count(ctx)),
      h('div', { class: 'scroll', 'data-scroll': 'classics' },
        inBarn(ctx) ? item({ name: t(p.barn ? 'barn.newFind' : 'barn.shop'), end: icon('next', 18), onClick: () => { ctx.mem.barnCar = undefined; ctx.rerender(); } }) : null,
        CLASSICS.map(id => {
          const s = CAR_SPECS[id], f = p.found.includes(id);
          const row = item({
            name: f ? s.model : t('barn.unknown'), selected: id === sel, locked: !f,
            sub: f ? `${s.brand} · ${s.year}${p.cars.some(c => c.carId === id) ? '' : ` · ${t('barn.gone')}`}` : decade(id),
            onClick: () => { ctx.mem.barnCar = id; ctx.rerender(); },
          });
          row.prepend(silhouette(id));
          return row;
        }))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        // the story is in the way of the car: next to the figures it is a button, without them there is room for it
        h('div', { class: 'rowx telling' }, h('p', { class: 'tagline one' }, known ? tr(spec.tagline) : t('barn.hint')),
          own ? btn(t('barn.story'), () => story(ctx, sel), { cls: 'sm' }) : null),
        own ? specStats(spec, carPerf(own)) : h('p', { class: 'small dim story' }, known ? tr(spec.story!) : t('barn.hint2'))),
      own ? h('div', { class: 'col actions' }, workshopCar(own) ? btn(t('barn.shop'), () => { ctx.mem.barnCar = undefined; ctx.rerender(); }, { cls: 'primary wrap' }) : ownedActions(ctx, idx)) : null));
  return { el, orbit: known };
}

/** a forgotten car: take it or leave it, then pay it back to life step by step */
function barnView(ctx: Ctx): ScreenView {
  const p = ctx.profile(), idx = p.cars.findIndex(workshopCar), own = p.cars[idx];
  // the find as it would stand in the garage
  const car = own ?? buyFind(p, p.barn!).cars.at(-1)!;
  const spec = CAR_SPECS[car.carId], name = `${spec.brand} ${spec.model}`, step = own ? nextStep(own.restore!) : null;
  ctx.view(car.visual, 'hero');
  const pay = () => {
    if (!step || !ctx.act(ctx.host.restoreCar(idx), 'uiBuy', t('barn.fixed', { step: t(`barn.${step}` as Key) }))) return;
    if (!ctx.profile().cars.some(workshopCar)) {
      if (spec.scene === 'classic') ctx.mem.barnCar = car.carId; else { ctx.mem.dealerTab = spec.scene; ctx.mem.dealerCar = car.carId; }
      if (!spec.story) ctx.toast(t('barn.done'));
    }
    ctx.rerender();
    // the story comes with the last step
    if (spec.story && ctx.mem.barnCar === car.carId) story(ctx, car.carId);
  };
  const take = () => { if (ctx.act(ctx.host.buyBarn(), 'uiBuy', t('dealer.bought', { car: name }))) ctx.rerender(); };
  const leave = () => ctx.dialog(name, t('barn.skipAsk'), [{ label: t('c.no') }, { label: t('barn.skip'), run: () => { ctx.host.skipBarn(); ctx.mem.dealerTab = undefined; ctx.rerender(); } }]);
  const ready = !!own && stepReady(p, own), price = own ? (step ? stepPrice(car.carId, step) : 0) : p.barn!.price;
  const el = screen('dealer barn',
    topbar(ctx, t('dealer.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' }, tabs(ctx, 'barn'),
      h('div', { class: 'scroll', 'data-scroll': 'barn' }, h('div', { class: 'item' }, h('span', { class: 'grow' }, h('div', { class: 'nm' }, name), h('div', { class: 'small dim' }, `${t(spec.barnOnly ? 'barn.rare' : 'barn.find')} · ${spec.year}`))),
        RESTORE_STEPS.map(s => {
          const done = !!own?.restore?.done.includes(s);
          return h('div', { class: `item step${s === step ? ' now' : ''}${done ? '' : ' open'}` }, h('span', { class: 'grow' }, t(`barn.${s}` as Key)), h('span', { class: 'end' }, done ? h('span', { class: 'amber' }, icon('check', 18)) : h('b', { class: 'num price' }, formatChf(stepPrice(car.carId, s)))));
        })),
      item({ name: count(ctx), end: icon('next', 18), onClick: () => { ctx.mem.barnCar = CLASSICS[0]; ctx.rerender(); } })),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'info' }, t('barn.text')),
        h('div', { class: 'small dim' }, spec.barnOnly ? t('barn.totalRare', { cash: formatChf(barnTotal(car.carId)) }) : t('barn.total', { cash: formatChf(barnTotal(car.carId)), price: formatChf(spec.price) }))),
      h('div', { class: 'col actions' },
        h('div', { class: 'num price' }, formatChf(price)),
        own ? btn(t(`barn.${step!}` as Key), pay, { cls: 'primary wrap', disabled: !ready || p.cash < price }) : btn(t('barn.buy'), take, { cls: 'primary lg', disabled: p.cash < price }),
        own ? (ready ? null : h('div', { class: 'small dim' }, t('barn.wait'))) : btn(t('barn.skip'), leave, { cls: 'sm' }),
        p.cash < price && (!own || ready) ? h('div', { class: 'small red' }, t('dealer.missing', { cash: formatChf(price - p.cash) })) : null,
        own && idx !== p.active ? btn(t('dealer.select'), () => { if (ctx.act(ctx.host.selectCar(idx), 'uiTap')) ctx.rerender(); }, { cls: 'sm' }) : null)));
  return { el, orbit: true };
}

export const dealer: ScreenFactory = ctx => {
  const p = ctx.profile();
  const mine = ctx.car();
  const home = CAR_SPECS[mine.carId].scene, want: Tab = ctx.mem.dealerTab ?? (home === 'classic' ? 'barn' : home);
  if (want === 'barn' && hasBarn(ctx)) {
    // somebody who drives a classic wants to see that one first; only on the way in, or no other row could be picked
    if (!ctx.mem.dealerTab) { ctx.mem.dealerTab = 'barn'; if (!workshopCar(mine)) ctx.mem.barnCar = mine.carId; }
    return inBarn(ctx) && !ctx.mem.barnCar ? barnView(ctx) : collection(ctx);
  }
  const tab: Shelf = want === 'muscle' ? 'muscle' : 'asia';
  const list = DEALER_CARS.filter(id => CAR_SPECS[id].scene === tab).sort((a, b) => CAR_SPECS[a].price - CAR_SPECS[b].price);
  const sel = list.find(id => id === ctx.mem.dealerCar) ?? list.find(id => !p.cars.some(c => c.carId === id)) ?? list[0];
  const spec = CAR_SPECS[sel];
  const ownedIdx = p.cars.findIndex(c => c.carId === sel);
  const owned = p.cars[ownedIdx];
  ctx.view(owned ? owned.visual : defaultVisual(sel), 'hero');
  const perf = carPerf(owned ?? makeOwnedCar(sel));
  const ref = sel === mine.carId ? undefined : carPerf(mine);
  const name = `${spec.brand} ${spec.model}`;

  const buy = () => {
    if (ctx.act(ctx.host.buyCar(sel), 'uiBuy', t('dealer.bought', { car: name }))) {
      const i = ctx.profile().cars.findIndex(c => c.carId === sel);
      if (i >= 0) ctx.host.selectCar(i);
      ctx.rerender();
    }
  };

  let actions: (HTMLElement | null)[];
  if (!owned) {
    const old = CAR_SPECS[mine.carId], worth = sellValue(mine), extra = spec.price - worth;
    const trade = () => ctx.dialog(name, t(extra >= 0 ? 'dealer.tradeAsk' : 'dealer.tradeGet', { old: `${old.brand} ${old.model}`, value: formatChf(worth), price: formatChf(Math.abs(extra)) }), [
      { label: t('c.no') },
      { label: t('c.yes'), kind: 'danger', run: () => { if (ctx.act(ctx.host.tradeCar(sel), 'uiBuy', t('dealer.bought', { car: name }))) ctx.rerender(); } },
    ]);
    actions = [h('div', { class: 'num price' }, formatChf(spec.price)),
      btn(t('c.buy'), buy, { cls: 'primary lg', disabled: p.cash < spec.price }),
      btn(t(extra >= 0 ? 'dealer.trade' : 'dealer.tradeBack', { price: formatChf(Math.abs(extra)) }), trade, { cls: 'sm', disabled: p.cash < extra }),
      p.cash < Math.min(spec.price, extra) ? h('div', { class: 'small red' }, t('dealer.missing', { cash: formatChf(extra - p.cash) })) : null];
  } else {
    actions = ownedActions(ctx, ownedIdx);
  }

  const el = screen('dealer',
    topbar(ctx, t('dealer.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      tabs(ctx, tab),
      h('div', { class: 'scroll', 'data-scroll': 'dealer' }, list.map((id: CarId) => {
        const s = CAR_SPECS[id];
        const has = p.cars.some(c => c.carId === id);
        return item({
          name: `${s.brand} ${s.model}`, selected: id === sel,
          sub: h('span', { class: 'rowx' }, h('span', { class: 'pips' }, [1, 2, 3, 4, 5].map(n => h('i', { class: n <= s.tier ? 'on' : '' }))), String(s.year)),
          end: has ? h('span', { class: p.cars.some(c => c.carId === id && isOneOff(c)) ? 'tag amber' : 'tag' }, t(p.cars.some(c => c.carId === id && isOneOff(c)) ? 'barn.one' : 'c.owned')) : h('b', { class: `num price${p.cash < s.price ? ' dim' : ''}` }, formatChf(s.price)),
          onClick: () => { ctx.mem.dealerCar = id; ctx.rerender(); },
        });
      }))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'tagline one' }, tr(spec.tagline)),
        specStats(spec, perf, ref)),
      h('div', { class: 'col actions' }, actions, ref ? h('div', { class: 'small dim cmp' }, t('dealer.compare', { car: CAR_SPECS[mine.carId].model })) : null)));
  return { el, orbit: true };
};
