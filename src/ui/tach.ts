/** tachometer: the dial is drawn once; level arcs and shift lights have their own canvases, redrawn only when what
 *  they show changes; the needle is a rotated element (compositor only), gear and speed are plain text. */
import type { CarState } from '../core/types';
import { clamp, h, setText } from './dom';
import { t } from './i18n';

const A0 = Math.PI * 0.75;
const SWEEP = Math.PI * 1.5;
const AMBER = '#FFB02E', XENON = '#DCEBFF', BLUE = '#4FB3FF', RED = '#FF3B30', GREEN = '#3DFF8F';
const NUM = "'Barlow Condensed', sans-serif";
const rad = (deg: number) => (deg * Math.PI) / 180;
/** nitro, boost and tyre temperature: thin arcs around the left half of the dial, filling clockwise (degrees) */
const LEVELS = [[138, 180, 'NOS'], [187, 229, 'BAR'], [236, 272, '°C']] as const;
const TEMP_OPTIMUM = 0.75;

interface Layer { el: HTMLCanvasElement; c: CanvasRenderingContext2D }
function layer(): Layer {
  const el = document.createElement('canvas');
  return { el, c: el.getContext('2d')! };
}

export class Tach {
  readonly el: HTMLElement;
  private back = layer();
  private arcs = layer();
  private gear = h('b', { class: 'gr' });
  private speed = h('b', { class: 'spd' });
  private unit = h('span', { class: 'unit' });
  private lights = layer();
  private needle = h('i', { class: 'needle' });
  private k = 1; private r = 92; private cx = 0; private cy = 0; private max = 9000; private redline = 8000;
  private keys = { arcs: '', lights: '', angle: '', color: '' };

  constructor() {
    this.el = h('div', { class: 'tach' }, this.back.el, this.arcs.el, this.needle, this.gear, this.speed, this.unit, this.lights.el);
  }

  /** size = nominal width in CSS px (sets the dial radius); max = top of the scale in rpm */
  setup(size: number, redline: number, limiter: number, scale: number): void {
    const r = (size - 62) / 2 - 2;
    const w = Math.round(r * 2 + 36), height = Math.round(size * 0.84);
    this.r = r; this.cx = w - r - 2; this.cy = height - r * 0.76;
    this.redline = redline;
    this.max = Math.ceil((limiter + 300) / 1000) * 1000;
    this.k = Math.min(2, (window.devicePixelRatio || 1) * scale);
    this.keys = { arcs: '', lights: '', angle: '', color: '' };
    this.el.style.width = `${w}px`;
    this.el.style.height = `${height}px`;
    this.place(this.back, 0, 0, w, height);
    this.place(this.arcs, 0, 0, w, height);
    // text boxes placed by baseline (line-height 1: baseline ≈ 0.9 em below the top)
    const label = (el: HTMLElement, baseline: number, size_: number) => Object.assign(el.style,
      { left: `${this.cx - r * 0.5}px`, width: `${r}px`, top: `${this.cy + baseline - size_ * 0.9}px`, fontSize: `${size_}px` });
    label(this.gear, r * 0.13, Math.round(r * 0.46));
    label(this.speed, r * 0.56, Math.round(r * 0.36));
    label(this.unit, r * 0.74, 12);
    setText(this.unit, t('hud.kmh'));
    this.place(this.lights, this.cx - r * 0.9, this.cy - r - 30, r * 1.8, 8);
    const half = r * 0.047;
    const n = this.needle.style;
    n.left = `${this.cx + r * 0.5}px`; n.top = `${this.cy - half}px`;
    n.width = `${r * 0.5 - 2}px`; n.height = `${half * 2}px`;
    n.transformOrigin = `${-r * 0.5}px 50%`;
    this.drawStatic();
  }

  private place(l: Layer, x: number, y: number, w: number, h_: number): void {
    l.el.width = Math.ceil(w * this.k); l.el.height = Math.ceil(h_ * this.k);
    Object.assign(l.el.style, { left: `${x}px`, top: `${y}px`, width: `${l.el.width / this.k}px`, height: `${l.el.height / this.k}px` });
    l.c.setTransform(this.k, 0, 0, this.k, 0, 0);
  }

  private ang(rpm: number) { return A0 + SWEEP * clamp(rpm / this.max); }

  private arc(c: CanvasRenderingContext2D, radius: number, a: number, b: number, width: number, color: string): void {
    c.beginPath(); c.arc(this.cx, this.cy, radius, a, b); c.lineWidth = width; c.strokeStyle = color; c.stroke();
  }

  /** text with a dark outline: readable over the 3D picture without an opaque plate */
  private text(c: CanvasRenderingContext2D, s: string, x: number, y: number, color: string): void {
    c.lineJoin = 'round'; c.lineWidth = 3; c.strokeStyle = 'rgba(7,9,12,.8)'; c.strokeText(s, x, y);
    c.fillStyle = color; c.fillText(s, x, y);
  }

