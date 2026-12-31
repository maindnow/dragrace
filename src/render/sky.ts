/**
 * Physically based night sky: single Rayleigh + Mie scattering with ozone absorption through a spherical atmosphere,
 * lit by the sun below the horizon (twilight arch, blue hour) and by the moon. Precomputed once per city into a small
 * lookup table (azimuth × elevation). The same table colours the sky dome, the haze in front of the mountains and,
 * because the environment probe photographs the dome, the reflections on paint and wet asphalt.
 */
import * as THREE from 'three';

type V3 = [number, number, number];
export interface SkySpec {
  /** sun: azimuth in degrees (0 = straight ahead, positive = right) and elevation (negative at night) */ sunAz: number; sunEl: number;
  /** strength of the moon relative to the twilight; aerosol amount (1 = clean air) */ moon: number; turbidity: number;
  /** share of the scattering table against the old two-colour gradient */ mix: number;
  /** haze in front of the mountains (1 = physical for the scaled distance), light of the moon on the ground relative to the sky */ haze: number; moonlight: number;
}
const RE = 6371e3, TOP = 100e3, BR: V3 = [5.802e-6, 13.558e-6, 33.1e-6], BM = 3.996e-6, OZ: V3 = [0.65e-6, 1.881e-6, 0.085e-6], HR = 8000, HM = 1200, G_ = 0.76;
/** the mountains stand closer and lower than the real ones by about this factor; haze is computed for the real distance */
export const SCALE = 3;
const lum = (c: ArrayLike<number>) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];

/** optical depth (Rayleigh, Mie, ozone in m of sea level air) from height h along a ray with zenith cosine mu; null = the earth is in the way */
export function depth(h: number, mu: number, steps = 14): V3 | null {
  const r = RE + h, b = r * mu; if (mu < 0 && r * r * (1 - mu * mu) < RE * RE) return null;
  const L = -b + Math.sqrt(b * b + (RE + TOP) ** 2 - r * r); let R = 0, M = 0, O = 0, t0 = 0;
  for (let i = 1; i <= steps; i++) { const t1 = L * (i / steps) ** 2, t = (t0 + t1) / 2, d = t1 - t0, y = Math.max(0, Math.sqrt(r * r + t * t + 2 * r * t * mu) - RE); R += Math.exp(-y / HR) * d; M += Math.exp(-y / HM) * d; O += Math.max(0, 1 - Math.abs(y - 25e3) / 15e3) * d; t0 = t1; }
  return [R, M, O];
}
/** radiance from direction d (y up) for one source of unit irradiance in direction s */
export function scatter(d: V3, s: V3, turb: number, steps = 20): V3 {
  const mu = d[1], r = RE + 400, b = r * mu, L = -b + Math.sqrt(b * b + (RE + TOP) ** 2 - r * r), c = d[0] * s[0] + d[1] * s[1] + d[2] * s[2], o: V3 = [0, 0, 0];
  const pR = 3 / (16 * Math.PI) * (1 + c * c), g2 = G_ * G_, pM = 3 / (8 * Math.PI) * (1 - g2) * (1 + c * c) / ((2 + g2) * (1 + g2 - 2 * G_ * c) ** 1.5); let R = 0, M = 0, O = 0, t0 = 0;
  for (let i = 1; i <= steps; i++) {
    const t1 = L * (i / steps) ** 2.2, t = (t0 + t1) / 2, dt = t1 - t0, q = Math.sqrt(r * r + t * t + 2 * r * t * mu), y = Math.max(0, q - RE); t0 = t1; const eR = Math.exp(-y / HR) * dt, eM = Math.exp(-y / HM) * dt * turb, eO = Math.max(0, 1 - Math.abs(y - 25e3) / 15e3) * dt;
    const l = depth(y, (r * s[1] + t * c) / q); R += eR / 2; M += eM / 2; O += eO / 2;
    if (l) for (let k = 0; k < 3; k++) o[k] += Math.exp(-(BR[k] * (R + l[0]) + BM * 1.11 * (M + l[1] * turb) + OZ[k] * (O + l[2]))) * (BR[k] * eR * pR + BM * eM * pM);
    R += eR / 2; M += eM / 2; O += eO / 2;
  }
  return o;
}

