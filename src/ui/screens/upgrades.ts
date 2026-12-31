import { UPGRADE_IDS } from '../../core/types';
import type { GarageFocus, UpgradeId } from '../../core/types';
import { UPGRADES, carPerf, formatChf, upgradePrice } from '../../sim';
import { h } from '../dom';
import { t, tr, type Key } from '../i18n';
import { btn, item, screen, topbar, type ScreenFactory } from './common';

const ICON: Record<UpgradeId, string> = { engine: 'engine', turbo: 'turbo', intake: 'intake', exhaust: 'exhaust', ecu: 'chip', gearbox: 'gearbox', nitro: 'nitro', tires: 'tire', weight: 'weight', suspension: 'spring' };
const FOCUS: Record<UpgradeId, GarageFocus> = { engine: 'engine', turbo: 'engine', intake: 'hood', exhaust: 'rear', ecu: 'hood', gearbox: 'side', nitro: 'rear', tires: 'wheel', weight: 'side', suspension: 'wheel' };

export const upgrades: ScreenFactory = ctx => {
  const p = ctx.profile();
  const car = ctx.car();
  const sel = (UPGRADE_IDS.find(i => i === ctx.mem.upgrade) ?? 'engine') as UpgradeId;
  const def = UPGRADES.find(u => u.id === sel)!;
  const stage = car.upgrades[sel];
  ctx.view(car.visual, FOCUS[sel]);
  const now = carPerf(car);
  const maxed = stage >= 5;
  const next = maxed ? now : carPerf({ carId: car.carId, tune: car.tune, upgrades: { ...car.upgrades, [sel]: stage + 1 } });
  const price = upgradePrice(car.carId, sel, stage + 1);

  const cell = (label: Key, a: number, b: number, digits: number, unit: string, lowerIsBetter = false) => {
    const same = maxed || Math.abs(b - a) < 0.5 * 10 ** -digits;
    const good = lowerIsBetter ? b < a : b > a;
    return h('div', { class: 'stat' }, h('div', { class: 'cap' }, t(label)),
      h('div', { class: 'val' },
        same ? null : h('small', null, `${a.toFixed(digits)} →`),
        h('b', { class: same ? '' : good ? 'up-good' : 'up-bad' }, b.toFixed(digits)),
        unit ? h('small', null, unit) : null));
  };

  const buy = () => {
    if (ctx.act(ctx.host.buyUpgrade(ctx.profile().active, sel), 'wrench', t('up.installed', { n: stage + 1 }))) ctx.rerender();
  };

  const el = screen('upgrades',
    topbar(ctx, t('up.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'scroll', 'data-scroll': 'up' }, UPGRADES.map(u => {
        const s = car.upgrades[u.id];
        return item({
          icon: ICON[u.id], name: tr(u.name), selected: u.id === sel,
          sub: h('span', { class: 'pips' }, [1, 2, 3, 4, 5].map(n => h('i', { class: n <= s ? 'on' : '' }))),
          end: s >= 5 ? h('span', { class: 'tag amber' }, 'MAX') : h('b', { class: 'num price' }, formatChf(upgradePrice(car.carId, u.id, s + 1))),
          onClick: () => { ctx.mem.upgrade = u.id; ctx.rerender(); },
        });
      }))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'info' }, tr(def.info)),
        h('div', { class: 'stats four' },
          cell('st.et', now.et, next.et, 2, 's', true), cell('st.hp', now.hp, next.hp, 0, t('unit.hp')),
          cell('st.kg', now.massKg, next.massKg, 0, 'kg', true), cell('st.grip', now.gripMu, next.gripMu, 2, ''))),
      h('div', { class: 'col actions' },
        h('div', { class: 'cap' }, maxed ? t('up.maxed') : `${t('up.stage', { n: stage + 1 })} / 5`),
        h('div', { class: 'num price' }, maxed ? '' : formatChf(price)),
        maxed ? btn(t('up.maxed'), () => {}, { cls: 'lg', disabled: true })
          : btn(t('c.buy'), buy, { cls: 'primary lg', disabled: p.cash < price }),
        !maxed && p.cash < price ? h('div', { class: 'small red' }, t('err.cash')) : null)));
  return { el, orbit: true };
};
