/** Light, fog, sky and colour grade per city and weather. */
import * as THREE from 'three';
import type { Weather } from '../core/types';
import type { SceneId } from './drafts';
import type { Look } from './post';
import type { SkySpec } from './sky';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
export interface Mood {
  fog: THREE.Vector3; density: number; falloff: number; inscatter: number;
  hor: THREE.Vector3; zen: THREE.Vector3; hdrGain: number; skyFrom: number; yaw: number; win: number;
  lampPower: number; cone: number; lit: number; accent: string; pave: string; signs: number;
  /** other HDRI for the visible sky (reflections keep the own one) */ sky?: SceneId; skyTint: THREE.Vector3;
  /** wetness of the dry version (residual damp) and size of the lamp halos in m */ damp: number; halo: number;
  /** scattering atmosphere and the city light that reaches the foot of the hills */ air: SkySpec; hillGlow: THREE.Vector3;
  water?: THREE.Vector3; look: Partial<Look>; neon: string[];
  /** weather only, missing = clear night. share: lamps that are switched on; lamp: light of the lamps on road and walls; glass: brightness of the lamp glass; shop: shop windows;
   *  fill, spec: gain of the sky light on matt and glossy surfaces; village: lights on the slopes; glow: [head lamps, tail lamps] in the air (fog); beam: visible head lamp cones; open: bright sky between the houses */
  share?: number; lamp?: number; glass?: number; shop?: number; fill?: number; spec?: number; village?: number; glow?: [number, number]; beam?: number; open?: boolean;
  /** light of the lamps on the road, default warm white */ road?: THREE.Vector3;
  /** fog hides the mountains, they are not loaded */ noLand?: boolean;
}
export const MOOD: Record<SceneId, Mood> = {
  zurich: {
    air: { sunAz: -35, sunEl: -9, moon: 1.6, turbidity: 1.6, mix: 0.6, haze: 0.25, moonlight: 5 }, hillGlow: V(0.05, 0.034, 0.018),
    damp: 0.0, halo: 1.5,
    fog: V(0.010, 0.015, 0.030), density: 0.0048, falloff: 0.045, inscatter: 0.020, hor: V(0.030, 0.040, 0.075), zen: V(0.004, 0.007, 0.020), skyTint: V(0.62, 0.85, 1.75), hdrGain: 0.9, skyFrom: 0.19, yaw: 0.25, win: -1.5, sky: 'basel',
    lampPower: 500, cone: 0.030, lit: 0.24, accent: '#19e0ff', pave: 'pavers', signs: 1,
    look: { exposure: 1.6, saturation: 1.14, shadowTint: V(-0.006, 0.001, 0.009), highTint: V(1.0, 0.985, 0.94) },
    neon: ['HARDSTRASSE', 'TURBO BAR', 'KREIS 5', 'NACHTBUS', 'ESCHER WYSS', 'KINO', 'HOTEL'],
  },
  basel: {
    air: { sunAz: 60, sunEl: -8, moon: 1, turbidity: 5, mix: 0.6, haze: 0.4, moonlight: 5 }, hillGlow: V(0.07, 0.045, 0.022),
    damp: 0.35, halo: 3.6,
    fog: V(0.020, 0.030, 0.046), density: 0.0135, falloff: 0.055, inscatter: 0.075, hor: V(0.085, 0.070, 0.070), zen: V(0.008, 0.014, 0.030), skyTint: V(0.75, 0.92, 1.45), hdrGain: 0.8, skyFrom: 0.19, yaw: 0.25, win: -1.5,
    lampPower: 500, cone: 0.05, lit: 0.24, accent: '#ff7a1a', pave: 'concrete_wall', signs: 0.4, water: V(0.004, 0.010, 0.012),
    look: { exposure: 1.5, saturation: 1.12, contrast: 1.10, shadowTint: V(-0.007, 0.003, 0.003), highTint: V(1.0, 0.99, 0.93) },
    neon: ['RHEINHAFEN', 'DOCK 3', 'KRAN BAR', 'DREILAND'],
  },
  bern: {
    air: { sunAz: 20, sunEl: -9, moon: 1.6, turbidity: 1.6, mix: 0.6, haze: 0.18, moonlight: 9 }, hillGlow: V(0.05, 0.032, 0.015),
    damp: 0.18, halo: 1.5,
    fog: V(0.026, 0.017, 0.012), density: 0.0045, falloff: 0.05, inscatter: 0.020, hor: V(0.030, 0.026, 0.036), zen: V(0.006, 0.007, 0.016), skyTint: V(0.75, 0.85, 1.45), hdrGain: 0.7, skyFrom: 0.19, yaw: 0.8, win: -1.5, sky: 'basel',
    lampPower: 540, cone: 0.026, lit: 0.24, accent: '#ffb04a', pave: 'cobblestone', signs: 0.5,
    look: { exposure: 1.3, saturation: 1.08, shadowTint: V(-0.004, 0.000, 0.005), highTint: V(1.0, 0.97, 0.90) },
    neon: ['LAUBEN', 'ZYTGLOGGE', 'BEIZ', 'AARE BAR'],
  },
  geneva: {
    air: { sunAz: -14, sunEl: -7, moon: 1.2, turbidity: 1.4, mix: 0.8, haze: 0.22, moonlight: 5 }, hillGlow: V(0.09, 0.055, 0.026),
    damp: 0.2, halo: 1.3,
    fog: V(0.014, 0.024, 0.044), density: 0.0030, falloff: 0.03, inscatter: 0.014, hor: V(0.20, 0.13, 0.12), zen: V(0.016, 0.040, 0.115), skyTint: V(0.62, 0.90, 1.75), hdrGain: 0.8, skyFrom: 0.19, yaw: 0.05, win: -1.5, sky: 'basel',
    lampPower: 430, cone: 0.02, lit: 0.24, accent: '#5aa8ff', pave: 'pavers', signs: 0.5, water: V(0.004, 0.014, 0.024),
    look: { exposure: 1.2, saturation: 1.12, shadowTint: V(-0.006, 0.001, 0.009), highTint: V(1.0, 0.98, 0.95) },
    neon: ['QUAI', 'LE LAC', 'HOTEL', 'JET BAR'],
  },
  tunnel: {
    air: { sunAz: 12, sunEl: -7, moon: 1.8, turbidity: 1.5, mix: 0.8, haze: 0.2, moonlight: 11 }, hillGlow: V(0.04, 0.03, 0.018), road: V(1.45, 1.0, 0.60),
    damp: 0.46, halo: 1.0,
    fog: V(0.026, 0.018, 0.012), density: 0.0040, falloff: 0.02, inscatter: 0.0, hor: V(0.10, 0.10, 0.15), zen: V(0.010, 0.020, 0.055), skyTint: V(0.7, 0.85, 1.6), hdrGain: 0.7, skyFrom: 0.19, yaw: 0.55, win: -1.5, sky: 'basel',
    lampPower: 200, cone: 0.022, lit: 0, accent: '#ffb01a', pave: 'concrete_wall', signs: 0,
    look: { exposure: 1.2, saturation: 1.08, contrast: 1.08, shadowTint: V(-0.003, 0.001, 0.007), highTint: V(1.0, 0.985, 0.95) }, neon: [],
  },
  airfield: {
    air: { sunAz: -20, sunEl: -9, moon: 1.9, turbidity: 1.3, mix: 0.7, haze: 0.18, moonlight: 17 }, hillGlow: V(0.03, 0.028, 0.026), road: V(1.0, 1.08, 1.22),
    damp: 0.16, halo: 1.5,
    fog: V(0.012, 0.018, 0.032), density: 0.0030, falloff: 0.03, inscatter: 0.014, hor: V(0.060, 0.062, 0.105), zen: V(0.006, 0.014, 0.046), skyTint: V(0.62, 0.88, 1.75), hdrGain: 0.7, skyFrom: 0.19, yaw: 0.05, win: -1.5, sky: 'basel',
    lampPower: 420, cone: 0.030, lit: 0, accent: '#3ad0ff', pave: 'concrete_wall', signs: 0,
    look: { exposure: 1.5, saturation: 1.12, contrast: 1.08, shadowTint: V(-0.005, 0.001, 0.009), highTint: V(1.0, 0.99, 0.97) }, neon: [],
  },
  lausanne: {
    air: { sunAz: 30, sunEl: -8, moon: 1.4, turbidity: 1.6, mix: 0.65, haze: 0.2, moonlight: 9 }, hillGlow: V(0.05, 0.034, 0.020),
    damp: 0.5, halo: 1.1,
    fog: V(0.012, 0.016, 0.022), density: 0.0045, falloff: 0.04, inscatter: 0.018, hor: V(0.030, 0.034, 0.052), zen: V(0.004, 0.006, 0.014), skyTint: V(0.7, 0.85, 1.6), hdrGain: 0.7, skyFrom: 0.19, yaw: 0.55, win: -1.5, sky: 'basel',
    lampPower: 240, cone: 0.02, lit: 0.24, accent: '#ff2a7a', pave: 'pavers', signs: 0.8,
    look: { exposure: 1.2, saturation: 1.12, contrast: 1.08, shadowTint: V(-0.002, 0.001, 0.007), highTint: V(0.99, 0.99, 0.96) },
    neon: ['LE FLON', 'METRO', 'CINEMA', 'CAVEAU'],
  },
};

