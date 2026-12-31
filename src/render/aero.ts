/**
 * Condensation that travels with the cars: trailing vortices of the rear wing, spray vortices behind the rear tyres, vapour burst when nitro fires in the rain.
 * Drawn after the composite pass (like the exhaust flames), because motion blur would smear everything outside the car boxes. Occlusion comes from the scene depth.
 */
import * as THREE from 'three';
import { NOISE, mat } from './gl/shared';
import type { Post } from './post';

/** state of one car, filled by the owner every frame */
export interface AeroCar { on: boolean; x: number; z: number; v: number; nitro: boolean; halfW: number; height: number; rear: number; /** half span, height, z of the wing tips; x = 0 without a wing */ wing: THREE.Vector3; tyreX: number; tyreZ: number; tyreW: number }

const N = 8, SEG = 22, ARC = 22, LEN = 6;
const LIT = /* glsl */`uniform sampler2D uLightTex; uniform vec4 uLightXf; uniform float uLightI; uniform samplerCube uEnv; uniform vec4 uEnvP; uniform vec4 uCarP[2],uCarD[2]; uniform vec3 uTail[2],uFlash[2],uNeon[2];
vec3 fogLight(vec3 P){ vec3 l=textureLod(uLightTex,vec2((P.x-uLightXf.x)*uLightXf.z,(uLightXf.y-P.z)*uLightXf.w),0.).rgb*uLightI*.62+textureLod(uEnv,vec3(0.,1.,0.),uEnvP.x).rgb*uEnvP.z*1.3+vec3(.055,.062,.078);
  for(int i=0;i<2;i++){ if(uCarP[i].w<.5) continue; vec3 q=P-uCarP[i].xyz-vec3(0.,.55,uCarD[i].z+.2); float d=dot(q,q); l+=min(uTail[i]*.10,vec3(.16))/(1.+d*2.)+min(uFlash[i]*.9,vec3(1.3))/(1.+d*2.4)+uNeon[i]*.04/(1.+d*2.); } return l; }`;
const OUT = /* glsl */`uniform sampler2D tDepth; uniform vec2 uNF, uPxC; uniform float uExp;
float gapTo(float z){ float d=texture2D(tDepth,gl_FragCoord.xy*uPxC).r; return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x))-z; }
vec3 film(vec3 c){ c*=uExp*1.35; c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14); return pow(clamp(c,0.,1.),vec3(1./2.2)); }`;

