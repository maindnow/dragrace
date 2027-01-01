/** Tolerant asset access: everything returns null instead of throwing when a file is missing. */
import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { CarId } from '../core/types';
import type { SceneId } from './drafts';

interface TexInfo { path: string; dims?: [number, number]; tile_m?: number | [number, number]; size_m?: [number, number]; colorSpace?: string }
export interface Manifest {
  hdri: Record<string, TexInfo & { backdrop?: TexInfo }>;
  textures: Record<string, { tile_m: number | [number, number]; maps: Record<string, TexInfo> }>;
  windows: Record<string, { tile_m: [number, number]; grid: [number, number]; maps: Record<string, TexInfo> }>;
  fx: Record<string, TexInfo>; signs: Record<string, TexInfo>;
  props?: Record<string, { path: string; triangles?: number; dims?: number[] }>;
}
export interface CityJson {
  lamps?: { pos: number[]; color?: string; intensity?: number; prop?: string }[];
  signs?: { pos: number[]; rotY: number; w: number; h: number; text?: string; color?: string; sign?: string; image?: string }[];
  props?: { prop: string; pos: number[]; rotY?: number; scale?: number }[];
  crowd?: { pos: number[]; rotY?: number }[];
  trees?: { pos: number[]; rotY?: number; scale?: number; prop?: string }[];
  tunnel?: { z0: number; z1: number; halfWidth?: number; height?: number };
  wires?: number[][][]; water?: { x0: number; x1: number; z0: number; z1: number; y: number }[];
  fog?: { color?: string; density?: number }; materials?: Record<string, { texture?: string; kind?: string; windows?: string }>;
  [k: string]: unknown;
}

const NONE = new Uint8Array(0);
const BASE = (import.meta.env?.BASE_URL ?? './') + 'assets/';
const ENV = BASE + 'env/';

/**
 * KTX2 / Basis Universal: ETC1S becomes ETC2, UASTC becomes ASTC 4x4 on the phone, transcoded in workers from local js/wasm.
 * Without any compressed format the transcoder answers with RGBA8, so there is no webp copy in the app.
 * The workers (own wasm heaps) are shut down when nothing was loaded for some seconds and come back on demand.
 */
class Basis {
  private l: KTX2Loader | null = null; private busy = 0; private timer = 0; private ext: { has(n: string): boolean; get(n: string): unknown } | null = null;
  constructor(private gltf: GLTFLoader) {}
  private loader(): KTX2Loader {
    if (this.l) return this.l;
    if (!this.ext) {   // ask a throwaway context which formats the GPU has
      const gl = document.createElement('canvas').getContext('webgl2'), m = new Map<string, unknown>();
      for (const n of ['WEBGL_compressed_texture_astc', 'WEBGL_compressed_texture_etc', 'WEBGL_compressed_texture_etc1', 'WEBGL_compressed_texture_s3tc', 'EXT_texture_compression_bptc', 'WEBGL_compressed_texture_pvrtc']) {
        const e = gl?.getExtension(n) as { getSupportedProfiles?(): string[] } | null | undefined; if (e) { const p = e.getSupportedProfiles?.() ?? []; m.set(n, { getSupportedProfiles: () => p }); }
      }
      gl?.getExtension('WEBGL_lose_context')?.loseContext(); this.ext = { has: (n) => m.has(n), get: (n) => m.get(n) };
    }
    this.l = new KTX2Loader().detectSupport({ extensions: this.ext } as unknown as THREE.WebGLRenderer); this.gltf.setKTX2Loader(this.l); return this.l;
  }
  /** keeps the transcoder alive while f runs */
  async use<T>(f: (l: KTX2Loader) => Promise<T>): Promise<T> {
    clearTimeout(this.timer); this.busy++;
    try { return await f(this.loader()); }
    finally { if (!--this.busy) this.timer = setTimeout(() => { if (!this.busy) { this.l?.dispose(); this.l = null; } }, 8000) as unknown as number; }
  }
}

export class Assets {
  readonly env = ENV;
  manifest: Manifest = { hdri: {}, textures: {}, windows: {}, fx: {}, signs: {}, props: {} };
  private gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  private texL = new THREE.TextureLoader(); private basis = new Basis(this.gltf);
  private texCache = new Map<string, Promise<THREE.Texture | null>>();
  private glbCache = new Map<string, Promise<GLTF | null>>();
  /** dev override: use this GLB when a car file is missing */
  fallbackCar: string | null = null;
  missing: string[] = [];

  async init() { const m = await this.json<Manifest>(ENV + 'manifest.json'); if (m) this.manifest = { ...this.manifest, ...m }; }

