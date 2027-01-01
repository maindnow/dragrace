import { PART_COUNTS } from '../../core/types';
import type { CarVisual, GarageFocus, PartSlot } from '../../core/types';
import { CALIPER_COLORS, FINISHES, HEADLIGHT_COLORS, NEON_COLORS, PAINTS, PARTS, RIMS, RIM_SIZE_PRICE, STYLE_PRICES, VINYLS, formatChf, maxRimSize, partCount, visualCost } from '../../sim';
import { h, setText } from '../dom';
import { icon } from '../icons';
import { t, tr, type Key } from '../i18n';
import { colorPicker } from '../picker';
import { btn, screen, topbar, type ScreenFactory } from './common';

const TABS = ['paint', 'vinyl', 'rim', 'parts', 'neon', 'stance', 'detail', 'plate'] as const;
type Tab = (typeof TABS)[number];
const ICON: Record<Tab, string> = { paint: 'paint', vinyl: 'vinyl', rim: 'rim', parts: 'parts', neon: 'neon', stance: 'stance', detail: 'lamp', plate: 'plate' };
const FOCUS: Record<Tab, GarageFocus> = { paint: 'hero', vinyl: 'side', rim: 'wheel', parts: 'front', neon: 'side', stance: 'side', detail: 'front', plate: 'rear' };
const SLOT_FOCUS: Record<PartSlot, GarageFocus> = { bumperF: 'front', bumperR: 'rear', skirt: 'side', hood: 'hood', spoiler: 'rear', wide: 'front' };
const RIM_COLORS = ['silver', 'alpine', 'gunmetal', 'midnight', 'gold', 'copper', 'rosso', 'bayside', 'acid', 'magenta'];
export const CANTONS = 'AG AI AR BE BL BS FR GE GL GR JU LU NE NW OW SG SH SO SZ TG TI UR VD VS ZG ZH'.split(' ');

