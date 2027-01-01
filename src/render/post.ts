/**
 * Post pipeline: HDR scene target (MSAA) → half-res SSAO → bloom pyramid → ONE composite pass
 * (motion blur, bloom, chromatic aberration, heat shimmer, sharpening/FXAA, filmic tone curve, grading, vignette, grain, dither).
 */
import * as THREE from 'three';
import { NOISE, BLACK, WHITE } from './gl/shared';
import { on } from './features';
import type { Preset } from './quality';

export interface Look {
  exposure: number; contrast: number; saturation: number; lift: THREE.Vector3; gain: THREE.Vector3; shadowTint: THREE.Vector3; highTint: THREE.Vector3;
  bloom: number; vignette: number; grain: number;
}
export const LOOK_BASE: Look = {
  exposure: 1, contrast: 1.10, saturation: 1.08, lift: new THREE.Vector3(0, 0, 0), gain: new THREE.Vector3(1, 1, 1),
  shadowTint: new THREE.Vector3(-0.004, 0.0, 0.006), highTint: new THREE.Vector3(1.0, 0.985, 0.95), bloom: 0.055, vignette: 0.32, grain: 0.022,
};
const VSQ = `varying vec2 vU; void main(){ vU=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`;
const sm = (fs: string, u: Record<string, THREE.IUniform>, defines: Record<string, string | number> = {}, name = 'post') => new THREE.ShaderMaterial({ name, vertexShader: VSQ, fragmentShader: fs, uniforms: u, defines, depthTest: false, depthWrite: false, toneMapped: false });

export class Post {
  scene!: THREE.WebGLRenderTarget; private ao: THREE.WebGLRenderTarget | null = null; private bl: THREE.WebGLRenderTarget[] = [];
  private quad: THREE.Mesh; private qs = new THREE.Scene(); private cam = new THREE.Camera();
  private mAO: THREE.ShaderMaterial; private mDown: THREE.ShaderMaterial; private mDown0: THREE.ShaderMaterial; private mUp: THREE.ShaderMaterial; mComp!: THREE.ShaderMaterial;
  private p!: Preset; w = 1; h = 1; private float11: boolean;
  /** composite uniforms */
  u = {
    tScene: { value: null as THREE.Texture | null }, tDepth: { value: null as THREE.Texture | null }, tBloom: { value: null as THREE.Texture | null }, tAO: { value: WHITE as THREE.Texture }, tDirt: { value: BLACK as THREE.Texture },
    uPx: { value: new THREE.Vector2() }, uNF: { value: new THREE.Vector2(0.1, 900) }, uCam: { value: new THREE.Vector3() },
    uR0: { value: new THREE.Vector3() }, uRx: { value: new THREE.Vector3() }, uRy: { value: new THREE.Vector3() }, uPrevVP: { value: new THREE.Matrix4() },
    uFN: { value: 0 }, uFA: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uFB: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uFP: { value: new Float32Array(4) }, uMB: { value: 0 }, uBMin: { value: [new THREE.Vector3(), new THREE.Vector3()] }, uBMax: { value: [new THREE.Vector3(), new THREE.Vector3()] }, uBD: { value: [new THREE.Vector3(), new THREE.Vector3()] },
    uExp: { value: 1 }, uBloom: { value: 0.05 }, uGrade: { value: new THREE.Vector4(1.05, 1.05, 0.4, 0.02) }, uLift: { value: new THREE.Vector3() }, uGain: { value: new THREE.Vector3(1, 1, 1) }, uSh: { value: new THREE.Vector3() }, uHi: { value: new THREE.Vector3(1, 1, 1) },
    uCA: { value: 0 }, uHeat: { value: new THREE.Vector4(0, 0, 0, 0) }, uTime: { value: 0 }, uFade: { value: 1 }, uAOI: { value: 0.8 }, uFlash: { value: new THREE.Vector3() }, uRainLens: { value: 0 },
  };
  private uAO = { tDepth: this.u.tDepth, uPx: { value: new THREE.Vector2() }, uNF: this.u.uNF, uProj: { value: new THREE.Vector4() } };
  private uD = { t: { value: null as THREE.Texture | null }, uPx: { value: new THREE.Vector2() } };
  private uUp = { t: { value: null as THREE.Texture | null }, uPx: { value: new THREE.Vector2() }, uK: { value: 1 } };

