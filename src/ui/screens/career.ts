import { CAREER, CAR_SPECS, DISTRICTS, canPinkSlip, careerSetup, careerUnlocked, carPerf, formatChf, nextCareerRace } from '../../sim';
import { h } from '../dom';
import { icon } from '../icons';
import { t, tr, type Key } from '../i18n';
import { mapSvg, markerSvg, percent } from '../map';
import { btn, item, screen, topbar, type ScreenFactory } from './common';

export const career: ScreenFactory = ctx => {
  const p = ctx.profile();
  const next = nextCareerRace(p);
  const nextDistrict = next?.district ?? DISTRICTS.length;
  const district = ctx.mem.district ?? nextDistrict;
  const d = DISTRICTS[district - 1];
  const races = CAREER.filter(r => r.district === district);
  const sel = races.find(r => r.id === ctx.mem.stage) ?? races.find(r => r.id === next?.id) ?? races[0];
  const rival = sel.rival;
  const spec = CAR_SPECS[rival.car.carId];
  const unlocked = careerUnlocked(p, sel.id);
  const done = p.careerDone.includes(sel.id);
  ctx.view(ctx.car().visual, 'hero');
  const pinkOk = sel.boss && !done && canPinkSlip(p);
  const pink = pinkOk && ctx.mem.pink;
  const won = (n: number) => CAREER.filter(r => r.district === n && p.careerDone.includes(r.id)).length;

  const map = h('div', { class: 'mapbox', html: mapSvg(DISTRICTS.map(x => x.track), nextDistrict) });
  for (const x of DISTRICTS) {
    const [left, top] = percent(x.track);
    const open = x.n <= nextDistrict;
    map.append(h('button', {
      class: `city ${x.track}${x.n === district ? ' sel' : ''}${open ? '' : ' shut'}`, style: `left:${left}%;top:${top}%`,
      'aria-label': `${t(`city.${x.track}` as Key)} ${won(x.n)}/5`, 'aria-pressed': x.n === district ? 'true' : 'false',
      onclick: () => { ctx.mem.district = x.n; ctx.mem.stage = undefined; ctx.rerender(); },
    }, h('span', { class: 'dialwrap', html: markerSvg(won(x.n), 5) }), h('span', { class: 'cname' }, t(`city.${x.track}` as Key))));
  }

  const race = () => ctx.toVersus(careerSetup(sel.id, { pinkSlip: pink }), 'career');

  const el = screen('career',
    h('div', { class: 'backdrop' }),
    h('div', { class: 'mapwrap' }, map),
    topbar(ctx, t('career.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'cap' }, `${tr(d.name)}`),
      h('div', { class: 'small dim crew' }, `${d.crew} · ${won(district)}/5`),
      h('div', { class: 'scroll', 'data-scroll': 'career' }, races.map(r => {
        const ok = careerUnlocked(p, r.id);
        const fin = p.careerDone.includes(r.id);
        return item({
          name: r.rival.name, selected: r.id === sel.id, locked: !ok,
          sub: r.boss ? h('span', { class: 'tag red' }, t('career.boss')) : t('career.race', { n: r.index }),
          end: fin ? h('span', { class: 'amber' }, icon('check', 20)) : !ok ? icon('lock', 18) : h('b', { class: 'num price' }, formatChf(r.purse)),
          onClick: () => { ctx.mem.stage = r.id; ctx.rerender(); },
        });
      }))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'tagline' }, unlocked ? t('c.quote', { s: tr(rival.taunt) }) : t('career.locked')),
        h('div', { class: 'small dim' }, [
          `${spec.brand} ${spec.model}`, `${carPerf(rival.car).et.toFixed(2)} s`, sel.wet ? t('c.wet') : t('c.dry'),
          `${t('career.purse')} ${formatChf(done ? sel.purse * 0.4 : sel.purse)}`,
        ].join(' · '))),
      sel.boss && !done ? h('button', {
        class: `chip pink`, 'aria-pressed': pink ? 'true' : 'false', disabled: !pinkOk || !unlocked, title: t('career.pink.help'),
        onclick: () => { ctx.mem.pink = !ctx.mem.pink; ctx.rerender(); if (ctx.mem.pink) ctx.toast(t('career.pink.help')); },
      }, icon(pink ? 'check' : 'star', 18), t('career.pink')) : null,
      btn(t('c.race'), race, { cls: 'primary lg', icon: unlocked ? 'flag' : 'lock', disabled: !unlocked })));
  return { el };
};
