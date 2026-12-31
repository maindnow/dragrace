// Contract check for the city GLBs: node tools/cities/validate.mjs [city ...]
import {createRequire} from 'module';import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
const r=createRequire(process.env.GLTF_TOOLS||'/tmp/claude-0/s/299482807655/scratchpad/cities/tools/');
const {NodeIO}=r('@gltf-transform/core');const {EXTMeshoptCompression,KHRMeshQuantization}=r('@gltf-transform/extensions');const {MeshoptDecoder}=r('meshoptimizer');
await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions([EXTMeshoptCompression,KHRMeshQuantization]).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const dir=path.join(path.dirname(fileURLToPath(import.meta.url)),'../../public/assets/env/cities');
const L={tris:180000,calls:40,bytes:6*1024*1024};const MAT=/^(Facade_(sandstone|plaster|brick|corrugated|concrete_wall|curtain_wall)|Windows(_\w+)?|Roof|Stone|GlassTower|Water|Foliage|LightWarm|LightCold|Metal|Ground_\w+|Tunnel_\w+)$/;
let bad=0;
for(const c of process.argv.slice(2).length?process.argv.slice(2):['zurich','basel','bern','geneva','lausanne']){
  const f=`${dir}/${c}.glb`,err=[];if(!fs.existsSync(f)){console.log(c,'MISSING');bad++;continue}
  const doc=await io.read(f),J=JSON.parse(fs.readFileSync(`${dir}/${c}.json`,'utf8')),P=[];let block=0,blk='';const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9],mats=new Set;
  for(const n of doc.getRoot().listNodes()){const m=n.getMesh();if(!m)continue;if(!/^(near|mid|skyline|landmark)_/.test(n.getName()))err.push('node name '+n.getName());
    const M=n.getWorldMatrix();
    for(const p of m.listPrimitives()){const a=p.getAttribute('POSITION'),ix=p.getIndices(),N=ix.getCount()/3,v=[],mn=p.getMaterial().getName();mats.add(mn);if(!MAT.test(mn))err.push('material '+mn);
      if(mn.startsWith('Facade')&&!p.getAttribute('TEXCOORD_1'))err.push('no TEXCOORD_1 '+mn);if(!mn.startsWith('Light')&&(!p.getAttribute('_AO')||!p.getAttribute('_LAMP')))err.push('no _AO/_LAMP '+mn);
      const e=[];const b={lo:[1e9,1e9,1e9],hi:[-1e9,-1e9,-1e9]};
      for(let i=0;i<a.getCount();i++){a.getElement(i,e);const q=[M[0]*e[0]+M[12],M[5]*e[1]+M[13],M[10]*e[2]+M[14]];if(q.some(x=>!isFinite(x)))err.push('NaN');v.push(q);for(let k=0;k<3;k++){b.lo[k]=Math.min(b.lo[k],q[k]);b.hi[k]=Math.max(b.hi[k],q[k])}}
      for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],b.lo[k]);hi[k]=Math.max(hi[k],b.hi[k])}
      // clear road: conservative AABB test per triangle, |x|<6.45, y in 0.02..5.0, z in -750..60
      for(let t=0;t<N;t++){const q=[0,1,2].map(k=>v[ix.getScalar(t*3+k)]);const mm=k=>[Math.min(...q.map(x=>x[k])),Math.max(...q.map(x=>x[k]))];const [x0,x1]=mm(0),[y0,y1]=mm(1),[z0,z1]=mm(2);if(x1>-6.45&&x0<6.45&&y1>.02&&y0<5&&z1>-749.9&&z0<60){block++;blk=n.getName()+'/'+mn+' z '+z0.toFixed(0)}}
      // winding must agree with the normals, otherwise back-face culling hides the surface
      {const NN=p.getAttribute('NORMAL');let w=0;const sub=(a,b)=>a.map((x,i)=>x-b[i]);for(let t=0;t<N;t++){const i=[0,1,2].map(k=>ix.getScalar(t*3+k)),[A,B,C]=i.map(k=>v[k]),e1=sub(B,A),e2=sub(C,A),g=[e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]],l=Math.hypot(...g);if(l<.2||l<.15*Math.max(Math.hypot(...e1),Math.hypot(...e2)))continue;   // slivers below quantisation step
        const n=[0,0,0];for(const k of i)NN.getElement(k,[]).forEach((x,j)=>n[j]+=x);if((g[0]*n[0]+g[1]*n[1]+g[2]*n[2])/l<-.3)w++}
      if(w)err.push(`${n.getName()}/${mn}: ${w} tris wound against their normal`)}
      // wall data must be constant per triangle (catches interleaving/stride errors)
      if(mn.startsWith('Facade')){let u=0,k=0;const U=p.getAttribute('TEXCOORD_1'),C=p.getAttribute('COLOR_0'),g=(A,i)=>A.getElement(i,[]);
        for(let t=0;t<N;t++){const i=[0,1,2].map(q=>ix.getScalar(t*3+q));const a=i.map(q=>g(U,q)),c=i.map(q=>g(C,q));if([1,2].some(q=>a[q].some((x,j)=>Math.abs(x-a[0][j])>1e-3))||a[0][0]<.2||a[0][1]<2)u++;if([1,2].some(q=>c[q].some((x,j)=>Math.abs(x-c[0][j])>.005)))k++}
        if(u)err.push(`${mn}: TEXCOORD_1 not constant or implausible on ${u} tris`);if(k)err.push(`${mn}: COLOR_0 not constant on ${k} tris`)}
      P.push({...b,N,mn,name:n.getName()})}}
  // frustum: 78° horizontal, 20:9, eye on the lane, test AABB corners against side planes
  let worst=[0,0,0],T=P.reduce((s,p)=>s+p.N,0);
  for(let z=0;z>=-700;z-=50){let dc=0,t=0;const h=Math.tan(39*Math.PI/180),w=h/2.16;for(const p of P){let out=[0,0,0,0,0];for(let i=0;i<8;i++){const x=i&1?p.hi[0]:p.lo[0],y=(i&2?p.hi[1]:p.lo[1])-2,d=z+6-(i&4?p.hi[2]:p.lo[2]);if(d<.1)out[0]++;if(x>h*d)out[1]++;if(-x>h*d)out[2]++;if(y>w*d)out[3]++;if(-y>w*d)out[4]++}if(!out.includes(8)){dc++;t+=p.N}}if(dc>worst[0])worst=[dc,t,z];}
  const size=fs.statSync(f).size;
  if(block)err.push(`${block} tris on the lane, e.g. ${blk}`);if(worst[1]>L.tris||T>L.tris*1.6)err.push('tris');if(worst[0]>L.calls)err.push('draw calls');if(size>L.bytes)err.push('size');
  for(const k of['lamps','props','signs','crowd','trees']){const w=(J[k]||[]).filter(p=>Math.abs(p.pos[0])<6.5&&p.pos[1]<5&&p.pos[2]>-750&&!/gantry|start_tree/.test(p.prop||''));if(w.length)err.push(`${w.length} ${k} on the lane`)}
  console.log(`${err.length?'FAIL':'OK  '} ${c}: ${T} tris total, worst view ${worst[0]} calls / ${worst[1]} tris at z=${worst[2]}, ${(size/1048576).toFixed(2)} MB, x ${lo[0].toFixed(0)}..${hi[0].toFixed(0)}, y ${lo[1].toFixed(0)}..${hi[1].toFixed(0)}, z ${lo[2].toFixed(0)}..${hi[2].toFixed(0)}, lamps ${J.lamps.length}, props ${J.props.length}\n     materials: ${[...mats].sort().join(' ')}`);
  for(const e of new Set(err))console.log('     ✗ '+e);if(err.length)bad++}
process.exit(bad?1:0);
