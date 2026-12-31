/** Quality presets and a non-oscillating automatic controller. */
import type { Quality } from '../core/types';
export type Level = Exclude<Quality, 'auto'>;
export interface Preset {
  level: Level; height: number;      // internal height at scale 1 (px, landscape)
  out: number;                       // canvas height
  msaa: number; fxaa: boolean; reflection: number; reflCars: boolean; shadow: number; ssao: boolean; bloomLevels: number;
  mbTaps: number; particles: number; volumetrics: number; rain: number; refTaps: number; lodDist: number; interior: boolean;
  debris: number;                    // loose trackside objects (Jolt), 0 = off, wasm is not loaded
  aero: 1 | 2;                       // 1 wing vortices, 2 also tyre spray and vapour burst
}
export const PRESETS: Record<Level, Preset> = {
  low:    { level: 'low',    height: 540,  out: 720,  msaa: 0, fxaa: true,  reflection: 0,    reflCars: false, shadow: 512,  ssao: false, bloomLevels: 4, mbTaps: 4,  particles: 0.35, volumetrics: 0.6, rain: 400,  refTaps: 1, lodDist: 40, interior: false, debris: 0, aero: 1 },
  medium: { level: 'medium', height: 640,  out: 860,  msaa: 2, fxaa: false, reflection: 0.38, reflCars: true,  shadow: 1024, ssao: false, bloomLevels: 5, mbTaps: 6,  particles: 0.6,  volumetrics: 1,   rain: 900,  refTaps: 3, lodDist: 40, interior: true, debris: 36, aero: 2 },
  high:   { level: 'high',   height: 720,  out: 1000, msaa: 4, fxaa: false, reflection: 0.5,  reflCars: true,  shadow: 1024, ssao: true,  bloomLevels: 5, mbTaps: 10,  particles: 1,    volumetrics: 1,   rain: 1500, refTaps: 5, lodDist: 40, interior: true, debris: 60, aero: 2 },
  ultra:  { level: 'ultra',  height: 1000, out: 1280, msaa: 4, fxaa: false, reflection: 0.6,  reflCars: true,  shadow: 2048, ssao: true,  bloomLevels: 6, mbTaps: 12, particles: 1.4,  volumetrics: 1,   rain: 2200, refTaps: 7, lodDist: 60, interior: true, debris: 60, aero: 2 },
};
const ORDER: Level[] = ['low', 'medium', 'high', 'ultra'];
/**
 * Watches the frame time. Steps the render scale down first (1 → 0.85 → 0.72), then the preset (only between scenes).
 * Going up needs a long stable reserve and is allowed twice per session, so it can never oscillate.
 */
export class Adaptive {
  scale = 1; level: Level = 'high'; auto = true; fps = 60;
  private acc = 0; private n = 0; private slow = 0; private fast = 0; private hold = 2; private ups = 0; private target = 1 / 60;
  pendingLevel: Level | null = null;
  set(q: Quality) { this.auto = q === 'auto'; this.level = q === 'auto' ? 'high' : q; this.scale = 1; this.slow = this.fast = 0; this.hold = 2; this.ups = 0; this.pendingLevel = null; }
  /** ignore the next seconds (loading, scene switch) */
  pause(s = 2) { this.hold = s; this.acc = 0; this.n = 0; this.slow = 0; this.fast = 0; }
  /** returns true when the scale changed */
  tick(dt: number): boolean {
    if (dt > 0) this.fps += (1 / Math.max(dt, 1e-3) - this.fps) * 0.05;
    if (this.hold > 0) { this.hold -= dt; return false; }
    if (dt > 0.25) return false; // tab switch, GC of the OS
    this.acc += dt; this.n++;
    if (this.acc < 1) return false;
    const avg = this.acc / this.n; this.acc = 0; this.n = 0;
    if (!this.auto) return false;
    if (avg > this.target * 1.12) { this.slow++; this.fast = 0; } else if (avg < this.target * 1.03) { this.fast++; this.slow = 0; } else { this.slow = Math.max(0, this.slow - 1); this.fast = 0; }
    if (this.slow >= 2) {
      this.slow = 0; this.hold = 1.5;
      if (this.scale > 0.75) { this.scale = this.scale > 0.9 ? 0.85 : 0.72; return true; }
      const i = ORDER.indexOf(this.pendingLevel ?? this.level); if (i > 0 && !this.pendingLevel) this.pendingLevel = ORDER[i - 1];
    }
    if (this.fast >= 20 && this.scale < 1 && this.ups < 2) { this.fast = 0; this.ups++; this.scale = this.scale < 0.8 ? 0.85 : 1; this.hold = 3; return true; }
    return false;
  }
  /** call at a scene switch; applies a waiting level change */
  commit(): boolean { if (this.pendingLevel) { this.level = this.pendingLevel; this.pendingLevel = null; this.scale = 0.85; this.ups = 1; return true; } return false; }
}
