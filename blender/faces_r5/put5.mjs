// node put5.mjs DUMP FILE.glb... : puts the shapes of shape5.py into the files, in place. A mark (extras.r5) tells that a mesh has them.
import fs from 'node:fs';import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
await MeshoptDecoder.ready;await MeshoptEncoder.ready;const [,,D,...files]=process.argv;
for(const file of files){const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder}),d=await io.read(file),dir=D+'/'+file.split('/').pop().replace('.glb',''),done=new Map();let n=0;
 d.getRoot().listNodes().filter(x=>x.getMesh()).forEach((node,ni)=>node.getMesh().listPrimitives().forEach((p,k)=>{const f=`${dir}/${ni}_${k}_`;if(!fs.existsSync(f+'POSITION.new'))return;const R=s=>{const b=fs.readFileSync(f+s+'.new');return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
  const P=p.getAttribute('POSITION'),N=p.getAttribute('NORMAL'),v=R('POSITION'),m=R('NORMAL');if(v.length!==P.getCount()*3)throw new Error(f+': another number of points');const e=[];
  let q=done.get(P);if(!q){q=P.clone().setArray(Float32Array.from(v,x=>Math.round(x*16384)/16384)).setNormalized(false);done.set(P,q)}let o=done.get(N);if(!o){o=N.clone();for(let i=0;i<N.getCount();i++)o.setElement(i,[m[i*3],m[i*3+1],m[i*3+2]]);done.set(N,o)}
  p.setAttribute('POSITION',q).setAttribute('NORMAL',o);node.getMesh().setExtras({...node.getMesh().getExtras(),r5:1});n++}));
 for(const a of d.getRoot().listAccessors())if(a.listParents().length<2)a.dispose();
 d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});const was=fs.statSync(file).size;await io.write(file,d);console.log(file.split('/').pop(),n,'parts',was,'->',fs.statSync(file).size)}
