import type { Quality, Settings } from '../../core/types';
import { h, setText } from '../dom';
import { setLang, t, type Key } from '../i18n';
import { btn, screen, type ScreenFactory } from './common';
import { icon } from '../icons';

/** attribution required by the licences, see docs/CREDITS.md */
const credits = (): HTMLElement => h('div', { class: 'credits', 'data-scroll': 'credits' },
  h('p', null, t('credits.intro')),
  h('dl', null, ([
    ['credits.city', '© OpenStreetMap contributors (ODbL) · OpenFreeMap © OpenMapTiles'],
    ['credits.car', 'Car Concept – Khronos Group, CC BY 4.0 · Eric Chadwick, © 2024 Darmstadt Graphics Group GmbH'],
    ['credits.env', 'Poly Haven (CC0)'],
    ['credits.engine', 'three.js (MIT)'],
    ['credits.fonts', 'Barlow (OFL) · Monoton, Tilt Neon, Audiowide, Bungee, Russo One (OFL) · Yellowtail (Apache 2.0) · DejaVu Sans'],
  ] as [Key, string][]).map(([k, v]) => [h('dt', null, t(k)), h('dd', null, v)])));

export const settings: ScreenFactory = ctx => {
  const s = ctx.profile().settings;
  const set = (patch: Partial<Settings>) => {
    ctx.host.updateSettings(patch);
    if (patch.lang) { setLang(patch.lang); document.documentElement.lang = patch.lang; }
    ctx.rerender();
  };
  const seg = <T extends string>(label: Key, values: T[], cur: T, name: (v: T) => string, apply: (v: T) => void) =>
    h('div', { class: 'setrow' }, h('span', null, t(label)),
      h('div', { class: 'chips' }, values.map(v => h('button', { class: 'chip', 'aria-pressed': v === cur ? 'true' : 'false', onclick: () => apply(v) }, name(v)))));
  const toggle = (label: Key, on: boolean, key: 'haptics' | 'assist' | 'autoStage' | 'motionBlur' | 'showFps', help?: Key) =>
    h('button', { class: 'setrow toggle', role: 'switch', 'aria-checked': on ? 'true' : 'false', onclick: () => set({ [key]: !on }) },
      h('span', null, t(label), help ? h('small', { class: 'dim' }, t(help)) : null), h('i', { class: 'sw-track' }, h('i')));
  const volume = (label: Key, key: 'music' | 'sfx') => {
    const out = h('b', null, `${Math.round(s[key] * 100)} %`);
    const input = h('input', { type: 'range', min: 0, max: 1, step: 0.05, 'aria-label': t(label) });
    input.value = String(s[key]);
    input.addEventListener('input', () => { setText(out, `${Math.round(Number(input.value) * 100)} %`); ctx.host.updateSettings({ [key]: Number(input.value) }); });
    return h('label', { class: 'slider' }, h('span', { class: 'lab' }, h('span', null, t(label)), out), input);
  };
  const reset = () => ctx.dialog(t('set.reset'), t('set.resetAsk'), [
    { label: t('c.cancel') },
    { label: t('set.resetYes'), kind: 'danger', run: () => { ctx.host.resetProfile(); ctx.show('title'); } },
  ]);
  const el = screen('settings',
    h('div', { class: 'backdrop' }),
    h('header', { class: 'topbar' },
      h('button', { class: 'btn icon', 'aria-label': t('c.back'), 'data-sfx': 'uiBack', onclick: () => ctx.show('home') }, icon('back')),
      h('h1', { class: 'title' }, t('set.title'))),
    h('div', { class: 'setgrid scroll', 'data-scroll': 'set' },
      h('div', { class: 'col' },
        seg('set.lang', ['de', 'en'], s.lang, v => (v === 'de' ? 'Deutsch' : 'English'), v => set({ lang: v })),
        seg<Quality>('set.quality', ['auto', 'low', 'medium', 'high', 'ultra'], s.quality, v => t(`q.${v}` as Key), v => set({ quality: v })),
        seg('set.cam', ['chase', 'low'], s.raceCam, v => t(`cam.${v}` as Key), v => set({ raceCam: v })),
        volume('set.music', 'music'),
        volume('set.sfx', 'sfx')),
      h('div', { class: 'col' },
        toggle('set.haptics', s.haptics, 'haptics'),
        toggle('set.assist', s.assist, 'assist', 'set.assist.help'),
        toggle('set.autoStage', s.autoStage, 'autoStage'),
        toggle('set.motionBlur', s.motionBlur, 'motionBlur'),
        toggle('set.fps', s.showFps, 'showFps')),
      h('div', { class: 'setactions' },
        btn(t('set.tutorial'), () => ctx.startTutorial(), { cls: 'sm', icon: 'flag' }),
        btn(t('set.credits'), () => ctx.dialog(t('set.credits'), credits(), [{ label: t('c.ok'), kind: 'primary' }]), { cls: 'sm', icon: 'star' }),
        h('span', { class: 'grow' }),
        btn(t('set.reset'), reset, { cls: 'sm danger', icon: 'close' }),
        btn(t('set.exit'), () => ctx.host.exit(), { cls: 'sm' }))));
  return { el };
};