export const SKY_GLSL = /* glsl */`
uniform sampler2D uSky;
vec3 skyL(vec3 d){ return texture(uSky,vec2(atan(d.z,d.x)*.1591549+.5,sqrt(asin(clamp(d.y,0.,1.))*.6366198))).rgb; }
`;
export class Atmosphere {
  static W = 48; static H = 24; lut: THREE.DataTexture;
  /** mean sky radiance × pi (light on the ground), moonlight on a surface facing the moon, extinction per metre of scene distance */ ambient = new THREE.Vector3(); moonE = new THREE.Vector3(); extinction = new THREE.Vector3(); moon: THREE.Vector3;
  constructor(p: SkySpec, moon: THREE.Vector3, hor: THREE.Vector3, zen: THREE.Vector3) {
    const { W, H } = Atmosphere, a = p.sunAz * Math.PI / 180, e = p.sunEl * Math.PI / 180, sun: V3 = [Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)], m: V3 = [moon.x, moon.y, moon.z], raw = new Float32Array(W * H * 3); this.moon = moon.clone();
    let sL = 0, mL = 0; const S: V3[] = [], M: V3[] = [];
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const el = Math.PI / 2 * (j / (H - 1)) ** 2, az = ((i + 0.5) / W - 0.5) * 2 * Math.PI, d: V3 = [Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az)], s = scatter(d, sun, p.turbidity), n = scatter(d, m, p.turbidity); S.push(s); M.push(n); sL += lum(s); mL += lum(n); }
    // both sources are brought to the same mean brightness, then to the brightness of the city's mood
    let have = 0, want = 0; const kS = 1 / Math.max(sL, 1e-20), kM = p.moon / Math.max(mL, 1e-20);
    for (let n = 0; n < W * H; n++) { for (let k = 0; k < 3; k++) raw[n * 3 + k] = S[n][k] * kS + M[n][k] * kM; const el = Math.PI / 2 * (Math.floor(n / W) / (H - 1)) ** 2, y = 1 - Math.exp(-Math.sin(el) * 3.2); have += lum(raw.subarray(n * 3, n * 3 + 3)); want += lum([hor.x + (zen.x - hor.x) * y, hor.y + (zen.y - hor.y) * y, hor.z + (zen.z - hor.z) * y]); }
    const gain = want / have, px = new Uint16Array(W * H * 4), F = THREE.DataUtils.toHalfFloat; let wsum = 0;
    for (let j = 0, n = 0; j < H; j++) { const el = Math.PI / 2 * (j / (H - 1)) ** 2, y = 1 - Math.exp(-Math.sin(el) * 3.2), w = Math.sin(el) * Math.cos(el) * j; for (let i = 0; i < W; i++, n++) { const c = [0, 1, 2].map((k) => { const h = hor.getComponent(k); return raw[n * 3 + k] * gain * p.mix + (h + (zen.getComponent(k) - h) * y) * (1 - p.mix); }); for (let k = 0; k < 3; k++) px[n * 4 + k] = F(c[k]); px[n * 4 + 3] = F(1); this.ambient.add(new THREE.Vector3(c[0], c[1], c[2]).multiplyScalar(w)); wsum += w; } }
    this.ambient.multiplyScalar(Math.PI / wsum);
    const l = depth(400, m[1]) ?? [HR * 3, HM * 3, 0], t = [0, 1, 2].map((k) => Math.exp(-(BR[k] * l[0] + BM * 1.11 * l[1] * p.turbidity + OZ[k] * l[2]))), al = lum(this.ambient.toArray()) * p.moonlight / lum(t); this.moonE.set(t[0] * al, t[1] * al, t[2] * al);
    this.extinction.set(...[0, 1, 2].map((k) => (BR[k] + BM * 1.11 * p.turbidity) * SCALE * p.haze) as V3);
    this.lut = new THREE.DataTexture(px, W, H, THREE.RGBAFormat, THREE.HalfFloatType); this.lut.minFilter = this.lut.magFilter = THREE.LinearFilter; this.lut.wrapS = THREE.RepeatWrapping; this.lut.needsUpdate = true;
  }
  dispose() { this.lut.dispose(); }
}
