/**
 * Eroded mountains around the track (tools/terrain). Geometry: static clipmap rings, sorted into sectors for frustum culling.
 * Material: rock, meadow, forest and snow blended by slope, height and erosion flow, moonlight with baked cast shadows,
 * Rayleigh/Mie haze from the sky table. Villages and road lamps on the slopes are one point cloud.
 */
import * as THREE from 'three';
import { FS, VS, mat } from './gl/shared';
import { SKY_GLSL, type Atmosphere } from './sky';

interface Head { vertices: number; indices: number; lights: number; unit: number; parts: { lod: 'hi' | 'lo'; start: number; count: number }[]; origin: [number, number]; size: number; moon: [number, number, number]; snow: number; tree: number; rock: number }
export interface TerrainData { head: Head; pos: Int16Array; ao: Uint16Array; index: Uint16Array | Uint32Array; lights: Int16Array; lk: Uint8Array; map: THREE.DataTexture; splat: THREE.DataTexture }

/** four grey tiles in one image → one RGBA texture */
export function quarters(px: Uint8ClampedArray, n: number): Uint8Array {
  const h = n >> 1, o = new Uint8Array(h * h * 4), at = [0, h, h * n, h * n + h];
  for (let y = 0, k = 0; y < h; y++) for (let x = 0; x < h; x++) for (let c = 0; c < 4; c++) o[k++] = px[(at[c] + y * n + x) * 4];
  return o;
}
async function pack(url: string, repeat: boolean): Promise<THREE.DataTexture> {
  const r = await fetch(url); if (!r.ok) throw new Error(url); const b = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = document.createElement('canvas'); c.width = c.height = b.width;
  const x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(b, 0, 0); b.close(); const h = c.width >> 1, t = new THREE.DataTexture(quarters(x.getImageData(0, 0, c.width, c.width).data, c.width), h, h); c.width = c.height = 1;
  t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
export function parse(b: ArrayBuffer): Omit<TerrainData, 'map' | 'splat'> {
  const u = new Uint32Array(b, 0, 2); if (u[0] !== 0x3152544e) throw new Error('terrain format'); const head = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, u[1]))) as Head; let o = 8 + u[1];
  const index = head.vertices > 65535 ? new Uint32Array(b, o, head.indices) : new Uint16Array(b, o, head.indices); o = (o + index.byteLength + 3) & ~3;
  const v = new Int16Array(b, o, head.vertices * 4), pos = new Int16Array(head.vertices * 3), ao = new Uint16Array(head.vertices), w = new Uint16Array(b, o, head.vertices * 4); for (let i = 0; i < head.vertices; i++) { pos[i * 3] = v[i * 4]; pos[i * 3 + 1] = v[i * 4 + 1]; pos[i * 3 + 2] = v[i * 4 + 2]; ao[i] = w[i * 4 + 3]; } o += v.byteLength;
  const lights = new Int16Array(head.lights * 3), lk = new Uint8Array(head.lights * 2), d = new DataView(b, o); for (let i = 0; i < head.lights; i++) { for (let k = 0; k < 3; k++) lights[i * 3 + k] = d.getInt16(i * 8 + k * 2, true); lk[i * 2] = d.getUint8(i * 8 + 6); lk[i * 2 + 1] = d.getUint8(i * 8 + 7); }
  return { head, pos, ao, index, lights, lk };
}
export async function loadTerrain(base: string, id: string): Promise<TerrainData | null> {
  try { const [b, map, splat] = await Promise.all([fetch(`${base}terrain/${id}.bin`).then((r) => { if (!r.ok) throw 0; return r.arrayBuffer(); }), pack(`${base}terrain/${id}.webp`, false), pack(`${base}terrain/splat.webp`, true)]); return { ...parse(b), map, splat }; } catch { return null; }
}

