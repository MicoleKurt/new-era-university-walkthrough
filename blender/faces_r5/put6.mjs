// node put6.mjs DUMP FILE.glb... : puts the heads of hair6.py into the files, with other numbers of points.
import fs from 'node:fs';import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
await MeshoptDecoder.ready;await MeshoptEncoder.ready;const [,,D,...files]=process.argv;
for(const file of files){const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder}),d=await io.read(file),dir=D+'/'+file.split('/').pop().replace('.glb','');let n=0;
 d.getRoot().listNodes().filter(x=>x.getMesh()).forEach((node,ni)=>node.getMesh().listPrimitives().forEach((p,k)=>{const f=`${dir}/${ni}_${k}_`;if(!fs.existsSync(f+'I.full'))return;if(!fs.statSync(f+'I.full').size){node.getMesh().removePrimitive(p);n++;return}const B=s=>{const b=fs.readFileSync(f+s+'.full');return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)};
  for(const s of p.listSemantics()){const a=p.getAttribute(s),z=a.getElementSize(),v=new Float32Array(B(s)),c=v.length/z;
   if(s==='POSITION'){p.setAttribute(s,a.clone().setNormalized(false).setArray(Float32Array.from(v,x=>Math.round(x*16384)/16384)));continue}
   const b=a.clone().setArray(new (a.getArray().constructor)(v.length));for(let i=0;i<c;i++){const e=[...v.subarray(i*z,i*z+z)];if(s==='WEIGHTS_0'&&a.getArray() instanceof Uint8Array){const w=e.map(x=>Math.round(x*255));w[w.indexOf(Math.max(...w))]+=255-w.reduce((x,y)=>x+y,0);b.setElement(i,w.map(x=>x/255))}else b.setElement(i,e)}p.setAttribute(s,b)}
  const I=new Uint32Array(B('I'));p.setIndices(p.getIndices().clone().setArray(Uint16Array.from(I)));node.getMesh().setExtras({...node.getMesh().getExtras(),hair6:1});n++}));
 if(!n)continue;for(const a of d.getRoot().listAccessors())if(a.listParents().length<2)a.dispose();
 d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});const was=fs.statSync(file).size;await io.write(file,d);console.log(file.split('/').pop(),n,'parts',was,'->',fs.statSync(file).size)}
