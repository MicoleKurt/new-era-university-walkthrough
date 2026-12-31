// node skin.mjs FILE.glb... : puts the pictures of skin.py (made/skin) in, in place. A mark on the material (extras.skin) keeps a second run from sharpening twice.
import fs from 'node:fs';import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
await MeshoptDecoder.ready;await MeshoptEncoder.ready;const K=new URL('.',import.meta.url).pathname+'made/skin/';
for(const file of process.argv.slice(2)){const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder}),d=await io.read(file),was=fs.statSync(file).size;let n=0;
 for(const m of d.getRoot().listMaterials()){const k=/^BODY_(\w+)$/.exec(m.getName())?.[1];if(!k||m.getExtras().skin||!fs.existsSync(`${K}${k}_body.webp`))continue;m.getBaseColorTexture().setImage(new Uint8Array(fs.readFileSync(`${K}${k}_body.webp`)));m.getNormalTexture().setImage(new Uint8Array(fs.readFileSync(`${K}${k}_bnor.webp`)));m.setExtras({...m.getExtras(),skin:1});n++}
 await io.write(file,d);console.log(file.split('/').pop(),n,'bodies',was,'->',fs.statSync(file).size)}
