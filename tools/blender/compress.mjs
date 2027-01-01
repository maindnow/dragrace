// node compress.mjs in.glb out.glb [in out ...] – meshopt compression without node scaling.
// Needs @gltf-transform/{core,extensions,functions} and meshoptimizer in $NEON_NODE/node_modules.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const req = createRequire((process.env.NEON_NODE ?? process.cwd()) + '/x.js');
const imp = async (n) => import(pathToFileURL(req.resolve(n)).href);
const { NodeIO } = await imp('@gltf-transform/core');
const X = await imp('@gltf-transform/extensions');
const { reorder, quantize } = await imp('@gltf-transform/functions');
const { MeshoptEncoder, MeshoptDecoder } = await imp('meshoptimizer');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(X.ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const a = process.argv.slice(2);
for (let i = 0; i < a.length; i += 2) {
  const doc = await io.read(a[i]);
  // positions stay float (no node transforms); normals 16 bit so clear-coat reflections do not band
  await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern: /^NORMAL$/, quantizeNormal: 16 }));
  doc.createExtension(X.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: X.EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(a[i + 1], doc);
  // drop JSON fields that only repeat the glTF defaults (about 15 kB per car)
  const b = readFileSync(a[i + 1]), n = b.readUInt32LE(12), g = JSON.parse(b.subarray(20, 20 + n).toString());
  for (const q of g.accessors) { if (q.normalized === false) delete q.normalized; if (q.byteOffset === 0) delete q.byteOffset; }
  for (const q of g.bufferViews) { if (q.byteOffset === 0) delete q.byteOffset; delete q.target; }
  let j = Buffer.from(JSON.stringify(g)); j = Buffer.concat([j, Buffer.alloc((4 - (j.length % 4)) % 4, 32)]);
  const h = Buffer.from(b.subarray(0, 20)); h.writeUInt32LE(b.length - n + j.length, 8); h.writeUInt32LE(j.length, 12);
  writeFileSync(a[i + 1], Buffer.concat([h, j, b.subarray(20 + n)]));
}
