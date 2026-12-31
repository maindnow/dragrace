import { CAR_IDS } from '../../core/types';
import type { CarId, CarScene } from '../../core/types';
import { CAR_SPECS, carPerf, defaultVisual, formatChf, levelProgress, makeOwnedCar, sellValue } from '../../sim';
import { h } from '../dom';
import { icon } from '../icons';
import { t, tr, type Key } from '../i18n';
import { btn, item, screen, specStats, topbar, type ScreenFactory } from './common';

export const dealer: ScreenFactory = ctx => {
  const p = ctx.profile();
  const mine = ctx.car();
  const level = levelProgress(p).level;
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

  let actions: HTMLElement[];
  if (!owned) {
    const locked = level < spec.respect;
    actions = [h('div', { class: 'num price' }, formatChf(spec.price)),
      locked ? btn(t('c.fromLevel', { n: spec.respect }), () => {}, { cls: 'lg', icon: 'lock', disabled: true })
        : btn(t('c.buy'), buy, { cls: 'primary lg', disabled: p.cash < spec.price }),
      !locked && p.cash < spec.price ? h('div', { class: 'small red' }, t('err.cash')) : h('div')];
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
        const locked = !has && level < s.respect;
        return item({
          name: `${s.brand} ${s.model}`, selected: id === sel, locked,
          sub: h('span', { class: 'rowx' }, h('span', { class: 'pips' }, [1, 2, 3, 4, 5].map(n => h('i', { class: n <= s.tier ? 'on' : '' }))), locked ? t('c.fromLevel', { n: s.respect }) : String(s.year)),
          end: has ? h('span', { class: 'tag' }, t('c.owned')) : h('span', { class: 'rowx' }, locked ? icon('lock', 18) : null, h('b', { class: 'num price' }, formatChf(s.price))),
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
