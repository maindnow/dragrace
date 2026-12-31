/** Own low-poly stand-ins for city props, trees and people. Units metres, front = +Z, origin on the ground. */
import * as THREE from 'three';
import { box, cyl, mergeGeos } from './trackside';
import { canvas2d, rng } from './gl/textures';

const C = (r: number, g: number, b: number) => new THREE.Vector3(r, g, b);
const metal = C(0.09, 0.1, 0.11), dark = C(0.03, 0.032, 0.035);

/** geometry + vertex colours; null = nothing to show */
export function fallbackProp(name: string): THREE.BufferGeometry | null {
  switch (name) {
    case 'street_lamp': {
      const arm = new THREE.CylinderGeometry(0.035, 0.05, 1.5, 8).rotateX(Math.PI / 2 - 0.12).translate(0, 8.42, 0.7);
      return mergeGeos([cyl(0, 0.35, 0, 0.13, 0.7, 12, 0.11), cyl(0, 4.4, 0, 0.09, 8.1, 12, 0.055), arm, box(0, 8.55, 1.35, 0.26, 0.08, 0.62)], [metal, metal, metal, dark]);
    }
    case 'concrete_barrier': {
      const s = new THREE.Shape();
      s.moveTo(-0.3, 0); s.lineTo(0.3, 0); s.lineTo(0.3, 0.08); s.lineTo(0.13, 0.3); s.lineTo(0.075, 0.82); s.lineTo(-0.075, 0.82); s.lineTo(-0.13, 0.3); s.lineTo(-0.3, 0.08); s.closePath();
      const g = new THREE.ExtrudeGeometry(s, { depth: 1.98, bevelEnabled: false }).translate(0, 0, -0.99).rotateY(Math.PI / 2);
      return mergeGeos([g], [C(0.42, 0.41, 0.39)]);
    }
    case 'tram_pole': return mergeGeos([cyl(0, 0.3, 0, 0.15, 0.6), cyl(0, 3.9, 0, 0.09, 7.8, 10, 0.07)], [dark, C(0.06, 0.09, 0.08)]);
    case 'recycling_container': return mergeGeos([box(0, 0.8, 0, 1.6, 1.5, 1.1), box(0, 1.6, 0, 1.7, 0.1, 1.2)], [C(0.03, 0.12, 0.07), dark]);
    case 'utility_box': return mergeGeos([box(0, 0.65, 0, 1.1, 1.3, 0.45)], [C(0.16, 0.17, 0.16)]);
    case 'tram_stop': return mergeGeos([box(0, 2.5, 0, 6, 0.12, 1.7), box(-2.9, 1.25, -0.7, 0.08, 2.5, 0.08), box(2.9, 1.25, -0.7, 0.08, 2.5, 0.08), box(0, 0.5, -0.45, 3.4, 0.08, 0.4)], [dark, metal, metal, C(0.2, 0.12, 0.06)]);
    case 'container': return mergeGeos([box(0, 1.3, 0, 2.44, 2.59, 6.06)], [C(0.25, 0.06, 0.03)]);
    default: return null;
  }
}

/** plane tree: trunk, branches and leaf cards */
export function treeGeometry(seed: number): { wood: THREE.BufferGeometry; leaves: THREE.BufferGeometry } {
  const R = rng(seed), wood: THREE.BufferGeometry[] = [new THREE.CylinderGeometry(0.1, 0.17, 3, 7).translate(0, 1.5, 0)], cards: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * 6.28 + R(), l = 1.6 + R();
    wood.push(new THREE.CylinderGeometry(0.03, 0.07, l, 5, 1, true).translate(0, l / 2, 0).rotateZ(0.5 + R() * 0.35).rotateY(a).translate(0, 2.7 + R() * 0.7, 0));
  }
  for (let i = 0; i < 62; i++) {
    const a = R() * 6.28, e = Math.acos(2 * R() - 1), r = Math.cbrt(R()) * 1.75, x = Math.sin(e) * Math.cos(a) * r, y = 4.7 + Math.cos(e) * r * 0.95, z = Math.sin(e) * Math.sin(a) * r, s = 0.85 + R() * 0.5;
    const g = new THREE.PlaneGeometry(s, s).rotateX(R() * 3).rotateY(R() * 6).translate(x, y, z), n = g.attributes.normal, l = Math.hypot(x, y - 4.4, z) || 1;
    for (let k = 0; k < 4; k++) n.setXYZ(k, x / l, (y - 4.4) / l, z / l);
    cards.push(g);
  }
  return { wood: mergeGeos(wood, wood.map(() => C(0.12, 0.1, 0.075))), leaves: mergeGeos(cards, cards.map(() => { const k = 0.7 + R() * 0.6; return C(0.10 * k, 0.17 * k, 0.05 * k); })) };
}
let leaf: THREE.Texture | null = null;
export function leafTexture(): THREE.Texture {
  if (leaf) return leaf;
  const { c, x } = canvas2d(256, 256), R = rng(4);
  x.clearRect(0, 0, 256, 256);
  for (let i = 0; i < 95; i++) {
    const a = R() * 6.28, r = Math.sqrt(R()) * 104, s = 13 + R() * 13, v = 150 + R() * 105;
    x.save(); x.translate(128 + Math.cos(a) * r, 128 + Math.sin(a) * r); x.rotate(R() * 6.28); x.fillStyle = `rgb(${v},${v},${v * 0.9})`; x.beginPath();
    for (let k = 0; k <= 10; k++) { const t = k / 10 * 6.28, q = s * (k & 1 ? 0.55 : 1); if (k) x.lineTo(Math.cos(t) * q, Math.sin(t) * q); else x.moveTo(q, 0); }
    x.fill(); x.restore();
  }
  leaf = new THREE.CanvasTexture(c); leaf.colorSpace = THREE.SRGBColorSpace; return leaf;
}

/** person ~1.75 m, faces +Z. aLimb: 0 torso, 1/2 arms, 3 legs, 4 head, 5 phone */
export function personGeometry(): THREE.BufferGeometry {
  const gs: THREE.BufferGeometry[] = [], id: number[] = [];
  const add = (g: THREE.BufferGeometry, i: number) => { const n = g.index ? g.toNonIndexed() : g; gs.push(n); for (let k = 0; k < n.attributes.position.count; k++) id.push(i, 0); };
  add(new THREE.CapsuleGeometry(0.165, 0.34, 2, 7).scale(1.12, 1, 0.72).translate(0, 1.2, 0), 0);
  for (const s of [-1, 1]) {
    add(new THREE.CylinderGeometry(0.095, 0.06, 0.9, 5, 1, true).translate(s * 0.095, 0.46, 0), 3);
    add(new THREE.BoxGeometry(0.1, 0.07, 0.25).translate(s * 0.1, 0.035, 0.05), 3);
    add(new THREE.CylinderGeometry(0.058, 0.036, 0.6, 5, 2).translate(s * 0.225, 1.1, 0), s > 0 ? 1 : 2);
  }
  add(new THREE.SphereGeometry(0.108, 7, 5).scale(0.92, 1.18, 1).translate(0, 1.64, 0), 4);
  add(new THREE.SphereGeometry(0.117, 7, 3, 0, 6.3, 0, 1.75).scale(0.96, 1.15, 1.03).translate(0, 1.665, -0.012), 0);
  add(new THREE.PlaneGeometry(0.075, 0.15).rotateX(Math.PI / 2 - 0.3).translate(0.225, 0.76, 0.03), 5);
  const g = mergeGeos(gs); g.setAttribute('aLimb', new THREE.Float32BufferAttribute(id, 2)); return g;
}
