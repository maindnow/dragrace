// node tools/blender/validate_cars.mjs [carId …] – checks every car GLB against docs/ARCHITECTURE.md
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { MeshoptDecoder } from 'meshoptimizer';
const root = fileURLToPath(new URL('../../', import.meta.url));
const types = readFileSync(root + 'src/core/types.ts', 'utf8');
const IDS = [...types.match(/CAR_IDS[^=]*=\s*\[([^\]]+)\]/)[1].matchAll(/'(\w+)'/g)].map((m) => m[1]);
const PARTS = Object.fromEntries([...types.match(/PART_COUNTS[^=]*=\s*\{([^}]+)\}/)[1].matchAll(/(\w+):\s*(\d+)/g)].map((m) => [m[1], +m[2]]));
const STRICT = { length: [3.8, 5.4], width: [1.65, 2.3], height: [1.0, 1.6], wheelbase: [2.35, 3.05], radius: [0.3, 0.37] };
/** barn-only classics: own limits, no tuning parts */
const CLASSICS = JSON.parse(readFileSync(root + 'tools/blender/classics.json', 'utf8'));
const MATS = new Set('Paint PaintSecondary Glass GlassDark Trim Gloss Chrome Carbon HeadlightGlass HeadlightEmit TailGlass TailEmit SignalEmit Interior InteriorAccent Underbody Plate Grille'.split(' '));
const NEED = 'Paint Glass Trim Chrome HeadlightEmit TailEmit Interior Underbody Plate'.split(' ');
const EMPTIES = 'wheel_FL wheel_FR wheel_RL wheel_RR exhaust_L exhaust_R headlight_L headlight_R taillight_L taillight_R plate_R driver_head'.split(' ');
await MeshoptDecoder.ready;
const CT = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const NC = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
let bad = 0;

function read(path) {
  const b = readFileSync(path), n = b.readUInt32LE(12);
  const g = JSON.parse(b.toString('utf8', 20, 20 + n)), bin = b.subarray(20 + n + 8), views = [];
  const view = (i) => views[i] ??= (() => {
    const v = g.bufferViews[i], x = v.extensions?.EXT_meshopt_compression;
    if (!x) return { d: Uint8Array.prototype.slice.call(bin, v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength), s: v.byteStride ?? 0 };
    const d = new Uint8Array(x.count * x.byteStride);
    MeshoptDecoder.decodeGltfBuffer(d, x.count, x.byteStride, bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength), x.mode, x.filter);
    return { d, s: x.byteStride };
  })();
  const acc = (i) => {
    const a = g.accessors[i], { d, s } = view(a.bufferView), T = CT[a.componentType], c = NC[a.type], out = new Float64Array(a.count * c), st = s || T.BYTES_PER_ELEMENT * c;
    const dv = new DataView(d.buffer, d.byteOffset), get = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType];
    const k = a.normalized ? { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[a.componentType] : 1;
    for (let j = 0; j < a.count; j++) for (let q = 0; q < c; q++) out[j * c + q] = dv[get]((a.byteOffset ?? 0) + j * st + q * T.BYTES_PER_ELEMENT, true) / k;
    return out;
  };
  return { g, acc, size: b.length };
}