export const style: ScreenFactory = ctx => {
  const car = ctx.car();
  if (ctx.mem.draft?.carId !== car.carId) ctx.mem.draft = structuredClone(car.visual);
  const v: CarVisual = ctx.mem.draft!;
  // no empty shelf: only what there is for this car
  const slots = (Object.keys(PART_COUNTS) as PartSlot[]).filter(s => partCount(car.carId, s) > 1), shelves = TABS.filter(x => x !== 'parts' || slots.length);
  const tab = (shelves.find(x => x === ctx.mem.styleTab) ?? 'paint') as Tab;
  const focus: GarageFocus = tab === 'parts' && ctx.mem.slot ? SLOT_FOCUS[ctx.mem.slot as PartSlot]
    : tab === 'detail' && ctx.mem.slot === 'caliper' ? 'wheel' : FOCUS[tab];
  ctx.view(structuredClone(v), focus);

  const priceEl = h('div', { class: 'num price big' });
  const label = h('div', { class: 'cap' });
  const buyBtn = h('button', { class: 'btn primary lg' });
  const discard = btn(t('style.reset'), () => { ctx.mem.draft = undefined; ctx.rerender(); }, { icon: 'retry', back: true });
  const update = () => {
    const changed = JSON.stringify(v) !== JSON.stringify(car.visual);
    const cost = visualCost(car.visual, v);
    const cash = ctx.profile().cash;
    setText(label, changed ? t('style.total') : t('style.nochange'));
    setText(priceEl, changed ? (cost ? formatChf(cost) : t('c.free')) : '');
    buyBtn.textContent = changed && cost ? t('style.apply', { price: formatChf(cost) }) : t('style.applyFree');
    buyBtn.disabled = !changed || cost > cash;
    priceEl.classList.toggle('red', cost > cash);
    discard.disabled = !changed;
  };
  buyBtn.addEventListener('click', () => {
    if (ctx.act(ctx.host.applyVisual(ctx.profile().active, structuredClone(v)), 'spray', t('style.bought'))) { ctx.mem.draft = undefined; ctx.rerender(); }
  });

  /** change the draft and redraw the panel */
  const set = (fn: () => void, slot?: string) => { fn(); ctx.mem.slot = slot; ctx.rerender(); };
  /** live change without rebuilding (sliders, colour picker) */
  const live = (fn: () => void) => { fn(); ctx.view(structuredClone(v), focus); update(); };

  const head = (key: Key, price?: number) => h('div', { class: 'sect' }, h('span', { class: 'cap' }, t(key)), price ? h('span', { class: 'small dim' }, formatChf(price)) : null);
  const chip = (name: string, on: boolean, onClick: () => void, price = 0) =>
    h('button', { class: 'chip', 'aria-pressed': on ? 'true' : 'false', onclick: onClick }, h('span', { class: 'col' }, h('span', null, name), price && !on ? h('small', null, formatChf(price)) : null));
  const swatches = (list: { hex: string; name: { de: string; en: string } }[], cur: string | null, pick: (hex: string) => void, off?: () => void) =>
    h('div', { class: 'swatches' },
      off ? h('button', { class: 'chip', 'aria-pressed': cur === null ? 'true' : 'false', onclick: off }, t('style.off')) : null,
      list.map(c => h('button', { class: 'sw', 'aria-label': tr(c.name), title: tr(c.name), 'aria-pressed': c.hex === cur ? 'true' : 'false', onclick: () => pick(c.hex) },
        h('i', { style: `background:${c.hex}` }))));
  const custom = (id: string, cur: string, apply: (hex: string) => void) => [
    h('button', { class: 'chip wide', 'aria-pressed': ctx.mem.custom === id ? 'true' : 'false', onclick: () => { ctx.mem.custom = ctx.mem.custom === id ? undefined : id; ctx.rerender(); } },
      h('span', { class: 'picked', style: `background:${cur}` }), t('style.custom')),
    ctx.mem.custom === id ? colorPicker(cur, hex => live(() => apply(hex))) : null,
  ];
  const slider = (key: Key, value: number, apply: (n: number) => void, price: number) => {
    const out = h('b', null, `${Math.round(value * 100)} %`);
    const input = h('input', { type: 'range', min: 0, max: 1, step: 0.05, 'aria-label': t(key) });
    input.value = String(value);
    input.addEventListener('input', () => { const n = Number(input.value); setText(out, `${Math.round(n * 100)} %`); live(() => apply(n)); });
    return h('label', { class: 'slider' }, h('span', { class: 'lab' }, h('span', null, t(key), h('small', { class: 'dim' }, `  ${formatChf(price)}`)), out), input);
  };

  const body = (): (HTMLElement | null | (HTMLElement | null)[])[] => {
    switch (tab) {
      case 'paint': return [
        head('style.finish'),
        h('div', { class: 'chips' }, FINISHES.map(f => chip(tr(f.name), v.paint.finish === f.id, () => set(() => { v.paint.finish = f.id; }), f.price))),
        head('style.color', STYLE_PRICES.paint),
        swatches(PAINTS, v.paint.color, hex => set(() => { v.paint.color = hex; })),
        custom('paint', v.paint.color, hex => { v.paint.color = hex; }),
        head('style.color2', STYLE_PRICES.secondary),
        swatches(PAINTS, v.paint.secondary, hex => set(() => { v.paint.secondary = hex; })),
      ];
      case 'vinyl': return [
        head('style.design'),
        h('div', { class: 'chips' }, VINYLS.map(x => chip(tr(x.name), v.vinyl.id === x.id, () => set(() => { v.vinyl.id = x.id; }), x.price))),
        v.vinyl.id === 'none' ? null : [
          head('style.color', STYLE_PRICES.vinylColor),
          swatches(PAINTS, v.vinyl.color, hex => set(() => { v.vinyl.color = hex; })),
          custom('vinyl', v.vinyl.color, hex => { v.vinyl.color = hex; }),
          head('style.color2'),
          swatches(PAINTS, v.vinyl.color2, hex => set(() => { v.vinyl.color2 = hex; })),
        ].flat() as HTMLElement[],
      ];
      case 'rim': return [
        head('style.design'),
        h('div', { class: 'chips' }, RIMS.map(r => chip(tr(r.name), v.rim.id === r.id, () => set(() => { v.rim.id = r.id; }), r.price))),
        head('style.size', RIM_SIZE_PRICE),
        h('div', { class: 'chips' }, [0, 1, 2, 3].filter(n => n <= maxRimSize(car.carId)).map(n => chip(n ? t('style.inch', { n }) : t('c.stock'), v.rim.size === n, () => set(() => { v.rim.size = n; })))),
        head('style.color', STYLE_PRICES.rimColor),
        swatches(PAINTS.filter(c => RIM_COLORS.includes(c.id)), v.rim.color, hex => set(() => { v.rim.color = hex; })),
        custom('rim', v.rim.color, hex => { v.rim.color = hex; }),
      ];
      case 'parts': return slots.flatMap(slot => [
        head(`part.${slot}` as Key),
        h('div', { class: 'chips' }, PARTS[slot].slice(0, partCount(car.carId, slot)).map((part, i) => chip(tr(part.name), v.parts[slot] === i, () => set(() => { v.parts[slot] = i; }, slot), part.price))),
      ]);
      case 'neon': return [
        head('style.color', STYLE_PRICES.neon),
        swatches(NEON_COLORS, v.neon, hex => set(() => { v.neon = hex; }), () => set(() => { v.neon = null; })),
      ];
      case 'stance': return [
        slider('style.height', v.rideHeight, n => { v.rideHeight = n; }, STYLE_PRICES.rideHeight),
        slider('style.camber', v.camber, n => { v.camber = n; }, STYLE_PRICES.camber),
        h('p', { class: 'small dim' }, t('style.camber.help')),
        slider('style.tint', v.tint, n => { v.tint = n; }, STYLE_PRICES.tint),
      ];
      case 'detail': return [
        head('style.caliper', STYLE_PRICES.caliper),
        swatches(CALIPER_COLORS, v.caliper, hex => set(() => { v.caliper = hex; }, 'caliper')),
        head('style.headlight', STYLE_PRICES.headlight),
        swatches(HEADLIGHT_COLORS, v.headlight, hex => set(() => { v.headlight = hex; }, 'headlight')),
      ];
      case 'plate': {
        const [canton0, digits0 = ''] = v.plate.split(' ');
        const canton = CANTONS.includes(canton0) ? canton0 : 'ZH';
        const write = (c: string, d: string) => set(() => { v.plate = d ? `${c} ${d}` : c; });
        const key = (label_: HTMLElement | SVGElement | string, d: string, aria?: string) => h('button', { class: 'chip', 'aria-label': aria, onclick: () => write(canton, d) }, label_);
        return [
          h('div', { class: 'plate', 'aria-label': v.plate }, h('span', { class: 'ch' }), h('b', null, `${canton}·${digits0}`), h('span', { class: 'kt' }, canton)),
          head('style.number', STYLE_PRICES.plate),
          h('div', { class: 'keys' },
            ['1', '2', '3', '4', '5', '6', '7', '8', '9'].map(n => key(n, (digits0 + n).slice(0, 6))),
            key(icon('del', 22), digits0.slice(0, -1), t('c.back')), key('0', digits0 ? (digits0 + '0').slice(0, 6) : '')),
          head('style.canton'),
          h('div', { class: 'cantons' }, CANTONS.map(c => h('button', { class: 'chip', 'aria-pressed': c === canton ? 'true' : 'false', onclick: () => write(c, digits0) }, c))),
        ];
      }
    }
  };

  const el = screen('style',
    topbar(ctx, t('style.title'), () => ctx.show('home')),
    h('aside', { class: 'panel-left' },
      h('div', { class: 'cats' }, shelves.map(x => h('button', { class: 'cat', 'aria-pressed': x === tab ? 'true' : 'false', onclick: () => { ctx.mem.styleTab = x; ctx.mem.custom = undefined; ctx.mem.slot = undefined; ctx.rerender(); } },
        icon(ICON[x], 22), h('span', null, t(`style.${x}` as Key))))),
      h('div', { class: 'scroll', 'data-scroll': `style-${tab}` }, h('div', { class: 'col' }, body()))),
    h('footer', { class: 'strip slim' },
      h('div', { class: 'col grow total' }, label, priceEl), discard, buyBtn));
  update();
  return { el, orbit: true };
};
