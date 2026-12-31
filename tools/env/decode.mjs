// node decode.mjs <node_modules> <outDir> <in.glb...> : strip meshopt so Blender can read the shipped files
import { createRequire } from 'node:module';
import path from 'node:path';

const [mods, outDir, ...files] = process.argv.slice(2);
const req = createRequire(path.resolve(mods, 'x.js'));
const { NodeIO } = req('@gltf-transform/core');
const { ALL_EXTENSIONS } = req('@gltf-transform/extensions');
const { MeshoptDecoder } = req('meshoptimizer');
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
for (const f of files) {
  const doc = await io.read(f);
  for (const e of doc.getRoot().listExtensionsUsed()) if (e.extensionName === 'EXT_meshopt_compression') e.dispose();
  await io.write(path.join(outDir, path.basename(f)), doc);
}
