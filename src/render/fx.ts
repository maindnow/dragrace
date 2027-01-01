/** Particles and light effects: lit tyre smoke, spray, exhaust haze, sparks, rain, exhaust flames, headlight beams, lens glares. No allocations per frame. */
import * as THREE from 'three';
import { G, L_REFLECT, NOISE, mat } from './gl/shared';
import { beamMaterial } from './gl/worldMaterials';

function quadInst(attrs: [string, number][], n: number) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const arr = attrs.map(([name, k]) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * k), k); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; });
  g.instanceCount = 0; return { g, arr };
}
export const enum Kind { Smoke, Spray, Haze, Nitro }

export class Smoke {
  mesh: THREE.Mesh; private n = 0; private head = 0; private d: Float32Array; private A: THREE.InstancedBufferAttribute; private B: THREE.InstancedBufferAttribute; private g: THREE.InstancedBufferGeometry; private static S = 14;
  constructor(tex: THREE.Texture, private max: number) {
    this.d = new Float32Array(max * Smoke.S); const { g, arr } = quadInst([['iA', 4], ['iB', 4]], max); this.g = g;[this.A, this.B] = arr;
    this.mesh = new THREE.Mesh(g, mat({
      name: 'smoke', blend: 'premul', u: { uT: { value: tex } },
      vs: `attribute vec4 iA,iB; varying vec2 vU; varying vec4 vC; varying vec3 vP; varying vec3 vL; varying vec3 vK; varying vec2 vR; uniform sampler2D uLightTex; uniform vec4 uLightXf; uniform float uLightI;
        void main(){ float a=iB.x; vec2 r=vec2(cos(a),sin(a)); vR=r; vec2 q=vec2(position.x*r.x-position.y*r.y,position.x*r.y+position.y*r.x);
        vec4 v=viewMatrix*vec4(iA.xyz,1.); v.xy+=q*iA.w; float k=iB.w; vU=(position.xy*.5+.5+vec2(mod(k,2.),floor(k/2.)))*.5; vP=iA.xyz; vC=vec4(iB.z,0.,0.,iB.y);
        vL=textureLod(uLightTex,vec2((iA.x-uLightXf.x)*uLightXf.z,(uLightXf.y-iA.z)*uLightXf.w),0.).rgb*uLightI; vK=(viewMatrix*vec4(0.,1.,0.,0.)).xyz; 
        float nf=smoothstep(.55,1.7,-v.z/max(iA.w,.35))*mix(.3,1.,smoothstep(3.,8.,-v.z)); vC.a*=nf; if(nf<=.001) v.z=10.; gl_Position=projectionMatrix*v; }`,
      fs: `varying vec2 vU; varying vec4 vC; varying vec3 vP; varying vec3 vL; varying vec3 vK; varying vec2 vR; uniform sampler2D uT; uniform samplerCube uEnv; uniform vec4 uEnvP; uniform vec4 uCarP[2],uCarD[2]; uniform vec3 uTail[2],uFlash[2],uNeon[2]; uniform vec3 uFogC;
        void main(){ vec4 t=texture2D(uT,vU); vec2 n=t.rg*2.-1.; n=vec2(n.x*vR.x-n.y*vR.y,n.x*vR.y+n.y*vR.x); vec3 N=normalize(vec3(n,.65)); float up=dot(N,vK)*.5+.5; float a=t.a*vC.a;
        vec3 l=vL*1.05*(.35+1.0*up)+textureLod(uEnv,vec3(0.,1.,0.),uEnvP.x).rgb*uEnvP.z+vec3(.030,.034,.042);
        for(int i=0;i<2;i++){ if(uCarP[i].w<.5) continue; vec3 q=vP-uCarP[i].xyz-vec3(0.,.6,uCarD[i].z); float d=dot(q,q); l+=min(uTail[i]*.06,vec3(.10))/(1.+d*2.2)+min(uFlash[i]*.8,vec3(1.2))/(1.+d*1.6)+uNeon[i]*.06/(1.+d*1.4); }
        vec3 c=vec3(.74,.75,.78)*l*mix(.55,1.05,t.b)*vC.x; gl_FragColor=vec4(c*a,a); }`,
    }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 20;
  }
  spawn(x: number, y: number, z: number, vx: number, vy: number, vz: number, size: number, grow: number, life: number, alpha: number, bright: number) {
    const i = this.head * Smoke.S, d = this.d; this.head = (this.head + 1) % this.max; this.n = Math.min(this.n + 1, this.max);
    d[i] = x; d[i + 1] = y; d[i + 2] = z; d[i + 3] = vx; d[i + 4] = vy; d[i + 5] = vz; d[i + 6] = size; d[i + 7] = grow; d[i + 8] = 0; d[i + 9] = life; d[i + 10] = alpha; d[i + 11] = bright; d[i + 12] = Math.random() * 6.28; d[i + 13] = (Math.random() * 4) | 0;
  }
  update(dt: number) {
    const d = this.d, a = this.A.array as Float32Array, b = this.B.array as Float32Array; let k = 0; const drag = Math.exp(-dt * 1.6);
    for (let p = 0; p < this.n; p++) {
      const i = p * Smoke.S; if (d[i + 8] >= d[i + 9]) continue; d[i + 8] += dt; const t = d[i + 8] / d[i + 9]; if (t >= 1) continue;
      d[i + 3] *= drag; d[i + 4] *= drag; d[i + 5] *= drag; d[i] += d[i + 3] * dt; d[i + 1] += d[i + 4] * dt; d[i + 2] += d[i + 5] * dt; d[i + 6] += d[i + 7] * dt * (1 - t * 0.6);
      const s = d[i + 6]; a[k * 4] = d[i]; a[k * 4 + 1] = Math.max(d[i + 1], s * 0.45); a[k * 4 + 2] = d[i + 2]; a[k * 4 + 3] = s;
      b[k * 4] = d[i + 12] + t * (d[i + 13] - 1.5) * 0.9; b[k * 4 + 1] = d[i + 10] * Math.min(1, t * 9) * (1 - t) * (1 - t); b[k * 4 + 2] = d[i + 11]; b[k * 4 + 3] = d[i + 13]; k++;
    }
    this.g.instanceCount = k; this.mesh.visible = k > 0; if (k) { this.A.clearUpdateRanges(); this.A.addUpdateRange(0, k * 4); this.B.clearUpdateRanges(); this.B.addUpdateRange(0, k * 4); this.A.needsUpdate = this.B.needsUpdate = true; }
  }
  /** living puffs */
  get count() { return this.g.instanceCount; }
  clear() { this.n = 0; this.head = 0; this.d.fill(0); this.g.instanceCount = 0; }
  dispose() { this.g.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}

export class Sparks {
  mesh: THREE.Mesh; private d: Float32Array; private head = 0; private g: THREE.InstancedBufferGeometry; private A: THREE.InstancedBufferAttribute; private B: THREE.InstancedBufferAttribute;
  constructor(private max = 96) {
    this.d = new Float32Array(max * 8); const { g, arr } = quadInst([['iA', 4], ['iB', 4]], max); this.g = g;[this.A, this.B] = arr;
    this.mesh = new THREE.Mesh(g, mat({ name: 'spark', blend: 'add', vs: `attribute vec4 iA,iB; varying float vK; varying float vX; void main(){ vec4 a=viewMatrix*vec4(iA.xyz,1.),b=viewMatrix*vec4(iA.xyz-iB.xyz*.035,1.); vec4 m=mix(b,a,position.x*.5+.5); vec2 d=normalize(a.xy/-a.z-b.xy/-b.z+1e-5); m.xy+=vec2(-d.y,d.x)*position.y*(.0014-.0011*m.z*.3); vK=iA.w*smoothstep(1.2,3.,-m.z); vX=position.x*.5+.5; gl_Position=projectionMatrix*m; }`, fs: `varying float vK; varying float vX; void main(){ vec3 c=mix(vec3(1.,.28,.04),vec3(1.,.85,.55),vK)*vK*8.*vX; gl_FragColor=vec4(c,1.); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 22;
  }
  burst(x: number, y: number, z: number, n: number, vz: number, spread = 3) { for (let k = 0; k < n; k++) { const i = this.head * 8, d = this.d; this.head = (this.head + 1) % this.max; d[i] = x; d[i + 1] = y; d[i + 2] = z; d[i + 3] = (Math.random() - 0.5) * spread; d[i + 4] = Math.random() * spread * 0.8; d[i + 5] = vz + (Math.random() - 0.2) * spread * 1.6; d[i + 6] = 0; d[i + 7] = 0.25 + Math.random() * 0.55; } }
  update(dt: number) {
    const d = this.d, a = this.A.array as Float32Array, b = this.B.array as Float32Array; let k = 0;
    for (let p = 0; p < this.max; p++) { const i = p * 8; if (d[i + 6] >= d[i + 7]) continue; d[i + 6] += dt; d[i + 4] -= 9.8 * dt; d[i] += d[i + 3] * dt; d[i + 1] += d[i + 4] * dt; d[i + 2] += d[i + 5] * dt; if (d[i + 1] < 0.01) { d[i + 1] = 0.01; d[i + 4] *= -0.4; } a[k * 4] = d[i]; a[k * 4 + 1] = d[i + 1]; a[k * 4 + 2] = d[i + 2]; a[k * 4 + 3] = Math.max(0, 1 - d[i + 6] / d[i + 7]); b[k * 4] = d[i + 3]; b[k * 4 + 1] = d[i + 4]; b[k * 4 + 2] = d[i + 5]; k++; }
    this.g.instanceCount = k; this.mesh.visible = k > 0; if (k) this.A.needsUpdate = this.B.needsUpdate = true;
  }
  clear() { this.d.fill(0); this.g.instanceCount = 0; }
  dispose() { this.g.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}

/** rain: vertex shader only, wraps in a box in front of the camera, streaks follow the relative speed */
export class Rain {
  mesh: THREE.Mesh; vel = new THREE.Vector3(); private g: THREE.InstancedBufferGeometry;
  /** roof: no drops behind this z (tunnel) */
  constructor(n: number, roof = 1e9) {
    const { g, arr } = quadInst([['iA', 4]], n); this.g = g; const a = arr[0].array as Float32Array; for (let i = 0; i < a.length; i++) a[i] = Math.random(); g.instanceCount = n;
    this.mesh = new THREE.Mesh(g, mat({ name: 'rain', blend: 'add', u: { uVel: { value: this.vel }, uRoof: { value: roof } }, vs: `attribute vec4 iA; uniform vec3 uVel; uniform float uRoof; uniform float uTime; uniform sampler2D uLightTex; uniform vec4 uLightXf; varying vec3 vL; varying vec2 vQ;
      void main(){ vec3 B=vec3(22.,11.,26.); vec3 v=vec3(.6,-9.5,.4); vec3 p=iA.xyz*B+v*uTime*(.8+.4*iA.w); vec3 c=cameraPosition+vec3(0.,1.5,0.); p=c+mod(p-c,B)-B*.5; vec3 rel=v-uVel; 
      vec4 a=viewMatrix*vec4(p,1.),b=viewMatrix*vec4(p-rel*.028,1.); vec4 m=mix(b,a,position.x*.5+.5); vec2 d=normalize(a.xy-b.xy+vec2(1e-4)); m.xy+=vec2(-d.y,d.x)*position.y*(.0022+.0011*-m.z*.5);
      vL=textureLod(uLightTex,vec2((p.x-uLightXf.x)*uLightXf.z,(uLightXf.y-p.z)*uLightXf.w),0.).rgb*.05+vec3(.010,.012,.016); vL*=smoothstep(.3,1.5,-a.z)*step(0.,p.y)*step(p.z,uRoof); vQ=position.xy; gl_Position=projectionMatrix*m; }`,
      fs: `varying vec3 vL; varying vec2 vQ; void main(){ gl_FragColor=vec4(vL*(1.-abs(vQ.y))*(1.-vQ.x*vQ.x),1.); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 25;
  }
  dispose() { this.g.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}

/** metres; the composite shader uses the same formula */
export const flameLength = (heat: number, blue: number, press: number) => 0.32 * heat + blue * (0.70 + 0.55 * press);
/** flames + beams + glares of one car */
export class CarFx {
  /** exhaust ends in car space, strengths for the post pass which draws the visible flames after the motion blur */
  readonly tips: THREE.Vector3[] = []; get heat() { return this.fu.uI.value as number; } get blue() { return this.fu.uN.value as number; }
  /** nitro pressure 0…1: spacing and brightness of the shock diamonds, length of the blue flame */
  press = 0; get length() { return flameLength(this.heat, this.blue, this.press); }
  flame: THREE.Mesh; beam: THREE.Mesh; private fu: Record<string, THREE.IUniform>; private flash = 0; private nitro = 0;
  constructor(parent: THREE.Object3D, body: THREE.Object3D, nodes: Record<string, THREE.Vector3>, dim: { front: number; rear: number; halfW: number }) {
    // one camera facing tapered capsule per exhaust, +Z = backwards; this mesh is only seen by the planar reflection
    const pos: number[] = [], uv: number[] = [], idx: number[] = []; let k = 0;
    const single = nodes.exhaust_L.distanceTo(nodes.exhaust_R) < 0.05;
    for (const e of single ? [nodes.exhaust_L] : [nodes.exhaust_L, nodes.exhaust_R]) {
      this.tips.push(new THREE.Vector3(e.x, e.y, Math.max(e.z, dim.rear - 0.12)));
      for (const [s, t] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) { pos.push(e.x, e.y, Math.max(e.z, dim.rear - 0.12)); uv.push(s, t); } idx.push(k, k + 1, k + 2, k, k + 2, k + 3); k += 4;
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    this.fu = { uI: { value: 0 }, uN: { value: 0 }, uP: { value: 0 } };
    this.flame = new THREE.Mesh(g, mat({ name: 'flame', blend: 'add', side: THREE.DoubleSide, u: this.fu,
      vs: `varying vec2 vQ; varying float vL; uniform float uN,uI,uP; void main(){ float len=.32*uI+uN*(.70+.55*uP), r=.17; vec4 a=modelViewMatrix*vec4(position,1.), b=modelViewMatrix*vec4(position+vec3(0.,0.,len),1.);
        vec2 pa=a.xy/-a.z, pb=b.xy/-b.z, d=(pb-pa)*-a.z; float l=length(d); d=l>1e-3?d/l:vec2(0.,1.); vec2 n=vec2(-d.y,d.x);
        float s=mix(-r,l+r,uv.y); vL=l; vQ=vec2(uv.x*r,s); vec4 v=a; v.xy+=d*s+n*uv.x*r; gl_Position=projectionMatrix*v; }`,
      fs: `varying vec2 vQ; varying float vL; uniform float uI,uN,uTime; ${NOISE} void main(){ float t=clamp(vQ.y/max(vL,.02),0.,1.); float fl=.92+.16*(vnoise(vec2(t*4.-uTime*22.,uTime*9.))-.5);
        float w=mix(.055,.014,t)*fl; vec2 q=vec2(vQ.x,vQ.y-t*vL); float d=length(q); float edge=smoothstep(.17,.10,d);
        float halo=exp(-d*d/(w*w*3.2))*(1.-.55*t), core=exp(-d*d/(w*w*.40))*pow(1.-t,1.4);
        vec3 c=uN*(vec3(.07,.22,1.)*2.6*halo+vec3(.55,.80,1.)*7.*core)+uI*(vec3(1.,.27,.04)*2.4*halo+vec3(1.,.72,.34)*5.*core); c*=edge; if(max(c.r,c.b)<.10) discard; gl_FragColor=vec4(c,1.); }` }));
    this.flame.frustumCulled = false;
    this.flame.renderOrder = 21; this.flame.visible = false; this.flame.layers.set(L_REFLECT); body.add(this.flame);
    // two open cones along -Z
    const bg: THREE.BufferGeometry[] = []; for (const n of [nodes.headlight_L, nodes.headlight_R]) { const c = new THREE.CylinderGeometry(0.09, 1.5, 7.5, 20, 1, true); const u = c.attributes.uv; for (let i = 0; i < u.count; i++) u.setY(i, 1 - u.getY(i)); c.translate(0, -3.75, 0); c.rotateX(Math.PI / 2 - 0.02 + Math.PI); c.scale(1, 0.72, 1); c.translate(n.x, n.y, Math.max(n.z, -dim.front) - 0.02); bg.push(c); }
    const p2 = new THREE.BufferGeometry(); const cat = (name: string, s: number) => { const a = new Float32Array(bg.reduce((q, b) => q + b.attributes[name].array.length, 0)); let o = 0; for (const b of bg) { a.set(b.attributes[name].array as Float32Array, o); o += b.attributes[name].array.length; } p2.setAttribute(name, new THREE.BufferAttribute(a, s)); }; cat('position', 3); cat('normal', 3); cat('uv', 2);
    const n0 = bg[0].attributes.position.count, ii: number[] = []; bg.forEach((b, q) => { for (let i = 0; i < b.index!.count; i++) ii.push(b.index!.getX(i) + q * n0); }); p2.setIndex(ii);
    this.beam = new THREE.Mesh(p2, beamMaterial()); this.beam.renderOrder = 19; body.add(this.beam); void parent;
  }
  backfire(k = 1) { this.flash = Math.max(this.flash, k); }
  /** returns flash strength for the lighting */
  update(dt: number, nitro: boolean, head: THREE.Vector3, beamGain: number, left = 1): number {
    // the bottle loses pressure while it empties; a short surge when the valve opens
    if (nitro) { const p = 0.35 + 0.65 * Math.min(1, left) + 0.25 * (1 - this.nitro); this.press += (p - this.press) * Math.min(1, dt * 14); } else this.press *= Math.exp(-dt * 5);
    this.flash *= Math.exp(-dt * 11); if (this.flash < 0.02) this.flash = 0; this.nitro += ((nitro ? 1 : 0) - this.nitro) * Math.min(1, dt * 16); if (this.nitro < 0.01) this.nitro = 0;
    const j = 0.8 + 0.2 * Math.sin(G.uTime.value * 77) * Math.sin(G.uTime.value * 41); this.fu.uI.value = this.flash * j; this.fu.uN.value = this.nitro * j; this.fu.uP.value = this.press; this.flame.visible = this.flash > 0 || this.nitro > 0;
    (this.beam.material as THREE.ShaderMaterial).uniforms.uC.value.copy(head).multiplyScalar(0.16 * beamGain); this.beam.visible = beamGain > 0; return this.flash;
  }
  dispose() { for (const m of [this.flame, this.beam]) { m.removeFromParent(); m.geometry.dispose(); (m.material as THREE.Material).dispose(); } }
}

/** star shaped glares for lamps that face the camera */
export class Glares {
  mesh: THREE.Mesh; private A: THREE.InstancedBufferAttribute; private B: THREE.InstancedBufferAttribute; private g: THREE.InstancedBufferGeometry; private k = 0;
  constructor(private max = 16) {
    const { g, arr } = quadInst([['iA', 4], ['iB', 4]], max); this.g = g;[this.A, this.B] = arr;
    this.mesh = new THREE.Mesh(g, mat({ name: 'glare', blend: 'add', vs: `attribute vec4 iA,iB; varying vec2 vQ; varying vec3 vC; void main(){ vec4 v=viewMatrix*vec4(iA.xyz,1.); v.xyz*=1.-.12/max(length(v.xyz),.2); v.xy+=position.xy*iA.w; vQ=position.xy; vC=iB.rgb; gl_Position=projectionMatrix*v; }`,
      fs: `varying vec2 vQ; varying vec3 vC; void main(){ float r=length(vQ); float a=exp(-r*r*14.)*.6+exp(-abs(vQ.y)*30.)*exp(-vQ.x*vQ.x*7.)*.30; a*=smoothstep(1.,.6,r); gl_FragColor=vec4(vC*a,1.); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 23;
  }
  begin() { this.k = 0; }
  add(x: number, y: number, z: number, size: number, c: THREE.Vector3, i: number) { if (this.k >= this.max || i < 0.01) return; const k = this.k++ * 4, a = this.A.array as Float32Array, b = this.B.array as Float32Array; a[k] = x; a[k + 1] = y; a[k + 2] = z; a[k + 3] = size; b[k] = c.x * i; b[k + 1] = c.y * i; b[k + 2] = c.z * i; }
  end() { this.g.instanceCount = this.k; this.mesh.visible = this.k > 0; this.A.needsUpdate = this.B.needsUpdate = true; }
  dispose() { this.g.dispose(); (this.mesh.material as THREE.Material).dispose(); this.mesh.removeFromParent(); }
}
