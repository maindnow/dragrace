import { CAR_IDS } from '../../core/types';
import type { CarId, CarScene } from '../../core/types';
import { CAR_SPECS, carPerf, defaultVisual, formatChf, makeOwnedCar, sellValue } from '../../sim';
import { h } from '../dom';
import { t, tr, type Key } from '../i18n';
import { btn, item, screen, specStats, topbar, type ScreenFactory } from './common';

export const dealer: ScreenFactory = ctx => {
  const p = ctx.profile();
  const mine = ctx.car();
  const tab: CarScene = ctx.mem.dealerTab ?? CAR_SPECS[mine.carId].scene;
  const list = CAR_IDS.filter(id => CAR_SPECS[id].scene === tab).sort((a, b) => CAR_SPECS[a].price - CAR_SPECS[b].price);
  const sel = list.find(id => id === ctx.mem.dealerCar) ?? list.find(id => !p.cars.some(c => c.carId === id)) ?? list[0];
  const spec = CAR_SPECS[sel];
  const ownedIdx = p.cars.findIndex(c => c.carId === sel);
  const owned = p.cars[ownedIdx];
  ctx.view(owned ? owned.visual : defaultVisual(sel), 'hero');
  const perf = carPerf(owned ?? makeOwnedCar(sel));
  const ref = sel === mine.carId ? undefined : carPerf(mine);
  const name = `${spec.brand} ${spec.model}`;

  const setTab = (s: CarScene) => { ctx.mem.dealerTab = s; ctx.mem.dealerCar = undefined; ctx.rerender(); };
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
    const active = ownedIdx === p.active;
    const value = formatChf(sellValue(owned));
    actions = [
      active ? h('span', { class: 'tag amber' }, t('c.active'))
        : btn(t('dealer.select'), () => { if (ctx.act(ctx.host.selectCar(ownedIdx), 'uiTap')) ctx.rerender(); }, { cls: 'primary lg' }),
      ...(p.cars.length > 1 ? [btn(t('dealer.sell', { price: value }), () => ctx.dialog(name, t('dealer.sellAsk', { car: name, price: value }), [
        { label: t('c.no') },
        { label: t('c.yes'), kind: 'danger', run: () => { if (ctx.act(ctx.host.sellCar(ownedIdx), 'cash')) ctx.rerender(); } },
      ]), { cls: 'sm' })] : []),
    ];
  }

  const el = screen('dealer',
    topbar(ctx, t('dealer.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'tabs' }, (['asia', 'muscle'] as CarScene[]).map(s =>
        btn(t(`scene.${s}` as Key), () => setTab(s), { cls: s === tab ? 'on' : '' }))),
      h('div', { class: 'scroll', 'data-scroll': 'dealer' }, list.map((id: CarId) => {
        const s = CAR_SPECS[id];
        const has = p.cars.some(c => c.carId === id);
        return item({
          name: `${s.brand} ${s.model}`, selected: id === sel,
          sub: h('span', { class: 'rowx' }, h('span', { class: 'pips' }, [1, 2, 3, 4, 5].map(n => h('i', { class: n <= s.tier ? 'on' : '' }))), String(s.year)),
          end: has ? h('span', { class: 'tag' }, t('c.owned')) : h('b', { class: `num price${p.cash < s.price ? ' dim' : ''}` }, formatChf(s.price)),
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
