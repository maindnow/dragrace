/** Race extras around the cars: loose objects, condensation, moving spectators. One owner, so the view only needs enter / update / draw / leave. */
import * as THREE from 'three';
import type { CarState, RacePhase } from '../core/types';
import { Aero, type AeroCar } from './aero';
import type { CarRig } from './car';
import { Debris, type Blast } from './debris';
import { on } from './features';
import type { Post } from './post';
import type { Preset } from './quality';
import type { Track } from './track';
import { Walkers } from './walkers';

export class Extras {
  debris: Debris | null = null; aero: Aero | null = null; walkers: Walkers | null = null; private wet = false;
  private ac: AeroCar[] = [0, 1].map(() => ({ on: false, x: 0, z: 0, v: 0, nitro: false, halfW: 1, height: 1.3, rear: 2.2, wing: new THREE.Vector3(), tyreX: 0.8, tyreZ: 1.4, tyreW: 0.25 }));
  private bl: Blast[] = [0, 1].map(() => ({ on: false, x: 0, z: 0, front: 2.2, rear: 2.2, v: 0, slip: 0, nitro: 0 }));
  constructor(private r: THREE.WebGLRenderer, private post: Post) { }
  async enter(scene: THREE.Scene, t: Track, q: Preset, cam: THREE.Camera): Promise<void> {
    this.leave(); this.wet = t.wet; const crowd = t.group.children.find((o) => o.name === 'crowd') as THREE.InstancedMesh | undefined; if (crowd) this.walkers = new Walkers(crowd);
    if (!on('particles')) return; if (q.debris > 0) { this.debris = new Debris(t.id, q.debris, undefined, t.distance); scene.add(this.debris.group); }
    this.aero = new Aero(this.post, q.aero); await Promise.all([this.aero.compile(this.r, cam), this.debris && Promise.race([this.debris.loaded, new Promise((f) => setTimeout(f, 1500))])]);  // behind the loading screen, but never wait long
  }
  reset() { this.debris?.reset(); this.aero?.reset(); this.walkers?.reset(); }
  update(dt: number, cars: readonly (CarRig | null)[], S: readonly (CarState | null)[], phase: RacePhase, camZ: number) {
    for (let i = 0; i < 2; i++) {
      const c = cars[i], s = S[i], a = this.ac[i], b = this.bl[i]; a.on = b.on = !!c && !!s && c.group.visible; if (!c || !s || !a.on) continue; const p = c.group.position, w = c.wheels[3];
      a.x = b.x = p.x; a.z = b.z = p.z; a.v = b.v = s.speed; a.nitro = s.nitroActive; a.halfW = c.dim.halfW; a.height = c.dim.height; a.rear = b.rear = c.dim.rear; b.front = c.dim.front; a.wing.copy(c.wing); a.tyreX = Math.abs(w.pos.x); a.tyreZ = w.pos.z; a.tyreW = w.w; b.slip = s.slip; b.nitro += ((s.nitroActive ? 1 : 0) - b.nitro) * Math.min(1, dt * 12);
    }
    this.debris?.update(dt, this.bl); this.aero?.update(dt, this.wet, this.ac); if (camZ > -110) this.walkers?.update(dt, phase === 'countdown' || phase === 'race');
  }
  get calls() { return this.aero?.calls ?? 0; }
  /** on top of the finished picture */
  draw(cam: THREE.Camera) { this.aero?.render(this.r, cam); }
  leave() { this.debris?.dispose(); this.debris = null; this.aero?.dispose(); this.aero = null; this.walkers = null; }
}
