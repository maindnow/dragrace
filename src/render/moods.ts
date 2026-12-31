/** Light, fog, sky and colour grade per city. */
import * as THREE from 'three';
import type { TrackId } from '../core/types';
import type { Look } from './post';
import type { SkySpec } from './sky';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
export interface Mood {
  fog: THREE.Vector3; density: number; falloff: number; inscatter: number;
  hor: THREE.Vector3; zen: THREE.Vector3; hdrGain: number; skyFrom: number; yaw: number; win: number;
  lampPower: number; cone: number; lit: number; accent: string; pave: string; signs: number;
  /** other HDRI for the visible sky (reflections keep the own one) */ sky?: TrackId; skyTint: THREE.Vector3;
  /** wetness of the dry version (residual damp) and size of the lamp halos in m */ damp: number; halo: number;
  /** scattering atmosphere and the city light that reaches the foot of the hills */ air: SkySpec; hillGlow: THREE.Vector3;
  water?: THREE.Vector3; look: Partial<Look>; neon: string[];
}
export const MOOD: Record<TrackId, Mood> = {
  zurich: {
    air: { sunAz: -35, sunEl: -7, moon: 0.7, turbidity: 2.5, mix: 0.75, haze: 0.8, moonlight: 1.6 }, hillGlow: V(0.05, 0.034, 0.018),
    damp: 0.0, halo: 1.5,
    fog: V(0.010, 0.015, 0.030), density: 0.0048, falloff: 0.045, inscatter: 0.020, hor: V(0.030, 0.040, 0.075), zen: V(0.004, 0.007, 0.020), skyTint: V(0.62, 0.85, 1.75), hdrGain: 0.9, skyFrom: 0.19, yaw: 0.25, win: -1.5, sky: 'basel',
    lampPower: 500, cone: 0.030, lit: 0.24, accent: '#19e0ff', pave: 'pavers', signs: 1,
    look: { exposure: 1.6, saturation: 1.14, shadowTint: V(-0.006, 0.001, 0.009), highTint: V(1.0, 0.985, 0.94) },
    neon: ['HARDSTRASSE', 'TURBO BAR', 'KREIS 5', 'NACHTBUS', 'ESCHER WYSS', 'KINO', 'HOTEL'],
  },
  basel: {
    air: { sunAz: 60, sunEl: -8, moon: 0.8, turbidity: 6, mix: 0.6, haze: 0.8, moonlight: 1.4 }, hillGlow: V(0.07, 0.045, 0.022),
    damp: 0.35, halo: 3.6,
    fog: V(0.020, 0.030, 0.046), density: 0.0135, falloff: 0.055, inscatter: 0.075, hor: V(0.085, 0.070, 0.070), zen: V(0.008, 0.014, 0.030), skyTint: V(0.75, 0.92, 1.45), hdrGain: 0.8, skyFrom: 0.19, yaw: 0.25, win: -1.5,
    lampPower: 500, cone: 0.05, lit: 0.24, accent: '#ff7a1a', pave: 'concrete_wall', signs: 0.4, water: V(0.004, 0.010, 0.012),
    look: { exposure: 1.5, saturation: 1.12, contrast: 1.10, shadowTint: V(-0.007, 0.003, 0.003), highTint: V(1.0, 0.99, 0.93) },
    neon: ['RHEINHAFEN', 'DOCK 3', 'KRAN BAR', 'DREILAND'],
  },
  bern: {
    air: { sunAz: 20, sunEl: -8, moon: 1, turbidity: 2, mix: 0.7, haze: 0.7, moonlight: 1.8 }, hillGlow: V(0.05, 0.032, 0.015),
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
  lausanne: {
    air: { sunAz: 30, sunEl: -7, moon: 0.9, turbidity: 2, mix: 0.7, haze: 0.7, moonlight: 1.8 }, hillGlow: V(0.05, 0.034, 0.020),
    damp: 0.5, halo: 1.1,
    fog: V(0.012, 0.016, 0.022), density: 0.0045, falloff: 0.04, inscatter: 0.018, hor: V(0.030, 0.034, 0.052), zen: V(0.004, 0.006, 0.014), skyTint: V(0.7, 0.85, 1.6), hdrGain: 0.7, skyFrom: 0.19, yaw: 0.55, win: -1.5, sky: 'basel',
    lampPower: 240, cone: 0.02, lit: 0.24, accent: '#ff2a7a', pave: 'pavers', signs: 0.8,
    look: { exposure: 1.2, saturation: 1.12, contrast: 1.08, shadowTint: V(-0.002, 0.001, 0.007), highTint: V(0.99, 0.99, 0.96) },
    neon: ['LE FLON', 'METRO', 'CINEMA', 'CAVEAU'],
  },
};
