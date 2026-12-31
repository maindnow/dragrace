/** own HSV colour picker (Android WebView has no native colour dialog) */
import { clamp, h } from './dom';
import { t } from './i18n';

function toHex(hh: number, s: number, v: number): string {
  const f = (n: number) => {
    const k = (n + hh / 60) % 6;
    return Math.round(255 * (v - v * s * Math.max(0, Math.min(k, 4 - k, 1)))).toString(16).padStart(2, '0');
  };
  return `#${f(5)}${f(3)}${f(1)}`;
}
function toHsv(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16) || 0;
  const r = (n >> 16) / 255, g = ((n >> 8) & 255) / 255, b = (n & 255) / 255;
  const max = Math.max(r, g, b), d = max - Math.min(r, g, b);
  const hh = !d ? 0 : max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [hh * 60, max ? d / max : 0, max];
}

export function colorPicker(value: string, onChange: (hex: string) => void): HTMLElement {
  let [hue, sat, val] = toHsv(value);
  const knob = h('i');
  const area = h('div', { class: 'sv', role: 'slider', 'aria-label': t('style.satval'), tabindex: 0 }, knob);
  const chip = h('span', { class: 'picked' });
  const range = h('input', { type: 'range', class: 'hue', min: 0, max: 359, step: 1, 'aria-label': t('style.hue') });
  range.value = String(Math.round(hue));
  const paint = (emit: boolean) => {
    area.style.setProperty('--hue', `hsl(${hue} 100% 50%)`);
    knob.style.left = `${sat * 100}%`;
    knob.style.top = `${(1 - val) * 100}%`;
    const hex = toHex(hue, sat, val);
    chip.style.background = hex;
    if (emit) onChange(hex);
  };
  let id: number | null = null;
  const read = (e: PointerEvent) => {
    const r = area.getBoundingClientRect();
    sat = clamp((e.clientX - r.left) / r.width);
    val = 1 - clamp((e.clientY - r.top) / r.height);
    paint(true);
  };
  area.addEventListener('pointerdown', e => { id = e.pointerId; try { area.setPointerCapture(e.pointerId); } catch { /* synthetic */ } read(e); });
  area.addEventListener('pointermove', e => { if (e.pointerId === id) read(e); });
  area.addEventListener('pointerup', () => { id = null; });
  area.addEventListener('pointercancel', () => { id = null; });
  area.addEventListener('keydown', e => {
    const d: Record<string, [number, number]> = { ArrowLeft: [-0.05, 0], ArrowRight: [0.05, 0], ArrowUp: [0, 0.05], ArrowDown: [0, -0.05] };
    const step = d[e.key];
    if (!step) return;
    e.preventDefault();
    sat = clamp(sat + step[0]); val = clamp(val + step[1]);
    paint(true);
  });
  range.addEventListener('input', () => { hue = Number(range.value); paint(true); });
  paint(false);
  return h('div', { class: 'picker' }, area, h('div', { class: 'rowx' }, chip, range));
}