export class Aero {
  private scene = new THREE.Scene(); private trails: THREE.Mesh; private burst: THREE.Mesh; private to = Array.from({ length: N }, () => new THREE.Vector4()); private tp = Array.from({ length: N }, () => new THREE.Vector4()); private vp = [new THREE.Vector4(), new THREE.Vector4()]; private vd = [new THREE.Vector4(1, 1, 1, 0), new THREE.Vector4(1, 1, 1, 0)];
  private px = new THREE.Vector2(); private age = [9, 9]; private was = [false, false]; private str = new Float32Array(N); private size = new THREE.Vector2(); private primed = false;
  constructor(private post: Post, /** 1 wing trails, 2 also spray and burst */ private level: number) {
    const u = { tDepth: post.u.tDepth, uNF: post.u.uNF, uExp: post.u.uExp, uPxC: { value: this.px } };
    // x = 0…1 along the trail, y = side, z = trail index
    const pos: number[] = [], idx: number[] = []; for (let t = 0; t < N; t++) for (let i = 0; i <= SEG; i++) { const k = pos.length / 3; pos.push(i / SEG, -1, t, i / SEG, 1, t); if (i < SEG) idx.push(k, k + 1, k + 3, k, k + 3, k + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    this.trails = new THREE.Mesh(g, mat({ name: 'vortex', blend: 'premul', side: THREE.DoubleSide, depthTest: false, u: { ...u, uTO: { value: this.to }, uTP: { value: this.tp } },
      vs: `uniform vec4 uTO[${N}],uTP[${N}]; varying vec2 vQ; varying vec4 vC; varying float vZ,vK,vT; ${LIT}
        void main(){ int i=int(position.z+.5); vec4 o=uTO[i],p=uTP[i]; float s=position.x*position.x*.7+position.x*.3, L=p.x*s, ty=step(1.5,abs(p.w)), sg=sign(p.w);
          if(o.w<.01){ gl_Position=vec4(2.,2.,2.,1.); return; }
          // al: hidden when seen end-on, where a ribbon would show its facets. Wing: rolls inwards and sinks; tyre: thrown up, then falls and spreads outwards
          vec3 P=o.xyz+mix(vec3(-sg*.10*s*L*.25,-.055*L,L),vec3(sg*.13*L,.62*s*(1.-s)*p.x*.32,L),ty); float r=mix(p.y,p.z,sqrt(s));
          vec3 a=(viewMatrix*vec4(P,1.)).xyz, t=mat3(viewMatrix)*vec3(0.,0.,1.); vec3 n=cross(t,a); float nl=length(n), al=smoothstep(.05,.24,nl/max(length(a),.01)); n/=max(nl,1e-3); a+=n*position.y*r; vQ=vec2(L,position.y); vZ=-a.z; vK=p.w*3.7+float(i); vT=ty;
          float f=o.w*smoothstep(0.,mix(.02,.10,ty),s)*(1.-s)*mix(1.,1.-s,ty)*smoothstep(.45,1.5,-a.z)*al; vC=vec4(fogLight(P),f); gl_Position=projectionMatrix*vec4(a,1.); }`,
      fs: `varying vec2 vQ; varying vec4 vC; varying float vZ,vK,vT; uniform float uTime; ${NOISE} ${OUT}
        void main(){ if(vC.a<.004) discard; float L=vQ.x, v=vQ.y, ty=vT, a;
          // two strands wound around each other
          float ph=L*mix(4.6,3.2,ty)-uTime*mix(22.,34.,ty)+vK*1.9, op=mix(smoothstep(0.,1.6,L),1.,ty), c=cos(ph)*.42*op, s=sin(ph), w=mix(.24,.34,ty);
          float g1=exp(-(v-c)*(v-c)/(w*w))*(.62+.38*s), g2=exp(-(v+c)*(v+c)/(w*w))*(.62-.38*s), core=exp(-v*v*5.);
          float n=vnoise(vec2(L*2.6-uTime*21.,v*1.3+vK*7.)), n2=vnoise(vec2(L*8.-uTime*55.,v*3.+vK*3.));
          a=mix((g1+g2)*.95+core*mix(.75,.30,op),(g1+g2)*.55+core*.62,ty)*mix(.60+.75*n,.25+1.25*n*(.55+.9*n2),ty)*smoothstep(1.,.55,abs(v));
          a=min(a,1.)*vC.a*smoothstep(-.02,mix(.12,.5,ty),gapTo(vZ)); gl_FragColor=vec4(film(vC.rgb*(.8+.45*max(g1,g2)))*a,a); }` }));
    this.trails.frustumCulled = false; this.scene.add(this.trails);
    // burst: thin half cone that leaves the roof line and opens backwards. x = 0…1 around the car, y = 0…1 along it, z = car
    const bp: number[] = [], bi: number[] = []; for (let c = 0; c < 2; c++) for (let i = 0; i <= ARC; i++) for (let j = 0; j <= LEN; j++) { const k = bp.length / 3; bp.push(i / ARC, j / LEN, c); if (i < ARC && j < LEN) bi.push(k, k + 1, k + LEN + 2, k, k + LEN + 2, k + LEN + 1); }
    const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(bp, 3)); b.setIndex(bi);
    this.burst = new THREE.Mesh(b, mat({ name: 'vapour', blend: 'premul', side: THREE.DoubleSide, depthTest: false, u: { ...u, uVP: { value: this.vp }, uVD: { value: this.vd } },
      vs: `uniform vec4 uVP[2],uVD[2]; varying vec4 vC; varying float vZ; varying vec4 vQ; varying vec3 vN2,vP2; ${LIT}
        void main(){ int c=int(position.z+.5); vec4 o=uVP[c],D=uVD[c]; float t=o.w; if(t>=1.||t<=0.){ gl_Position=vec4(2.,2.,2.,1.); return; }
          float an=mix(-.25,3.39,position.x), u=position.y, e=1.-(1.-t)*(1.-t), len=1.7+.9*e, slope=.16+.20*e; float g=.03+u*u*len*slope*1.25;
          vec3 dir=normalize(vec3(cos(an)/D.x,sin(an)/(D.y-.30),0.)); vec3 P=vec3(o.x+cos(an)*(D.x*.97+g), .30+sin(an)*(D.y-.30+g), o.z+D.z*.12+u*len+e*.35); P.y=max(P.y,.03);
          vN2=normalize(vec3(dir.xy,-slope)); vP2=P; vec4 v=viewMatrix*vec4(P,1.); vZ=-v.z; vQ=vec4(an,u,t,float(c));
          vC=vec4(fogLight(P),D.w*smoothstep(0.,.08,t)*pow(1.-t,1.6)*smoothstep(.8,2.4,-v.z)); gl_Position=projectionMatrix*v; }`,
      fs: `varying vec4 vC; varying float vZ; varying vec4 vQ; varying vec3 vN2,vP2; uniform float uTime; ${NOISE} ${OUT}
        void main(){ float u=vQ.y, an=vQ.x, nv=abs(dot(normalize(vN2),normalize(cameraPosition-vP2)));
          float n=fbm(vec2(an*2.2+vQ.w*9.,u*2.4-uTime*7.)), n2=fbm(vec2(an*6.+vQ.w*5.,u*5.-uTime*15.));
          float a=smoothstep(n*.34,.22+n*.45,u)*pow(1.-u,1.2)*smoothstep(-.25,.25,an)*smoothstep(3.39,2.89,an)*smoothstep(.22,.78,n*.7+n2*.45)*smoothstep(.04,.50,nv);
          a=min(a*vC.a,.62)*smoothstep(-.10,.45,gapTo(vZ)); if(a<.003) discard; gl_FragColor=vec4(film(vC.rgb*(.75+.5*n2))*a,a); }` }));
    this.burst.frustumCulled = false; this.scene.add(this.burst); this.trails.visible = this.burst.visible = false;
  }
  reset() { this.age.fill(9); this.was.fill(false); this.str.fill(0); this.trails.visible = this.burst.visible = false; }
  update(dt: number, wet: boolean, cars: readonly AeroCar[]) {
    let any = false, vap = false; const ease = Math.min(1, dt * 7), ss = THREE.MathUtils.smoothstep;
    for (let c = 0; c < 2; c++) {
      const a = cars[c], sp = ss(a.v, 46, 76);
      for (let k = 0; k < 4; k++) {
        const i = c * 4 + k, side = k & 1 ? 1 : -1, tyre = k > 1; const want = !a.on ? 0 : tyre ? (wet && this.level > 1 ? ss(a.v, 14, 45) * 0.62 : 0) : a.wing.x > 0 ? sp * (wet ? 1 : 0.55) : 0;
        this.str[i] += (want - this.str[i]) * ease; const o = this.to[i], p = this.tp[i];
        if (tyre) { o.set(a.x + side * a.tyreX, 0.13, a.z + a.tyreZ + 0.22, this.str[i]); p.set(2.2 + a.v * 0.045, a.tyreW * 0.55, 0.52, side * 2); }
        else { o.set(a.x + side * a.wing.x, a.wing.y, a.z + a.wing.z, this.str[i]); p.set(3.4 + sp * 3.4, 0.03, wet ? 0.19 : 0.13, side); }
        if (o.w > 0.01) any = true;
      }
      if (a.on && a.nitro && !this.was[c] && wet && this.level > 1 && a.v > 12) this.age[c] = 0; this.was[c] = a.on && a.nitro; this.age[c] += dt / 0.9;
      this.vp[c].set(a.x, 0, a.z, Math.min(1, this.age[c])); this.vd[c].set(a.halfW, a.height, a.rear, 1.15); if (this.age[c] < 1 && a.on) vap = true; else this.vp[c].w = 1;
    }
    this.trails.visible = any; this.burst.visible = vap;
  }
  get calls() { return (this.trails.visible ? 1 : 0) + (this.burst.visible ? 1 : 0); }
  get triangles() { return (this.trails.visible ? N * SEG * 2 : 0) + (this.burst.visible ? ARC * LEN * 4 : 0); }
  /** into the canvas, after the composite */
  render(r: THREE.WebGLRenderer, cam: THREE.Camera) {
    // the first frame is drawn by the view's warm() behind the loading screen: draw both meshes there (collapsed, so nothing shows), otherwise the driver finishes the pipeline at the first nitro shot
    if (!this.primed) { this.primed = true; const a = this.trails.visible, b = this.burst.visible; this.trails.visible = this.burst.visible = true; this.draw(r, cam); this.trails.visible = a; this.burst.visible = b; return; }
    if (this.trails.visible || this.burst.visible) this.draw(r, cam);
  }
  private draw(r: THREE.WebGLRenderer, cam: THREE.Camera) { r.getDrawingBufferSize(this.size); this.px.set(1 / this.size.x, 1 / this.size.y); r.setRenderTarget(null); r.render(this.scene, cam); }
  compile(r: THREE.WebGLRenderer, cam: THREE.Camera) { this.trails.visible = this.burst.visible = true; const p = r.compileAsync(this.scene, cam); this.trails.visible = this.burst.visible = false; return p; }
  dispose() { for (const m of [this.trails, this.burst]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); } }
}