function check(id, lod) {
  const path = `${root}public/assets/cars/${id}${lod ? '_lod' : ''}.glb`, err = [], classic = CLASSICS.cars[id], LIM = classic ? CLASSICS.limits : STRICT, out = (k, v) => v < LIM[k][0] - 0.0005 || v > LIM[k][1] + 0.0005;
  const E = (m) => err.push(m);
  if (!existsSync(path)) { console.log(`✗ ${id}${lod ? '_lod' : ''}: file missing`); bad++; return; }
  const { g, acc, size } = read(path);
  if (!(g.extensionsRequired ?? []).includes('EXT_meshopt_compression')) E('not meshopt compressed');
  const N = Object.fromEntries(g.nodes.map((n) => [n.name, n]));
  for (const n of g.nodes) if (n.scale || n.rotation || n.matrix) E(`node ${n.name} has scale/rotation`);
  const parts = Object.entries(PARTS).flatMap(([s, c]) => Array.from({ length: c }, (_, i) => `part_${s}_${i}`));
  for (const n of ['body', ...parts, ...EMPTIES]) if (!N[n]) E(`node ${n} missing`);
  for (const n of g.nodes) if (/^part_/.test(n.name) && !parts.includes(n.name)) E(`unexpected ${n.name}`);
  for (const [s, c] of Object.entries(PARTS)) for (let i = 1; i < c; i++) if ((N[`part_${s}_${i}`]?.mesh === undefined) !== !!classic) E(classic ? `part_${s}_${i}: a classic has no tuning parts` : `part_${s}_${i} is empty`);
  if (!!N.wheel_FL?.extras?.era !== !!classic) E(classic ? 'wheel_FL without extras.era' : 'extras.era is only for classics'); if (classic && !!N.wheel_FL?.extras?.era?.open !== !!classic.open) E('open wheels: car file and classics.json disagree');
  const used = new Set(); let tris = 0, stock = 0, dc = 0;
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let nan = 0, badN = 0, flipped = 0, faces = 0, aoMin = 1, aoMax = 0, roofZ = 0;
  for (const n of g.nodes) {
    if (n.mesh === undefined) continue;
    const seen = new Set();
    for (const p of g.meshes[n.mesh].primitives) {
      const m = g.materials[p.material]?.name; used.add(m);
      if (!MATS.has(m)) E(`material ${m} in ${n.name}`);
      if (seen.has(m)) E(`${n.name}: material ${m} not merged`); seen.add(m);
      const P = acc(p.attributes.POSITION), Q = acc(p.attributes.NORMAL), I = acc(p.indices);
      if (p.attributes._AO === undefined) E(`${n.name}/${m}: no _AO`); else for (const a of acc(p.attributes._AO)) { aoMin = Math.min(aoMin, a); aoMax = Math.max(aoMax, a); }
      if (g.accessors[p.attributes.POSITION].componentType !== 5126) E(`${n.name}/${m}: quantised positions`);
      tris += I.length / 3; const st = n.name === 'body' || /_0$/.test(n.name); if (st) { stock += I.length / 3; dc++; }
      for (let i = 0; i < P.length; i++) { if (!Number.isFinite(P[i])) nan++; if (st) { lo[i % 3] = Math.min(lo[i % 3], P[i]); hi[i % 3] = Math.max(hi[i % 3], P[i]); } }
      for (let i = 0; i < Q.length; i += 3) { const l = Math.hypot(Q[i], Q[i + 1], Q[i + 2]); if (!(Math.abs(l - 1) < 0.02)) badN++; }
      if (!lod) for (let i = 0; i < I.length; i += 3) {
        const [a, b, c] = [I[i] * 3, I[i + 1] * 3, I[i + 2] * 3], u = [0, 1, 2].map((k) => P[b + k] - P[a + k]), v = [0, 1, 2].map((k) => P[c + k] - P[a + k]);
        const x = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], L = Math.hypot(...x); if (L < 2e-6) continue;
        faces++; if ([0, 1, 2].reduce((s, k) => s + x[k] * (Q[a + k] + Q[b + k] + Q[c + k]), 0) < -0.3 * L) flipped++;
      }
    }
  }
  if (!lod) for (const m of NEED) if (!used.has(m)) E(`material ${m} not used`);
  if (tris > (lod ? 12000 : 90000)) E(`${tris} triangles`);
  if (nan) E(`${nan} NaN positions`); if (badN) E(`${badN} normals not unit length`); if (flipped > faces * 0.002) E(`${flipped}/${faces} faces against their normals`);
  if (aoMax < 0.8 || aoMin > 0.5) E(`_AO range ${aoMin.toFixed(2)}…${aoMax.toFixed(2)}`);
  const d = [hi[0] - lo[0], hi[1], hi[2] - lo[2]];
  if (classic?.open) for (const w of ['FR', 'RR']) { const q = N['wheel_' + w]; d[0] = Math.max(d[0], 2 * (q.translation[0] + q.extras.width / 2)); }   // wheels beside the body count
  if (out('length', d[2])) E(`length ${d[2].toFixed(2)}`); if (out('width', d[0])) E(`width ${d[0].toFixed(2)}`); if (out('height', d[1])) E(`height ${d[1].toFixed(2)}`);
  if (lo[1] < 0.03) E(`below ground clearance: ${lo[1].toFixed(3)}`); if (Math.abs(lo[0] + hi[0]) > 0.02) E('not centred in x');
  const T = (n) => N[n]?.translation ?? [0, 0, 0], [fl, fr, rl, rr] = ['FL', 'FR', 'RL', 'RR'].map((w) => T('wheel_' + w));
  if (!(fl[2] < 0 && fr[2] < 0 && rl[2] > 0 && rr[2] > 0)) E('front axle must be at -Z'); if (!(fl[0] < 0 && rl[0] < 0 && fr[0] > 0 && rr[0] > 0)) E('left wheels must be at -X');
  if (Math.abs(fl[2] + rl[2]) > 0.02) E('origin not between the axles');
  const wb = rl[2] - fl[2]; if (out('wheelbase', wb)) E(`wheelbase ${wb.toFixed(2)}`);
  for (const w of ['FL', 'FR', 'RL', 'RR']) { const e = N['wheel_' + w]?.extras; if (!e?.radius || !e?.width) E(`wheel_${w} extras`); else if (Math.abs(T('wheel_' + w)[1] - e.radius) > 0.02) E(`wheel_${w} not on the ground`); if (e && out('radius', e.radius)) E(`wheel radius ${e.radius}`); }
  if (T('headlight_L')[2] > -1 || T('taillight_L')[2] < 1 || T('plate_R')[2] < 1 || T('exhaust_L')[2] < 1) E('lamps/plate/exhaust on the wrong end');
  if (!(T('headlight_L')[0] < 0 && T('taillight_L')[0] < 0)) E('left lamps must be at -X');
  console.log(`${err.length ? '✗' : '✓'} ${(id + (lod ? '_lod' : '')).padEnd(12)} ${String(tris).padStart(6)} tris (stock ${stock}, ${dc} prims)  ${d.map((x) => x.toFixed(2)).join(' × ')} m  wb ${wb.toFixed(2)}  AO ${aoMin.toFixed(2)}–${aoMax.toFixed(2)}  ${(size / 1024).toFixed(0)} kB`);
  for (const e of err) console.log('    ' + e); if (err.length) bad++;
}

