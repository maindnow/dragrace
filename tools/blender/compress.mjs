// node compress.mjs in.glb out.glb [in out ...] – meshopt compression without node scaling.
// Needs @gltf-transform/{core,extensions,functions} and meshoptimizer in $NEON_NODE/node_modules.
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
}