  constructor(private r: THREE.WebGLRenderer) {
    this.float11 = !!r.getContext().getExtension('EXT_color_buffer_float');
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.mAO = sm(/* glsl */`
      uniform sampler2D tDepth; uniform vec2 uPx, uNF; uniform vec4 uProj; varying vec2 vU; ${NOISE}
      float lin(float d){ float n=uNF.x,f=uNF.y; return n*f/(f-d*(f-n)); }
      vec2 ts;
      vec3 vp(vec2 u){ u=(floor(u*ts)+.5)/ts; float z=lin(texture2D(tDepth,u).r); return vec3((u*2.-1.+uProj.zw)*uProj.xy*z,-z); }
      // the middle of a half-res pixel lies exactly between two depth texels: rounding chose one or the other by column and broke the normal (vertical streaks).
      // So every pixel stands on the centre of one depth texel
      void main(){ ts=vec2(textureSize(tDepth,0)); vec2 g=floor(gl_FragCoord.xy), q=(g*2.+.5)/ts; vec3 P=vp(q); if(-P.z>45.){ gl_FragColor=vec4(1.); return; }
        vec3 a=vp(q+vec2(uPx.x,0.))-P,b=P-vp(q-vec2(uPx.x,0.)),c=vp(q+vec2(0.,uPx.y))-P,d=P-vp(q-vec2(0.,uPx.y));
        vec3 N=normalize(cross(abs(a.z)<abs(b.z)?a:b, abs(c.z)<abs(d.z)?c:d));
        // one spiral of 32 samples shared by 2x2 pixels, 8 each; the four taps in the composite average exactly such a block, nothing of the pattern is left
        float ph=mod(g.x,2.)+2.*mod(g.y,2.), R=.55, o=0.; vec2 sc=R/(uProj.xy*-P.z)*.5;
        // .30: what rises less than 17 degrees above the surface does not count. A hollow panel would shade itself and a thin number plate would be printed 32 times around its place
        for(int i=0;i<8;i++){ float n=float(i)*4.+ph, r=(n+.5)/32., t=n*2.39996; vec2 u=q+vec2(cos(t),sin(t))*sc*r; vec3 v=vp(u)-P; float l2=dot(v,v);
          o+=max(dot(v,N)-.012-.0016*-P.z-.30*sqrt(l2),0.)/(l2+.018)*max(0.,1.-l2/(R*R)); }
        float k=clamp(1.-o*.42*R*1.6,0.,1.); gl_FragColor=vec4(mix(k,1.,smoothstep(25.,45.,-P.z))); }`, this.uAO, {}, 'ssao');
    const down = /* glsl */`
      uniform sampler2D t; uniform vec2 uPx; varying vec2 vU;
      vec3 s(float x,float y){ return min(texture2D(t,vU+vec2(x,y)*uPx).rgb,vec3(60.)); }
      float w(vec3 c){ return 1./(1.+max(c.r,max(c.g,c.b))); }
      void main(){
        vec3 a=s(-1.,-1.),b=s(1.,-1.),c=s(-1.,1.),d=s(1.,1.),e=s(0.,0.),f=s(-2.,0.),g=s(2.,0.),h=s(0.,-2.),i=s(0.,2.);
        #ifdef FIRST
          float wa=w(a),wb=w(b),wc=w(c),wd=w(d),we=w(e); vec3 o=(a*wa+b*wb+c*wc+d*wd+e*we)/(wa+wb+wc+wd+we);
          float m=max(o.r,max(o.g,o.b)); o*=smoothstep(.0,1.6,m);
        #else
          vec3 o=(a+b+c+d)*.155+e*.14+(f+g+h+i)*.06;
        #endif
        gl_FragColor=vec4(o,1.); }`;
    this.mDown0 = sm(down, this.uD, { FIRST: 1 }, 'bloomDown0'); this.mDown = sm(down, this.uD, {}, 'bloomDown');
    this.mUp = sm(/* glsl */`uniform sampler2D t; uniform vec2 uPx; uniform float uK; varying vec2 vU; void main(){ vec3 c=texture2D(t,vU).rgb*4.; 
      c+=(texture2D(t,vU+vec2(uPx.x,0.)).rgb+texture2D(t,vU-vec2(uPx.x,0.)).rgb+texture2D(t,vU+vec2(0.,uPx.y)).rgb+texture2D(t,vU-vec2(0.,uPx.y)).rgb)*2.;
      c+=texture2D(t,vU+uPx).rgb+texture2D(t,vU-uPx).rgb+texture2D(t,vU+vec2(uPx.x,-uPx.y)).rgb+texture2D(t,vU+vec2(-uPx.x,uPx.y)).rgb; gl_FragColor=vec4(c/16.*uK,1.); }`, this.uUp, {}, 'bloomUp');
    this.mUp.blending = THREE.CustomBlending; this.mUp.blendSrc = THREE.OneFactor; this.mUp.blendDst = THREE.OneFactor; this.mUp.transparent = true;
    this.quad = new THREE.Mesh(g, this.mAO); this.quad.frustumCulled = false; this.qs.add(this.quad);
  }