function wheels() {
  const path = root + 'public/assets/cars/wheels.glb', err = [];
  if (!existsSync(path)) { console.log('✗ wheels: missing'); bad++; return; }
  const { g, acc, size } = read(path), N = Object.fromEntries(g.nodes.map((n) => [n.name, n])); let t = 0;
  for (const n of [...Array.from({ length: 19 }, (_, i) => 'rim_' + i), 'tire', 'disc', 'caliper', 'drum']) {
    if (N[n]?.mesh === undefined) { err.push(n + ' missing'); continue; }
    const hi = [0, 0, 0]; const ms = new Set();
    for (const p of g.meshes[N[n].mesh].primitives) { ms.add(g.materials[p.material].name); acc(p.attributes.POSITION).forEach((x, i) => { hi[i % 3] = Math.max(hi[i % 3], Math.abs(x)); }); t += g.accessors[p.indices].count / 3; if (p.attributes._AO === undefined) err.push(n + ' no _AO'); }
    if (n === 'tire' && (Math.abs(hi[1] - 1) > 0.01 || Math.abs(hi[0] - 0.35) > 0.01)) err.push('tire size ' + hi);
    if (/^rim/.test(n) && (Math.abs(hi[1] - 0.70) > 0.03 || !ms.has('Rim'))) err.push(`${n} radius ${hi[1].toFixed(3)} / ${[...ms]}`);
    if (n === 'caliper' && !ms.has('Caliper')) err.push('caliper material');
  }
  console.log(`${err.length ? '✗' : '✓'} wheels       ${t} tris  ${(size / 1024).toFixed(0)} kB`); err.forEach((e) => console.log('    ' + e)); if (err.length) bad++;
}
const barn = [...readFileSync(root + 'src/sim/cars.ts', 'utf8').matchAll(/id: '(\w+)'[^\n]*barnOnly: true/g)].map((m) => m[1]).sort().join(), listed = Object.keys(CLASSICS.cars).sort().join();
if (barn !== listed) { console.log(`✗ classics.json lists ${listed}, src/sim/cars.ts has barnOnly for ${barn}`); bad++; }
const want = process.argv.slice(2);
for (const id of want.length ? want : IDS) { check(id, false); check(id, true); }
if (!want.length) wheels();
console.log(bad ? `${bad} file(s) failed` : 'all cars valid'); process.exit(bad ? 1 : 0);
