// Outlines of all surfaces in the light maps, for calm_light.py. Run it where @gltf-transform and meshoptimizer are installed: node light_outlines.mjs OUT.json
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';import fs from 'fs';
const R=(process.argv[3]??'public')+'/';const L=JSON.parse(fs.readFileSync(R+'data/campus.json')).light;const maps=L.maps;
const names=[...Object.keys(maps),...L.indoor].sort((a,b)=>b.length-a.length);await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder});const out={};
for(const f of fs.readdirSync(R+'models')){if(!/^(campus|gym|library|lokal|professional|school|unlad|around|props)\.glb$/.test(f))continue;const d=await io.read(R+'models/'+f);
 for(const n of d.getRoot().listNodes()){const m=n.getMesh();if(!m)continue;const nm=n.getName()||n.getParentNode()?.getName()||'';const g=names.find(k=>nm.startsWith(k+'_')||nm.startsWith(k+'@'));if(!g||!maps[g])continue;
  for(const p of m.listPrimitives()){const uv=p.getAttribute('TEXCOORD_1');if(!uv||p.getAttribute('TEXCOORD_2'))continue;const N=uv.getCount(),par=Int32Array.from({length:N},(_,i)=>i);const find=i=>{while(par[i]!==i)i=par[i]=par[par[i]];return i};
   const key=new Map(),e=[];for(let i=0;i<N;i++){uv.getElement(i,e);const k=e[0].toFixed(6)+','+e[1].toFixed(6);if(key.has(k))par[find(i)]=find(key.get(k));else key.set(k,i)}
   const ix=p.getIndices();for(let i=0;i<ix.getCount();i+=3){const a=find(ix.getScalar(i));par[find(ix.getScalar(i+1))]=a;par[find(ix.getScalar(i+2))]=a}
   const box=new Map();for(let i=0;i<N;i++){uv.getElement(i,e);const r=find(i);const b=box.get(r)??[9,9,-9,-9];b[0]=Math.min(b[0],e[0]);b[1]=Math.min(b[1],e[1]);b[2]=Math.max(b[2],e[0]);b[3]=Math.max(b[3],e[1]);box.set(r,b)}
   (out[maps[g]]??=[]).push(...box.values())}}}
for(const k in out)console.log(k,out[k].length);fs.writeFileSync(process.argv[2],JSON.stringify(out));