  private rt(w: number, h: number, o: THREE.RenderTargetOptions = {}): THREE.WebGLRenderTarget {
    const t = new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), {
      depthBuffer: false, ...(this.float11 ? { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat } : { type: THREE.HalfFloatType }), ...o,
    });
    t.texture.colorSpace = THREE.NoColorSpace; return t;
  }
  /** allocate for an internal size */
  setup(p: Preset, w: number, h: number) {
    this.p = p; this.w = w | 0; this.h = h | 0; this.freeTargets();
    this.scene = this.rt(this.w, this.h, { depthBuffer: true, samples: p.msaa, ...(p.mbTaps > 0 ? { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter } : {}), ...(p.level === 'ultra' ? { type: THREE.HalfFloatType, format: THREE.RGBAFormat } : {}) });
    const d = new THREE.DepthTexture(this.w, this.h, THREE.UnsignedIntType); d.minFilter = d.magFilter = THREE.NearestFilter; this.scene.depthTexture = d;
    const ssao = p.ssao && on('ao'); if (ssao) { this.ao = this.rt(this.w / 2, this.h / 2, { type: THREE.UnsignedByteType, format: THREE.RedFormat }); }
    let bw = this.w >> 1, bh = this.h >> 1; for (let i = 0; i < p.bloomLevels; i++) { this.bl.push(this.rt(bw, bh)); bw >>= 1; bh >>= 1; }
    const U = this.u; U.tScene.value = this.scene.texture; U.tDepth.value = d; U.tBloom.value = this.bl[0].texture; U.tAO.value = this.ao ? this.ao.texture : WHITE; U.uPx.value.set(1 / this.w, 1 / this.h); this.uAO.uPx.value.set(1 / this.w, 1 / this.h);
    this.mComp?.dispose(); this.mComp = sm(COMPOSITE, U, { TAPS: p.mbTaps, ...(ssao ? { AO: 1 } : {}), ...(p.fxaa ? { FXAA: 1 } : { SHARP: 1 }) }, 'composite');
  }
  applyLook(l: Look) {
    const U = this.u; U.uExp.value = l.exposure; U.uBloom.value = l.bloom; U.uGrade.value.set(l.contrast, l.saturation, l.vignette, l.grain); U.uLift.value.copy(l.lift); U.uGain.value.copy(l.gain); U.uSh.value.copy(l.shadowTint); U.uHi.value.copy(l.highTint);
  }
  private pass(m: THREE.ShaderMaterial, t: THREE.WebGLRenderTarget | null) { this.quad.material = m; this.r.setRenderTarget(t); this.r.render(this.qs, this.cam); }
  /** all passes after the scene was rendered into `scene` */
  run(cam: THREE.PerspectiveCamera, target: THREE.WebGLRenderTarget | null = null) {
    const r = this.r, ac = r.autoClear; r.autoClear = false;
    if (this.ao) { const e = cam.projectionMatrix.elements; this.uAO.uProj.value.set(1 / e[0], 1 / e[5], e[8], e[9]); this.pass(this.mAO, this.ao); }
    let src = this.scene; const n = this.bl.length;
    for (let i = 0; i < n; i++) { this.uD.t.value = src.texture; this.uD.uPx.value.set(1 / src.width, 1 / src.height); this.pass(i ? this.mDown : this.mDown0, this.bl[i]); src = this.bl[i]; }
    for (let i = n - 1; i > 0; i--) { this.uUp.t.value = this.bl[i].texture; this.uUp.uPx.value.set(1 / this.bl[i].width, 1 / this.bl[i].height); this.uUp.uK.value = 0.9; this.pass(this.mUp, this.bl[i - 1]); }
    this.pass(this.mComp, target); r.autoClear = ac;
  }
  materials() { return [this.mAO, this.mDown0, this.mDown, this.mUp, this.mComp]; }
  compile() { const s = new THREE.Scene(); for (const m of this.materials()) { const q = new THREE.Mesh(this.quad.geometry, m); q.frustumCulled = false; s.add(q); } return this.r.compileAsync(s, this.cam); }
  private freeTargets() { this.scene?.depthTexture?.dispose(); this.scene?.dispose(); this.ao?.dispose(); this.ao = null; for (const b of this.bl) b.dispose(); this.bl.length = 0; }
  dispose() { this.freeTargets(); for (const m of this.materials()) m.dispose(); this.quad.geometry.dispose(); }
}

