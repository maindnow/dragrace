/** Load-time bakes (lamp irradiance map, street panorama, probe) and the two per-frame helper passes (shadow, planar reflection). */
import * as THREE from 'three';
import { G, L_BAKE, L_REFLECT, L_SHADOW } from './gl/shared';
import { REFL } from './gl/ground';

export interface Lamp { x: number; y: number; z: number; color: THREE.Vector3; power: number; /** 0 = bare, 1 = downward street lamp */ down?: number; /** size of an area source in m */ size?: number }

/** top-down irradiance of all static lamps, RGBA16F */
export class LightMap {
  rt: THREE.WebGLRenderTarget;
  constructor(private r: THREE.WebGLRenderer, public x0: number, public x1: number, public z0: number, public z1: number, w: number, h: number) {
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.rt.texture.colorSpace = THREE.NoColorSpace;
  }
  /** two: draw both faces. The map flips z, which turns the quads away from the camera: with one-sided quads the map stays black.
   *  The race looks were graded with that black map, so only the garage switches it on. */
  bake(lamps: Lamp[], two = false) {
    const { x0, x1, z0, z1 } = this; const g = new THREE.InstancedBufferGeometry(); const q = new THREE.PlaneGeometry(2, 2); g.index = q.index; g.setAttribute('position', q.attributes.position);
    const a = new Float32Array(lamps.length * 4), b = new Float32Array(lamps.length * 4);
    lamps.forEach((l, i) => { a.set([l.x, Math.max(l.y, 0.4), l.z, l.size ?? 0.2], i * 4); b.set([l.color.x * l.power, l.color.y * l.power, l.color.z * l.power, l.down ?? 0], i * 4); });
    g.setAttribute('aA', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('aB', new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = lamps.length;
    const m = new THREE.ShaderMaterial({ side: two ? THREE.DoubleSide : THREE.FrontSide,
      uniforms: { uX: { value: new THREE.Vector4(x0, z0, 1 / (x1 - x0), 1 / (z0 - z1)) } }, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      vertexShader: `attribute vec4 aA,aB; uniform vec4 uX; varying vec2 vQ; varying vec4 vC; varying vec2 vH; void main(){ float r=aA.y*3.4+aA.w*2.+4.; vQ=position.xy*r; vH=aA.yw; vC=aB; vec2 p=vec2(aA.x+vQ.x,aA.z+vQ.y); vec2 u=vec2((p.x-uX.x)*uX.z,(uX.y-p.y)*uX.w); gl_Position=vec4(u*2.-1.,0.,1.); }`,
      fragmentShader: `varying vec2 vQ; varying vec4 vC; varying vec2 vH; void main(){ float h=vH.x; float d2=dot(vQ,vQ)+h*h+vH.y*vH.y; float c=h/sqrt(d2); float s=mix(1.,smoothstep(.22,.75,c),vC.a); float R=h*3.4+vH.y*2.+4.; float e=smoothstep(R*R,R*R*.4,dot(vQ,vQ)); gl_FragColor=vec4(vC.rgb*c*s*e/d2,1.); }`,
    });
    const s = new THREE.Scene(), mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; s.add(mesh);
    const r = this.r, old = r.getRenderTarget(); r.setRenderTarget(this.rt); r.setClearColor(0x000000, 0); r.clear(); if (lamps.length) r.render(s, new THREE.Camera()); r.setRenderTarget(old); m.dispose(); g.dispose();
    this.bind();
  }
  bind() { G.uLightTex.value = this.rt.texture; G.uLightXf.value.set(this.x0, this.z0, 1 / (this.x1 - this.x0), 1 / (this.z0 - this.z1)); }
  dispose() { this.rt.dispose(); }
}

/** panorama atlas: row 0 left wall, row 1 right wall, row 2 looking up */
export class StreetStrip {
  rt: THREE.WebGLRenderTarget; static H = 24; static UP = 8;
  constructor(private r: THREE.WebGLRenderer, private z0: number, private z1: number, private halfW: number, w = 4096) {
    this.rt = new THREE.WebGLRenderTarget(w, 384, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    this.rt.texture.colorSpace = THREE.NoColorSpace; this.rt.texture.anisotropy = 1;
  }
  bake(scene: THREE.Scene, wallH = 24, upY = 8, upHalf = 12) {
    const r = this.r, L = this.z0 - this.z1, zc = (this.z0 + this.z1) / 2, old = r.getRenderTarget(), ac = r.autoClear;
    const cam = new THREE.OrthographicCamera(); cam.layers.set(L_BAKE); cam.near = 0.1; cam.far = 90;
    r.autoClear = false; const den = G.uFog.value.x; G.uStripUp.value.w = 0; r.setClearColor(0, 0); r.setRenderTarget(this.rt); this.rt.scissorTest = false; r.clear(); 
    const shot = (row: number, dir: number, up: THREE.Vector3, halfV: number, y: number) => {
      // image x runs with decreasing z for the left wall and the roof, increasing for the right wall (undone in stripS)
      cam.left = -L / 2; cam.right = L / 2; cam.top = halfV; cam.bottom = -halfV; cam.position.set(0, y, zc); cam.up.copy(up);
      if (dir === 2) cam.lookAt(0, y + 1, zc); else cam.lookAt(dir === 0 ? -1 : 1, y, zc);
      cam.updateMatrixWorld(); cam.updateProjectionMatrix();
      G.uOrtho.value.set(dir === 0 ? 1 : dir === 1 ? -1 : 0, dir === 2 ? -1 : 0, 0, 1);
      this.rt.viewport.set(0, row * 128, this.rt.width, 128); this.rt.scissor.set(0, row * 128, this.rt.width, 128); this.rt.scissorTest = true; r.setRenderTarget(this.rt); r.render(scene, cam);
    };
    shot(0, 0, new THREE.Vector3(0, 1, 0), wallH / 2, wallH / 2);
    shot(1, 1, new THREE.Vector3(0, 1, 0), wallH / 2, wallH / 2);
    shot(2, 2, new THREE.Vector3(1, 0, 0), upHalf, 1.6);
    G.uOrtho.value.set(0, 0, 0, 0); G.uFog.value.x = den; r.autoClear = ac; this.rt.scissorTest = false; this.rt.viewport.set(0, 0, this.rt.width, 384); r.setRenderTarget(old);
    G.uStrip.value = this.rt.texture; G.uStripXf.value.set(this.z0, 1 / L, wallH, this.halfW); G.uStripUp.value.set(upY, upHalf, 1, 1);
  }
  static off() { G.uStripUp.value.w = 0; }
  dispose() { this.rt.dispose(); }
}

/** one shadow map, orthographic around the player's car; light direction may change every frame */
export class KeyShadow {
  rt: THREE.WebGLRenderTarget; cam = new THREE.OrthographicCamera(-7, 7, 7, -7, 1, 40); private m: THREE.ShaderMaterial; private bias = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
  private t = new THREE.Vector3();
  constructor(private r: THREE.WebGLRenderer, size: number) {
    this.rt = new THREE.WebGLRenderTarget(size, size, { format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    const d = new THREE.DepthTexture(size, size, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; this.rt.depthTexture = d;
    this.m = new THREE.ShaderMaterial({ name: 'shadow', side: THREE.DoubleSide, vertexShader: `void main(){ vec4 p=vec4(position,1.); 
      #ifdef USE_INSTANCING
        p=instanceMatrix*p;
      #endif
      gl_Position=projectionMatrix*modelViewMatrix*p; }`, fragmentShader: `void main(){ gl_FragColor=vec4(1.); }` });
    this.m.polygonOffset = true; this.m.polygonOffsetFactor = 1.5; this.m.polygonOffsetUnits = 4;
    this.cam.layers.set(L_SHADOW); G.uShMap.value = d; G.uShP.value.set(1 / size, 2.2, 1, 0);
  }
  render(scene: THREE.Scene, center: THREE.Vector3, half: number) {
    const c = this.cam, d = G.uKeyDir.value; c.left = c.bottom = -half; c.right = c.top = half; c.position.copy(center).addScaledVector(d, 20); c.up.set(0, 0, -1); c.lookAt(this.t.copy(center)); c.updateMatrixWorld(); c.updateProjectionMatrix();
    const r = this.r, bg = scene.background, om = scene.overrideMaterial; scene.background = null; scene.overrideMaterial = this.m; r.setRenderTarget(this.rt); r.clear(); r.render(scene, c); scene.overrideMaterial = om; scene.background = bg;
    G.uShMat.value.multiplyMatrices(this.bias, c.projectionMatrix).multiply(c.matrixWorldInverse);
  }
  dispose() { this.rt.depthTexture?.dispose(); this.rt.dispose(); this.m.dispose(); if (G.uShMap.value === this.rt.depthTexture) { G.uShP.value.z = 0; } }
}

/** mirrored render at y = 0 */
export class PlanarReflection {
  rt: THREE.WebGLRenderTarget; cam = new THREE.PerspectiveCamera(); private bias = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
  private p = new THREE.Vector3(); private f = new THREE.Vector3(); private u = new THREE.Vector3();
  constructor(private r: THREE.WebGLRenderer, w: number, h: number, float11: boolean) {
    this.rt = new THREE.WebGLRenderTarget(Math.max(8, w | 0), Math.max(8, h | 0), { ...(float11 ? { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat } : { type: THREE.HalfFloatType }), generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    this.rt.texture.colorSpace = THREE.NoColorSpace; REFL.uRefl.value = this.rt.texture; REFL.uReflOn.value = 1; this.cam.layers.set(L_REFLECT);
  }
  render(scene: THREE.Scene, main: THREE.PerspectiveCamera) {
    const c = this.cam, e = main.matrixWorld.elements; this.p.setFromMatrixPosition(main.matrixWorld); if (this.p.y < 0.02) return;
    this.f.set(-e[8], e[9], -e[10]); this.u.set(e[4], -e[5], e[6]);
    c.position.set(this.p.x, -this.p.y, this.p.z); c.up.copy(this.u); c.lookAt(this.p.x + this.f.x, -this.p.y + this.f.y, this.p.z + this.f.z); c.updateMatrixWorld(); c.projectionMatrix.copy(main.projectionMatrix); c.projectionMatrixInverse.copy(main.projectionMatrixInverse);
    const r = this.r; r.setRenderTarget(this.rt); r.clear(); r.render(scene, c);
    REFL.uReflM.value.multiplyMatrices(this.bias, c.projectionMatrix).multiply(c.matrixWorldInverse);
  }
  dispose() { this.rt.dispose(); REFL.uReflOn.value = 0; }
}
