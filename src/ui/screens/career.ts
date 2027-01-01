import { CAR_SPECS, DISTRICTS, SERIES, canPinkSlip, careerRaces, careerSetup, careerUnlocked, carPerf, challengeBlocked, challengeSetup, formatChf, nextCareerRace } from '../../sim';
import { h } from '../dom';
import { icon } from '../icons';
import { t, tr, trackName, type Key } from '../i18n';
import { mapSvg, markerSvg, percent } from '../map';
import { btn, item, raceLine, raceTime, screen, topbar, type ScreenFactory } from './common';

export const career: ScreenFactory = ctx => {
  const p = ctx.profile();
  const next = nextCareerRace(p);
  const nextDistrict = next?.district ?? DISTRICTS.length;
  const district = ctx.mem.district ?? nextDistrict;
  const d = DISTRICTS[district - 1];
  const league = careerRaces(p);
  const races = league.filter(r => r.district === district);
  // challenges may be on tracks that have no district: those get a pin of their own
  const cities = DISTRICTS.map(x => x.track), away = p.challenges.find(c => c.id === ctx.mem.stage && !cities.includes(c.track));
  const guests = p.challenges.filter(c => c.track === (away ?? d).track);
  const dare = guests.find(c => c.id === ctx.mem.stage);
  const sel = races.find(r => r.id === ctx.mem.stage) ?? races.find(r => r.id === next?.id) ?? races[0];
  const setup = dare ? challengeSetup(dare) : null;
  const rival = setup?.rival ?? sel.rival;
  const spec = CAR_SPECS[rival.car.carId];
  const unlocked = !!dare || careerUnlocked(p, sel.id);
  const blocked = dare ? challengeBlocked(p, dare) : null;
  const done = p.careerDone.includes(sel.id);
  ctx.view(ctx.car().visual, 'hero');
  const pinkOk = !dare && sel.boss && !done && canPinkSlip(p);
  const pink = pinkOk && ctx.mem.pink;
  const won = (n: number) => league.filter(r => r.district === n && p.careerDone.includes(r.id)).length;

  const map = h('div', { class: 'mapbox', html: mapSvg(cities, nextDistrict) });
  for (const x of DISTRICTS) {
    const [left, top] = percent(x.track);
    const open = x.n <= nextDistrict;
    map.append(h('button', {
      class: `city ${x.track}${!away && x.n === district ? ' sel' : ''}${open ? '' : ' shut'}`, style: `left:${left}%;top:${top}%`,
      'aria-label': `${trackName(x.track)} ${won(x.n)}/5`, 'aria-pressed': !away && x.n === district ? 'true' : 'false',
      onclick: () => { ctx.mem.district = x.n; ctx.mem.stage = undefined; ctx.rerender(); },
    }, h('span', { class: 'dialwrap', html: markerSvg(won(x.n), 5) }), h('span', { class: 'cname' }, trackName(x.track)),
      p.challenges.some(c => c.track === x.track) ? h('span', { class: 'dare', 'aria-label': t('dare.title') }, '!') : null));
  }

  for (const c of p.challenges.filter((x, i, all) => !cities.includes(x.track) && all.findIndex(y => y.track === x.track) === i)) {
    const [left, top] = percent(c.track), on = away?.track === c.track;
    map.append(h('button', {
      class: `city spot ${c.track}${on ? ' sel' : ''}`, style: `left:${left}%;top:${top}%`, 'aria-label': trackName(c.track), 'aria-pressed': on ? 'true' : 'false',
      onclick: () => { ctx.mem.stage = c.id; ctx.rerender(); },
    }, h('span', { class: 'dialwrap', html: markerSvg(0, 0) }), h('span', { class: 'cname' }, trackName(c.track)), h('span', { class: 'dare', 'aria-label': t('dare.title') }, '!')));
  }

  // races of this season that are held outside the cities
  for (const r of league.filter(x => !cities.includes(x.track) && !p.challenges.some(c => c.track === x.track))) {
    const [left, top] = percent(r.track), on = !dare && sel.id === r.id, fin = p.careerDone.includes(r.id);
    map.append(h('button', {
      class: `city spot ${r.track}${on ? ' sel' : ''}${r.district <= nextDistrict ? '' : ' shut'}`, style: `left:${left}%;top:${top}%`, 'aria-label': trackName(r.track), 'aria-pressed': on ? 'true' : 'false',
      onclick: () => { ctx.mem.district = r.district; ctx.mem.stage = r.id; ctx.rerender(); },
    }, h('span', { class: 'dialwrap', html: markerSvg(fin ? 1 : 0, 1) }), h('span', { class: 'cname' }, trackName(r.track))));
  }

  // the quickest own car that may take part
  const fitting = dare?.scene ? p.cars.map((c, i) => ({ c, i })).filter(x => CAR_SPECS[x.c.carId].scene === dare.scene).sort((a, b) => carPerf(a.c).et - carPerf(b.c).et)[0] : undefined;
  const race = () => ctx.toVersus(setup ?? careerSetup(sel.id, { pinkSlip: pink }, league), 'career');
  const kind = dare ? t(`dare.${dare.kind}` as Key) + (dare.kind === 'series' ? ` ${dare.round}/${SERIES}` : '') : '';
  const show = setup ?? sel;
  const purse = setup ? setup.purse : done ? sel.purse * 0.4 : sel.purse;

  const el = screen('career',
    h('div', { class: 'backdrop' }),
    h('div', { class: 'mapwrap' }, map),
    topbar(ctx, p.season.n > 1 ? t('career.season', { n: p.season.n }) : t('career.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'cap' }, away ? trackName(away.track) : tr(d.name)),
      away ? null : h('div', { class: 'small dim crew' }, `${d.crew} · ${won(district)}/5`),
      h('div', { class: 'scroll', 'data-scroll': 'career' }, guests.map(c => {
        const s = challengeSetup(c);
        return item({
          name: s.rival!.name, selected: c === dare,
          sub: h('span', { class: 'tag blue' }, t(`dare.${c.kind}` as Key), c.kind === 'series' ? ` ${c.round}/${SERIES}` : null, s.format === 'quarter' ? null : ` · ${t(`fmt.${s.format}` as Key)}`),
          end: h('b', { class: 'num price' }, formatChf(s.purse)),
          onClick: () => { ctx.mem.stage = c.id; ctx.rerender(); },
        });
      }), away ? null : races.map(r => {
        const ok = careerUnlocked(p, r.id);
        const fin = p.careerDone.includes(r.id);
        return item({
          name: r.rival.name, selected: !dare && r.id === sel.id, locked: !ok,
          sub: r.boss ? h('span', { class: 'tag red' }, t('career.boss')) : [t('career.race', { n: r.index }), r.format === 'quarter' ? null : h('span', { class: 'blue' }, ` · ${t(`fmt.${r.format}` as Key)}`), r.track === d.track ? null : h('span', { class: 'blue' }, ` · ${trackName(r.track)}`)],
          end: fin ? h('span', { class: 'amber' }, icon('check', 20)) : !ok ? icon('lock', 18) : h('b', { class: 'num price' }, formatChf(r.purse)),
          onClick: () => { ctx.mem.stage = r.id; ctx.rerender(); },
        });
      }))),
    h('footer', { class: 'strip' },
      h('div', { class: 'col grow' },
        h('p', { class: 'tagline' }, unlocked ? t('c.quote', { s: tr(rival.taunt) }) : t('career.locked')),
        h('div', { class: 'small dim' }, [
          `${spec.brand} ${spec.model}`, `${raceTime(rival.car, show)} s`, show.track === (away ?? d).track ? '' : trackName(show.track), raceLine(show, true),
          `${t('career.purse')} ${formatChf(purse)}`,
        ].filter(Boolean).join(' · ')),
        dare ? h('div', { class: `small ${blocked ? 'red' : 'dim'}` }, `${kind}. ${blocked === 'pink' ? t('dare.needCar') : t(`dare.${dare.kind}.help` as Key, { scene: t(`scene.${dare.scene ?? 'asia'}` as Key) })}`) : null),
      dare ? btn(t('dare.decline'), () => { ctx.host.declineChallenge(dare.id); ctx.mem.stage = undefined; ctx.rerender(); }, { cls: 'sm' }) : null,
      !dare && sel.boss && !done ? h('button', {
        class: `chip pink`, 'aria-pressed': pink ? 'true' : 'false', disabled: !pinkOk || !unlocked, title: t('career.pink.help'),
        onclick: () => { ctx.mem.pink = !ctx.mem.pink; ctx.rerender(); if (ctx.mem.pink) ctx.toast(t('career.pink.help')); },
      }, icon(pink ? 'check' : 'star', 18), t('career.pink')) : null,
      blocked && fitting ? btn(t('dare.switch', { car: CAR_SPECS[fitting.c.carId].model }), () => { if (ctx.act(ctx.host.selectCar(fitting.i), 'uiTap')) ctx.rerender(); }, { cls: 'primary lg' })
        : blocked ? btn(t('dare.garage'), () => ctx.show('dealer'), { cls: 'primary lg', icon: 'dealer' }) : btn(t('c.race'), race, { cls: 'primary lg', icon: unlocked ? 'flag' : 'lock', disabled: !unlocked })));
  return { el };
};