const COMPOSITE = /* glsl */`
uniform sampler2D tScene, tDepth, tBloom, tAO, tDirt; uniform vec2 uPx, uNF; uniform vec3 uCam, uR0, uRx, uRy; uniform mat4 uPrevVP;
uniform float uMB, uExp, uBloom, uCA, uTime, uFade, uAOI; uniform vec4 uGrade, uHeat; uniform vec3 uLift, uGain, uSh, uHi, uFlash;
uniform vec3 uBMin[2], uBMax[2], uBD[2]; uniform vec4 uFA[4], uFB[4]; uniform float uFN, uFP[4];
varying vec2 vU; ${NOISE}
float lin(float d){ float n=uNF.x,f=uNF.y; return n*f/(f-d*(f-n)); }
vec3 wpos(vec2 u,float z){ return uCam+(uR0+uRx*u.x+uRy*u.y)*z; }
bool inBox(vec3 p,int i){ return all(greaterThan(p,uBMin[i]))&&all(lessThan(p,uBMax[i])); }
vec3 S(vec2 u){ return texture2D(tScene,u).rgb; }
// ACES fit (Stephen Hill)
vec3 aces(vec3 c){
  const mat3 a=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777);
  const mat3 b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);
  c=a*c; c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.4329510)+.238081); return clamp(b*c,0.,1.);
}
void main(){
  vec2 u=vU;
  // hot air behind the exhausts
  if(uHeat.w>0.){ vec2 q=(u-uHeat.xy)*vec2(1.8,u.y>uHeat.y?2.6:1.); float m=exp(-dot(q,q)/(uHeat.z*uHeat.z))*uHeat.w; u+=vec2(sin(u.y*140.-uTime*23.)+sin(u.y*77.+uTime*17.),cos(u.x*120.+uTime*19.))*.0016*m*(inBox(wpos(vU,lin(texture2D(tDepth,vU).r)),0)?0.:.5); }   // the car and its flames stay straight, only the road behind them shimmers
  float d0=texture2D(tDepth,u).r, z0=lin(d0);
  vec3 c; float still=1.;
  #ifdef FXAA
    vec3 m=S(u),nw=S(u+vec2(-.75,-.75)*uPx),ne=S(u+vec2(.75,-.75)*uPx),sw=S(u+vec2(-.75,.75)*uPx),se=S(u+vec2(.75,.75)*uPx);
    vec3 L=vec3(.3,.59,.11); vec4 q=vec4(dot(nw,L),dot(ne,L),dot(sw,L),dot(se,L)); q=q/(q+.4); float qm=dot(m,L); qm/=qm+.4;
    float lo=min(qm,min(min(q.x,q.y),min(q.z,q.w))),hi=max(qm,max(max(q.x,q.y),max(q.z,q.w)));
    vec2 dr=vec2(-((q.x+q.y)-(q.z+q.w)),(q.x+q.z)-(q.y+q.w)); float rd=max((q.x+q.y+q.z+q.w)*.03,.0078); dr=clamp(dr/(min(abs(dr.x),abs(dr.y))+rd),-6.,6.)*uPx;
    c = hi-lo<.06 ? m : .5*(S(u+dr*(1./3.-.5))+S(u+dr*(2./3.-.5)));
  #else
    c=S(u);
    #ifdef SHARP
      vec3 e=S(u+vec2(uPx.x,0.)),f=S(u-vec2(uPx.x,0.)),g4=S(u+vec2(0.,uPx.y)),h=S(u-vec2(0.,uPx.y));
      vec3 lo=c/(1.+c), ln=(e+f+g4+h)*.25; ln/=1.+ln; vec3 a=max(max(e,f),max(g4,h)), b=min(min(e,f),min(g4,h));   // never brighter or darker than the neighbours: no dotted hairlines
      vec3 sh=clamp(lo+(lo-ln)*.38,min(lo,b/(1.+b)),min(max(lo,a/(1.+a)),.995)); c=sh/(1.-sh);
    #endif
  #endif
  #ifdef AO
    vec2 ap=uPx; float ao=.25*(texture2D(tAO,u+ap).r+texture2D(tAO,u-ap).r+texture2D(tAO,u+vec2(ap.x,-ap.y)).r+texture2D(tAO,u+vec2(-ap.x,ap.y)).r);   // one AO texel apart: every 2x2 block counts evenly
    float lu=dot(c,vec3(.3,.59,.11)); c*=mix(1.,ao,uAOI*smoothstep(1.6,.2,lu));
  #endif
  // camera + object motion blur, own box velocity for both cars → the player's car stays sharp
  if(uMB>0.){
    vec3 P=wpos(u,z0); bool car=inBox(P,0); vec3 pd=car?uBD[0]:(inBox(P,1)?uBD[1]:vec3(0.));
    vec4 pc=uPrevVP*vec4(P-pd,1.); vec2 v=(u-(pc.xy/pc.w*.5+.5))*uMB; float l=length(v*vec2(1.,uPx.x/uPx.y)); 
    if(l>.0012){
      still=exp(-l*120.); v*=min(1.,.085/l); float ml=clamp(log2(length(v/uPx)/float(TAPS))-.35,0.,3.); float j=(fract(ign(gl_FragCoord.xy)+uTime*13.7)-.5)*.55; float lw=1./(1.+.35*max(c.r,max(c.g,c.b))); vec3 s=min(c,vec3(9.))*lw; float w=lw;
      for(int i=0;i<TAPS;i++){ float t=(float(i)+.5+j)/float(TAPS)-.5; vec2 x=u+v*t; float dz=lin(texture2D(tDepth,x).r);
        float k=inBox(wpos(x,dz),0)?0.:1.; vec3 q=min(textureLod(tScene,x,ml).rgb,vec3(9.)); k/=1.+.35*max(q.r,max(q.g,q.b)); s+=q*k; w+=k; }
      c=s/w;
    }
  }
  vec2 cc=vU-.5; float r2=dot(cc,cc);
  // exhaust flames, drawn after the blur because they travel with the car: soft tapered cone; the nitro jet leaves the pipe with too much pressure
  // and shows shock cells: the cone swells and narrows, a Mach disk with a bright diamond behind it sits in every waist
  if(uFN>.5){ vec2 as=vec2(uPx.y/uPx.x,1.); float zr=lin(texture2D(tDepth,vU).r), iy=length(uRy);
    for(int i=0;i<4;i++){ if(float(i)>=uFN) break; vec2 a=uFA[i].xy*as, ab=uFA[i].zw*as-a, q=vU*as-a; float r=uFB[i].x, L=dot(ab,ab)+1e-7, t=clamp(dot(q,ab)/L,0.,1.), H=uFB[i].z, B=uFB[i].w, p=uFP[i];
      float z1=.062/(r*iy), z2=uFB[i].y, s=t*z1/(z2+t*(z1-z2)), zs=mix(z1,z2,s), len=.32*H+B*(.70+.55*p);      // s: share of the real length, corrected for perspective
      float cell=.165+.115*p, x=s*len/cell, j=x*(1.+.05*x)-.40, f=j-floor(j+.5), sharp=smoothstep(2.,5.,sqrt(L)/uPx.y*cell/max(len,.1)), on=B*sharp*smoothstep(.15,.5,p);
      float w=r*z1/zs*mix(1.,.42,s)*(.96+.08*sin(uTime*71.+s*9.+float(i)*2.))*(1.-.20*on*cos(f*6.283)*(1.-s)), d=length(q-ab*t)/w; if(d>4.) continue;
      float halo=exp(-d*d*.55)*(1.-.6*s), core=exp(-d*d*4.)*pow(1.-s,1.3), vis=smoothstep(-.5,-.1,zr-zs);
      float n=floor(j+.5), live=step(-.5,n)*pow(.78,max(n,0.))*(1.-smoothstep(.72,1.,s))*(.86+.14*sin(uTime*83.+n*2.4)*sin(uTime*37.+n));
      float gem=smoothstep(0.,.55,1.-abs(f)*mix(4.8,2.3,step(0.,f))-d*.72), disk=exp(-f*f*420.)*exp(-d*d*1.5);     // blunt towards the pipe, long tail behind the disk
      vec3 jet=vec3(.05,.17,1.)*1.7*halo+vec3(.30,.55,1.)*mix(5.,1.15,on)*core+on*live*(.55+.75*p)*(vec3(.74,.84,1.)*6.5*gem+vec3(1.,.93,.98)*2.2*disk);
      c+=vis*(B*jet+H*(vec3(1.,.25,.04)*1.5*halo+vec3(1.,.70,.32)*4.*core)); } }
  if(uCA>0.){ vec2 o=cc*r2*uCA; vec3 s0=min(S(u),vec3(24.)); c.r+=(min(S(u+o).r,24.)-s0.r)*still; c.b+=(min(S(u-o).b,24.)-s0.b)*still; c=max(c,0.); }
  vec3 bl=texture2D(tBloom,u).rgb; c=mix(c,bl*.42,uBloom)+bl*texture2D(tDirt,vU).r*uBloom*.55;
  c+=uFlash*(.4+r2);
  c*=uExp*(1.-uGrade.z*smoothstep(.05,.62,r2));
  c=max(c*uGain+uLift,0.);
  c=aces(c*1.35);
  float l=dot(c,vec3(.2126,.7152,.0722));
  c=mix(vec3(l),c,uGrade.y);
  c=mix(c+uSh*(1.-l)*(1.-l),c*uHi,smoothstep(0.,.8,l));
  c=pow(max(c,0.),vec3(1./2.2));
  c=mix(vec3(.38),c,uGrade.x);
  float g=h21(gl_FragCoord.xy+fract(uTime)*vec2(91.7,37.3))-.5; c+=g*uGrade.w*(1.-.6*l);
  gl_FragColor=vec4(clamp(c*uFade,0.,1.),1.);
}`;