  private async json<T>(url: string): Promise<T | null> {
    try { const r = await fetch(url); if (!r.ok || !(r.headers.get('content-type') ?? 'json').includes('json')) { this.missing.push(url); return null; } return await r.json() as T; } catch { this.missing.push(url); return null; }
  }
  /** cached GLB */
  glb(url: string): Promise<GLTF | null> {
    let p = this.glbCache.get(url);
    if (!p) {
      p = (async () => {
        try {
          const r = await fetch(url); if (!r.ok) throw 0;
          const b = await r.arrayBuffer(); if (new Uint32Array(b, 0, 1)[0] !== 0x46546c67) throw 0;
          return await this.basis.use(() => this.gltf.parseAsync(b, ''));
        } catch { this.missing.push(url); return null; }
      })();
      this.glbCache.set(url, p);
    }
    return p;
  }
  forgetGlb(url: string) { this.glbCache.delete(url); }
  async car(id: CarId, lod: boolean): Promise<GLTF | null> {
    const g = await this.glb(`${BASE}cars/${id}${lod ? '_lod' : ''}.glb`);
    if (g) return g; if (this.fallbackCar) return lod ? null : this.glb(this.fallbackCar);
    return id === 'kumotori' ? null : this.car('kumotori', lod);   // a finished car stands in for one that is not delivered yet
  }
  wheels() { return this.glb(`${BASE}cars/wheels.glb`); }
  /** drop parsed car files that are not needed any more (the merged buffers live in the rigs) */
  releaseCars(keep: CarId[]) { for (const k of [...this.glbCache.keys()]) if (k.includes('/cars/') && !k.includes('wheels') && !keep.some((c) => k.includes('/' + c))) this.glbCache.delete(k); }
  city(id: SceneId | 'trees') { return this.glb(`${ENV}cities/${id}.glb`); }
  cityJson(id: SceneId) { return this.json<CityJson>(`${ENV}cities/${id}.json`); }
  /** facade module maps (wave function collapse), 64 × 64 cells per style */
  async facades(): Promise<THREE.DataTexture | null> {
    try { const r = await fetch(`${ENV}cities/facades.bin`); if (!r.ok) throw 0; const b = new Uint8Array(await r.arrayBuffer()); if (b.length % 4096) throw 0; const t = new THREE.DataTexture(b, 64, b.length / 64, THREE.RedFormat); t.needsUpdate = true; return t; } catch { this.missing.push('facades.bin'); return null; }
  }
  forgetCity(id: SceneId | 'trees') { this.glbCache.delete(`${ENV}cities/${id}.glb`); }
  prop(name: string): Promise<GLTF | null> { const p = this.manifest.props?.[name]; return p ? this.glb(ENV + p.path) : Promise.resolve(null); }

  private tex(info: TexInfo | undefined, repeat: boolean, aniso = 4): Promise<THREE.Texture | null> {
    if (!info) return Promise.resolve(null);
    const url = ENV + info.path; let p = this.texCache.get(url);
    if (!p) {
      const ktx = url.endsWith('.ktx2');
      p = (ktx ? this.basis.use((l): Promise<THREE.Texture> => l.loadAsync(url)) : this.texL.loadAsync(url)).then((t) => {
        t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = aniso; t.name = info.path;
        t.colorSpace = info.colorSpace === 'srgb' ? THREE.SRGBColorSpace : THREE.NoColorSpace;
        // surfaces are reloaded with every scene: once on the GPU the transcoded copy in memory is useless
        if (ktx && info.path.startsWith('textures/')) t.onUpdate = () => { for (const m of (t as THREE.CompressedTexture).mipmaps ?? []) (m as { data: Uint8Array }).data = NONE; t.onUpdate = null; };
        return t;
      }).catch(() => { this.missing.push(url); return null; });
      this.texCache.set(url, p);
    }
    return p;
  }
  surface(key: string, map: string, aniso = 4) { return this.tex(this.manifest.textures[key]?.maps[map], true, aniso); }
  tile(key: string): [number, number] { const t = this.manifest.textures[key]?.tile_m ?? this.manifest.windows[key]?.tile_m ?? 2; return Array.isArray(t) ? t : [t, t]; }
  window(key: string, map: string) { return this.tex(this.manifest.windows[key]?.maps[map], true); }
  fx(key: string, repeat = true) { return this.tex(this.manifest.fx[key], repeat); }
  sign(key: string) { return this.tex(this.manifest.signs[key], false); }
  backdrop(key: string) { return this.tex(this.manifest.hdri[key]?.backdrop, true); }
  async hdri(key: string): Promise<THREE.DataTexture | null> {
    const h = this.manifest.hdri[key]; if (!h) return null;
    try { const t = await new HDRLoader().setDataType(THREE.HalfFloatType).loadAsync(ENV + h.path); t.mapping = THREE.EquirectangularReflectionMapping; return t; } catch { this.missing.push(h.path); return null; }
  }
  /** free textures of the previous scene, keep the ones whose path matches */
  async releaseTextures(keep: (path: string) => boolean) {
    for (const [k, p] of [...this.texCache]) if (!keep(k)) { this.texCache.delete(k); (await p)?.dispose(); }
  }
}
