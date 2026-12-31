// raw GLB → deduplicated, quantised, meshopt-compressed GLB.
// Needs a folder with: npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer – pass it as GLTF_TOOLS=/path/ (trailing slash). Python: pip install bpy numpy scipy shapely mapbox_earcut mapbox-vector-tile pillow
import {createRequire} from 'module';
const dir=process.env.GLTF_TOOLS||'/tmp/claude-0/s/299482807655/scratchpad/cities/tools/';
const r=createRequire(dir);
const {NodeIO}=r('@gltf-transform/core');const {EXTMeshoptCompression,KHRMeshQuantization}=r('@gltf-transform/extensions');
const {weld,quantize,reorder}=r('@gltf-transform/functions');const {MeshoptEncoder,MeshoptDecoder}=r('meshoptimizer');
await MeshoptEncoder.ready;await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMeshQuantization]).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const d=await io.read(process.argv[2]);
await d.transform(weld(),reorder({encoder:MeshoptEncoder}),quantize({pattern:/^(POSITION|NORMAL)$/,quantizePosition:16,quantizeNormal:8}));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});
await io.write(process.argv[3],d);