/** fog: grey-blue air with the lamp colour of the city inside; density 0.03 = a house 100 m away is gone */
const FOG: Record<SceneId, { fog: THREE.Vector3; density: number; inscatter: number; exposure: number; zen: THREE.Vector3 }> = {
  zurich: { fog: V(0.028, 0.036, 0.052), density: 0.029, inscatter: 0.026, exposure: 1.5, zen: V(0.012, 0.016, 0.026) },
  basel: { fog: V(0.036, 0.040, 0.046), density: 0.033, inscatter: 0.022, exposure: 1.4, zen: V(0.014, 0.017, 0.022) },
  bern: { fog: V(0.036, 0.030, 0.027), density: 0.028, inscatter: 0.020, exposure: 1.3, zen: V(0.014, 0.013, 0.014) },
  geneva: { fog: V(0.036, 0.046, 0.064), density: 0.030, inscatter: 0.044, exposure: 1.2, zen: V(0.016, 0.022, 0.034) },
  tunnel: { fog: V(0.034, 0.036, 0.042), density: 0.022, inscatter: 0.030, exposure: 1.2, zen: V(0.014, 0.016, 0.022) },
  airfield: { fog: V(0.030, 0.038, 0.052), density: 0.022, inscatter: 0.036, exposure: 1.3, zen: V(0.012, 0.016, 0.026) },
  lausanne: { fog: V(0.034, 0.038, 0.048), density: 0.027, inscatter: 0.024, exposure: 1.25, zen: V(0.013, 0.016, 0.023) },
};
/** dawn: the sun stands just below the horizon, each city has its own sky: colour above the horizon, colour overhead, sun azimuth and elevation */
const DAWN: Record<SceneId, { hor: THREE.Vector3; zen: THREE.Vector3; az: number; el: number; fog: THREE.Vector3; density: number; exposure: number; turbidity: number; fill: number }> = {
  zurich: { hor: V(0.62, 0.42, 0.34), zen: V(0.11, 0.21, 0.40), az: 24, el: -2.4, fog: V(0.26, 0.22, 0.24), density: 0.0016, exposure: 0.95, turbidity: 2.2, fill: 3.2 },
  basel: { hor: V(0.66, 0.38, 0.22), zen: V(0.14, 0.17, 0.28), az: 52, el: -1.8, fog: V(0.30, 0.22, 0.19), density: 0.0040, exposure: 0.95, turbidity: 5, fill: 3.2 },
  bern: { hor: V(0.60, 0.44, 0.38), zen: V(0.12, 0.21, 0.38), az: -28, el: -2.8, fog: V(0.25, 0.22, 0.24), density: 0.0018, exposure: 0.95, turbidity: 1.8, fill: 4.0 },
  geneva: { hor: V(0.74, 0.42, 0.28), zen: V(0.10, 0.21, 0.42), az: -14, el: -2.2, fog: V(0.28, 0.22, 0.25), density: 0.0013, exposure: 0.9, turbidity: 1.5, fill: 2.8 },
  tunnel: { hor: V(0.66, 0.44, 0.36), zen: V(0.12, 0.21, 0.40), az: 6, el: -2.4, fog: V(0.25, 0.22, 0.25), density: 0.0016, exposure: 1.0, turbidity: 1.8, fill: 2.6 },
  airfield: { hor: V(0.70, 0.42, 0.30), zen: V(0.11, 0.21, 0.42), az: -10, el: -2.2, fog: V(0.28, 0.23, 0.25), density: 0.0014, exposure: 0.9, turbidity: 1.6, fill: 2.6 },
  lausanne: { hor: V(0.58, 0.44, 0.42), zen: V(0.11, 0.21, 0.41), az: 18, el: -3.0, fog: V(0.24, 0.22, 0.27), density: 0.0016, exposure: 0.95, turbidity: 1.8, fill: 3.2 },
};
export function moodFor(id: SceneId, w: Weather): Mood {
  const m = MOOD[id];
  if (w === 'fog') {
    const f = FOG[id];
    return { ...m, fog: f.fog, density: f.density, falloff: 0.020, inscatter: f.inscatter, hor: f.fog, zen: f.zen, hdrGain: 0, air: { ...m.air, mix: 0, moon: 0 }, damp: 0.46, halo: m.halo * 2.2 + 1.5, cone: m.cone * 2.6, lit: m.lit * 1.15, noLand: true, glow: [0.026, 0.0055], beam: 1.9,
      look: { ...m.look, exposure: f.exposure, contrast: 1.04, saturation: 1.04, bloom: 0.085, shadowTint: V(-0.002, 0.000, 0.004) } };
  }
  if (w === 'dawn') {
    const d = DAWN[id];
    return { ...m, fog: d.fog, density: d.density, falloff: 0.035, inscatter: 0, hor: d.hor, zen: d.zen, hdrGain: 0, air: { sunAz: d.az, sunEl: d.el, moon: 0, turbidity: d.turbidity, mix: 0.62, haze: m.air.haze * 1.6, moonlight: 0.5 }, hillGlow: m.hillGlow.clone().multiplyScalar(0.25),
      damp: Math.min(m.damp, 0.12), cone: m.cone * 0.25, halo: m.halo * 0.8, lit: m.lit * 0.5, share: 0.5, lamp: 0.22, glass: 0.42, shop: 0.8, fill: d.fill, spec: 1, village: 0.3, beam: 0.35, open: true, water: m.water?.clone().multiplyScalar(3),
      look: { ...m.look, exposure: d.exposure * 1.1, contrast: 1.07, saturation: 1.10, bloom: 0.05, shadowTint: V(-0.004, 0.001, 0.005), highTint: V(1.0, 0.985, 0.96), gain: V(0.97, 1.03, 0.95) } };
  }
  return m;
}
