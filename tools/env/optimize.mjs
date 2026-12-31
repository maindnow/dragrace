// node optimize.mjs <node_modules> <in.glb> <out.glb> <maxTextureSize> <compress 0|1>
import { createRequire } from 'node:module';
import path from 'node:path';

const [mods, input, output, size, compress] = process.argv.slice(2);
const req = createRequire(path.resolve(mods, 'x.js'));
const { NodeIO } = req('@gltf-transform/core');
const { ALL_EXTENSIONS } = req('@gltf-transform/extensions');
const { dedup, prune, textureCompress, meshopt, weld } = req('@gltf-transform/functions');
const { MeshoptEncoder } = req('meshoptimizer');
const sharp = req('sharp');

await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(input);
for (const m of doc.getRoot().listMaterials()) {
  // cut-outs instead of blending: no sorting, shadows work
  if (/fence_wire/i.test(m.getName())) m.setAlphaMode('MASK').setAlphaCutoff(0.4).setDoubleSided(true);
}
// Blender's exporter can write texCoord -1 for joined meshes; every prop has a single UV set
for (const m of doc.getRoot().listMaterials()) {
  for (const slot of ['BaseColor', 'Emissive', 'Normal', 'Occlusion', 'MetallicRoughness']) {
    const info = m[`get${slot}TextureInfo`]();
    if (info && info.getTexCoord() < 0) info.setTexCoord(0);
  }
}
const steps = [dedup({ keepUniqueNames: true }), weld(), prune({ keepLeaves: true, keepExtras: true, keepAttributes: true, keepSolidTextures: true }),
  textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [Number(size), Number(size)], quality: 78 })];
if (compress === '1') steps.push(meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await doc.transform(...steps);
await io.write(output, doc);
