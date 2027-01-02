// node mesh.mjs OUTDIR FILE.glb... : shape and picture places of the 24 near heads, for hairline.py
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {MeshoptDecoder} from 'meshoptimizer';import fs from 'node:fs';
await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});const [,,o,...files]=process.argv;fs.mkdirSync(o,{recursive:true});
for(const f of files){const d=await io.read(f);for(const n of d.getRoot().listNodes()){if(!n.getMesh()||/^Far/.test(n.getName()))continue;for(const p of n.getMesh().listPrimitives()){const k=/^SKIN_([fm]\d+)$/.exec(p.getMaterial().getName())?.[1];if(!k)continue;
 const get=(s,z)=>{const a=p.getAttribute(s),A=new Float32Array(a.getCount()*z),v=[];for(let i=0;i<a.getCount();i++){a.getElement(i,v);A.set(v.slice(0,z),i*z)}return Buffer.from(A.buffer)};
 fs.writeFileSync(`${o}/${k}_v.f32`,get('POSITION',3));fs.writeFileSync(`${o}/${k}_uv.f32`,get('TEXCOORD_0',2));fs.writeFileSync(`${o}/${k}_t.u32`,Buffer.from(Uint32Array.from(p.getIndices().getArray()).buffer))}}}