const TERRAIN_FS = /* glsl */`
${FS}
${SKY_GLSL}
varying float vAo;
uniform sampler2D uMap, uSplat, uNoise; uniform vec4 uDom, uZone; uniform vec3 uMoon, uMoonE, uAmb, uExt, uCityE;   // uZone: snow line, tree line, rock slope
void main(){
  vec4 m=texture2D(uMap,vec2((vP.x-uDom.x)*uDom.z,(-vP.z-uDom.y)*uDom.z));
  vec3 N=vec3(m.x*2.-1.,0.,1.-m.y*2.); N.y=sqrt(max(1.-dot(N.xz,N.xz),.04)); N=normalize(N);
  vec4 s=texture2D(uSplat,vP.xz*.0031);
  #ifdef FINE
    s=mix(s,texture2D(uSplat,(vP.xz*mat2(.8,.6,-.6,.8)+vP.y*.4)*.0083),.45);
  #endif
  // broad variation from the baked noise texture, two scales that never line up, so no tile shows
  float n1=texture2D(uNoise,vP.xz*.00113).b*.6+texture2D(uNoise,vP.zx*mat2(.8,.6,-.6,.8)*.00071).a*.4, n2=texture2D(uNoise,vP.xz*mat2(.6,.8,-.8,.6)*.00197+.37).b; s=mix(vec4(.5),s,.75+.5*n2);
  // splat weights: slope from the eroded normal, height bands, water flow of the erosion simulation
  float steep=1.-N.y, flow=m.z, y=vP.y+(s.g-.5)*70.+(n1-.5)*90.;
  float rock=smoothstep(uZone.z*.32,uZone.z*.62,steep+(s.r-.5)*.16);
  float snow=smoothstep(uZone.x-25.,uZone.x+45.,y+flow*60.)*(1.-.85*smoothstep(.46,.74,steep+(s.r-.5)*.35-flow*.2));
  float wood=(1.-smoothstep(uZone.y-20.,uZone.y+40.,y))*smoothstep(.10,.42,steep*1.6+flow*.45+(n2-.38)*1.0);
  vec3 c=mix(vec3(.105,.125,.055),vec3(.13,.115,.075),smoothstep(.45,.9,flow))*(.45+1.1*s.g);
  c=mix(c,vec3(.022,.034,.020)*(.15+1.9*s.b),wood);
  c=mix(c,vec3(.19,.18,.17)*(.25+1.5*s.r),rock*(1.-.55*wood));
  c=mix(c,vec3(.80,.86,.95)*(.55+.9*s.a),snow);
  float nl=SAT(dot(N,uMoon)); vec3 E=uMoonE*nl*m.w+uAmb*(.35+.65*N.y)*vAo+uCityE*exp(-max(vP.y,0.)*.016)*(.4+.6*SAT(1.-N.y+.4));
  c*=E*.3183;
  // aerial perspective: extinction per wavelength, in-scattered light = sky just above the horizon in this direction
  vec3 d=vP-cameraPosition; float l=length(d); d/=l; vec3 T=exp(-uExt*l*(.55+.45*exp(-max(vP.y,0.)*.004))), hz=skyL(normalize(vec3(d.x,max(d.y,.0)+.09,d.z)));
  c=c*T+hz*(1.-T);
  // the shallow city haze lies in front of the foot of the slopes
  float f=uFog.x*l*.55*(1.-exp(-clamp(uFog.y*d.y*l,.01,12.)))/max(uFog.y*d.y*l,.01); c=mix(c,mix(uFogC,hz,.08),min(1.-exp(-f),.97));
  gl_FragColor=vec4(c,1.);
}`;

export function buildTerrain(D: TerrainData, sky: Atmosphere, o: { fine: boolean; hi: boolean; cityLight: THREE.Vector3; noise: THREE.Texture; village?: number; /** the mountains stand this much further away (1000 m race) */ shift?: number }) {
  const H = D.head, u = { uMap: { value: D.map }, uSplat: { value: D.splat }, uNoise: { value: o.noise }, uDom: { value: new THREE.Vector4(H.origin[0], H.origin[1] + (o.shift ?? 0), 1 / H.size, 0) }, uZone: { value: new THREE.Vector4(H.snow, H.tree, H.rock, 0) }, uMoon: { value: sky.moon }, uMoonE: { value: sky.moonE }, uAmb: { value: sky.ambient }, uExt: { value: sky.extinction }, uCityE: { value: o.cityLight }, uSky: { value: sky.lut } };
  const vs = `${VS} attribute float aAo; varying float vAo; void main(){ worldVert(); vAo=aAo; }`, m = mat({ name: 'terrain', vs, fs: TERRAIN_FS, u, defines: o.fine ? { FINE: 1 } : {} }), P = new THREE.BufferAttribute(D.pos, 3), A = new THREE.BufferAttribute(D.ao, 1, true), hi: THREE.Mesh[] = [], lo: THREE.Mesh[] = [];
  for (const p of H.parts) {
    if (p.lod === 'hi' && !o.hi) continue; const g = new THREE.BufferGeometry(); g.setAttribute('position', P); g.setAttribute('aAo', A); g.setIndex(new THREE.BufferAttribute(D.index.subarray(p.start, p.start + p.count), 1));
    const bx = new THREE.Box3(), v = new THREE.Vector3(); for (let i = p.start; i < p.start + p.count; i++) bx.expandByPoint(v.fromArray(D.pos, D.index[i] * 3)); g.boundingBox = bx; g.boundingSphere = bx.getBoundingSphere(new THREE.Sphere());
    const q = new THREE.Mesh(g, m); q.scale.setScalar(H.unit); q.position.z = -(o.shift ?? 0); q.name = 'terrain_' + p.lod; q.renderOrder = -5; (p.lod === 'hi' ? hi : lo).push(q);
  }
  let pts: THREE.Points | null = null;
  if (H.lights) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(D.lights, 3)); g.setAttribute('aK', new THREE.BufferAttribute(D.lk, 2)); pts = new THREE.Points(g, mat({ name: 'village', blend: 'add', u,
      vs: `attribute vec2 aK; varying vec3 vC; uniform float uTime; uniform vec3 uExt; void main(){ vec4 w=modelMatrix*vec4(position,1.); vec4 v=viewMatrix*w; float l=length(v.xyz), k=aK.x/255.; vC=(aK.y<.5?vec3(1.,.58,.24):aK.y<1.5?vec3(1.,.80,.52):vec3(.78,.88,1.))*k*(.88+.12*sin(uTime*(1.5+k*3.)+position.x))*exp(-uExt*l*1.4)*${(2.1 * (o.village ?? 1)).toFixed(3)}; gl_Position=projectionMatrix*v; gl_PointSize=clamp(5200./l,1.5,4.)*(.75+.5*k); }`,
      fs: 'varying vec3 vC; void main(){ vec2 q=gl_PointCoord*2.-1.; float r=dot(q,q); gl_FragColor=vec4(vC*exp(-r*2.2)*smoothstep(1.,.6,r),1.); }' }));
    pts.scale.setScalar(H.unit); pts.position.z = -(o.shift ?? 0); pts.frustumCulled = false; pts.name = 'village'; pts.renderOrder = 4;
  }
  return { hi, lo, pts, material: m };
}
