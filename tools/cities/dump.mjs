// decodes a shipped city GLB into plain arrays for preview.py: node dump.mjs in.glb out.bin out.json
import {createRequire} from 'module';import fs from 'fs';
const r=createRequire(process.env.GLTF_TOOLS||'/tmp/claude-0/s/299482807655/scratchpad/cities/tools/');
const {NodeIO}=r('@gltf-transform/core');const {EXTMeshoptCompression,KHRMeshQuantization}=r('@gltf-transform/extensions');const {MeshoptDecoder}=r('meshoptimizer');
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMeshQuantization]).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const d=await io.read(process.argv[2]),out=[],parts=[];let o=0;
for(const n of d.getRoot().listNodes()){const m=n.getMesh();if(!m)continue;const M=n.getWorldMatrix();
 for(const p of m.listPrimitives()){const e={node:n.getName(),mat:p.getMaterial().getName(),a:{}};
  const put=(k,f,w)=>{parts.push(Buffer.from(f.buffer,f.byteOffset,f.byteLength));e.a[k]=[o,f.length,w];o+=f.byteLength};
  for(const [k,s,w] of [['p','POSITION',3],['n','NORMAL',3],['uv','TEXCOORD_0',2],['uv1','TEXCOORD_1',2],['c','COLOR_0',4],['ao','_AO',1],['lamp','_LAMP',1]]){const A=p.getAttribute(s);if(!A)continue;const f=new Float32Array(A.getCount()*w),q=[];
   for(let i=0;i<A.getCount();i++){A.getElement(i,q);if(k==='p')for(let j=0;j<3;j++)q[j]=q[j]*M[j*5]+M[12+j];for(let j=0;j<w;j++)f[i*w+j]=q[j]}put(k,f,w)}
  put('i',Float32Array.from(p.getIndices().getArray()),1);out.push(e)}}
fs.writeFileSync(process.argv[3],Buffer.concat(parts));fs.writeFileSync(process.argv[4],JSON.stringify(out));