  private drawStatic(): void {
    const { c } = this.back;
    const { cx, cy, r } = this;
    c.beginPath(); c.arc(cx, cy, r + 3, 0, Math.PI * 2); c.fillStyle = 'rgba(7,9,12,.45)'; c.fill();
    this.arc(c, r + 2, A0, A0 + SWEEP, 1.5, 'rgba(220,235,255,.35)');
    this.arc(c, r - 3, this.ang(this.redline), A0 + SWEEP, 6, RED);
    c.textAlign = 'center'; c.textBaseline = 'middle';
    c.font = `italic 800 15px ${NUM}`;
    for (let v = 0; v <= this.max; v += 250) {
      const major = v % 1000 === 0;
      const a = this.ang(v), len = major ? 11 : v % 500 === 0 ? 7 : 4;
      c.beginPath();
      c.moveTo(cx + Math.cos(a) * (r - 1), cy + Math.sin(a) * (r - 1));
      c.lineTo(cx + Math.cos(a) * (r - 1 - len), cy + Math.sin(a) * (r - 1 - len));
      c.lineWidth = major ? 2 : 1;
      c.strokeStyle = v >= this.redline ? RED : major ? XENON : 'rgba(220,235,255,.5)';
      c.stroke();
      if (major) this.text(c, String(v / 1000), cx + Math.cos(a) * (r - 21), cy + Math.sin(a) * (r - 21), v >= this.redline ? RED : XENON);
    }
    c.font = `600 12px ${NUM}`;
    for (const [from, to, label] of LEVELS) {
      this.arc(c, r + 8, rad(from), rad(to), 7, 'rgba(7,9,12,.6)');
      const a = rad((from + to) / 2);
      this.text(c, label, cx + Math.cos(a) * (r + 21), cy + Math.sin(a) * (r + 20), XENON);
    }
  }

  draw(s: CarState, gears: number): void {
    const { r, keys } = this;
    const z = s.zone;
    const inPerfect = !!z && s.rpm >= z.perfectLo && s.rpm <= z.perfectHi;

    // needle
    const angle = `rotate(${((this.ang(s.rpm) * 180) / Math.PI).toFixed(1)}deg)`;
    if (angle !== keys.angle) { keys.angle = angle; this.needle.style.transform = angle; }
    const color = inPerfect ? GREEN : s.rpm >= this.redline ? RED : AMBER;
    if (color !== keys.color) { keys.color = color; this.needle.style.background = color; }

    // shift / launch window and the three level arcs
    const nos = Math.round(clamp(s.nitroLeft) * 40), bar = Math.round(clamp(s.boost) * 40), temp = Math.round(clamp(s.tireTemp) * 40);
    const tempColor = s.tireTemp > 0.9 ? RED : s.tireTemp >= 0.6 ? XENON : BLUE;
    const arcsKey = `${z ? `${z.goodLo},${z.goodHi},${z.perfectLo},${z.perfectHi}` : ''}|${nos}|${bar}|${temp}|${s.nitroActive}|${tempColor}`;
    if (arcsKey !== keys.arcs) {
      keys.arcs = arcsKey;
      const { c, el } = this.arcs;
      c.clearRect(0, 0, el.width, el.height);
      if (z) {
        this.arc(c, r - 4, this.ang(z.goodLo), this.ang(z.goodHi), 9, 'rgba(220,235,255,.55)');
        this.arc(c, r - 4, this.ang(z.perfectLo), this.ang(z.perfectHi), 11, GREEN);
      }
      const fill = [nos, bar, temp], colors = [s.nitroActive ? XENON : BLUE, AMBER, tempColor];
      LEVELS.forEach(([from, to], i) => {
        if (fill[i]) this.arc(c, r + 8, rad(from), rad(from + (to - from) * (fill[i] / 40)), 4, colors[i]);
      });
      // optimum marker on the tyre arc
      const [from, to] = LEVELS[2], a = rad(from + (to - from) * TEMP_OPTIMUM);
      c.beginPath();
      c.moveTo(this.cx + Math.cos(a) * (r + 3), this.cy + Math.sin(a) * (r + 3));
      c.lineTo(this.cx + Math.cos(a) * (r + 13), this.cy + Math.sin(a) * (r + 13));
      c.lineWidth = 2; c.strokeStyle = AMBER; c.stroke();
    }

    // gear + speed
    setText(this.gear, s.gear === 0 ? 'N' : String(s.gear));
    setText(this.speed, String(Math.round(s.speed * 3.6)));
    if (this.gear.classList.contains('hit') !== inPerfect) this.gear.classList.toggle('hit', inPerfect);

    // shift lights
    const n = 10;
    const lit = z && s.gear <= gears ? Math.round(clamp((s.rpm - (z.perfectLo - 2000)) / 2000) * n) : -1;
    const over = !!z && s.rpm > z.goodHi;
    const lightsKey = `${lit}|${inPerfect}|${over}`;
    if (lightsKey !== keys.lights) {
      keys.lights = lightsKey;
      const { c, el } = this.lights;
      c.clearRect(0, 0, el.width, el.height);
      const lw = (r * 1.8) / n;
      for (let i = 0; lit >= 0 && i < n; i++) {
        c.fillStyle = i < lit ? (inPerfect ? GREEN : over ? RED : i > 6 ? XENON : AMBER) : 'rgba(7,9,12,.5)';
        c.fillRect(i * lw + 1, 0, lw - 3, 7);
      }
    }
  }
}
