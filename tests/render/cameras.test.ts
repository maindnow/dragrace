import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { GarageCam } from '../../src/render/cameras';

describe('garage camera', () => {
  const dim = { halfW: 0.95, height: 1.3, front: 2.2, rear: 2.2 };
  /** distance to the car after a pinch in px, spread over some move events */
  const dist = (px: number) => { const c = new GarageCam(), cam = new THREE.PerspectiveCamera(); c.set('front'); c.jump(); for (let i = 0; i < 10; i++) c.orbit(0, 0, px / 10); c.jump(); c.update(1e-6, cam, dim); return Math.hypot(cam.position.x, cam.position.z + 0.77); };
  it('pinch zoom is measured in px and does not jump to the limits', () => {
    const d = dist(0); expect(dist(20) / d).toBeGreaterThan(0.88); expect(dist(20)).toBeLessThan(d); expect(dist(-20) / d).toBeLessThan(1.12); expect(dist(-20)).toBeGreaterThan(d); expect(dist(400) / d).toBeGreaterThan(0.55);
  });
});
