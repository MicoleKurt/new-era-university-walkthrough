// node blender/goods.mjs GOODS_DIR [PROPS.glb] : puts what goods_make.py made (goods.glb) and where it stands (goods.json of goods_places.py) into props.glb.
// It only adds or replaces nodes of its own names and entries of its own in the node "laid", so it runs on any props.glb, also a second time. After graft.mjs it has to run again, because that writes "laid" anew.
// Needs @gltf-transform/core, /extensions, /functions and meshoptimizer.
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dedup, mergeDocuments, prune, quantize, reorder, unpartition, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , from, to = 'public/models/props.glb'] = process.argv;
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(to);
const root = doc.getRoot();
const scene = root.listScenes()[0];

const drop = (node) => {
  node.listChildren().forEach(drop);
  node.dispose();
};
for (const n of scene.listChildren()) if (n.getExtras().goods === 1) drop(n); // an earlier run
await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }));

const fresh = await io.read(`${from}/goods.glb`);
await fresh.transform(dedup(), weld(), quantize({ quantizePosition: 12, quantizeNormal: 8, quantizeTexcoord: 12, quantizeColor: 10, quantizationVolume: 'mesh', cleanup: false }), reorder({ encoder: MeshoptEncoder, target: 'size', cleanup: false }), dedup());
mergeDocuments(doc, fresh);
const names = new Set(scene.listChildren().map((n) => n.getName()));
for (const s of root.listScenes().slice(1)) {
  for (const n of s.listChildren()) {
    n.setName(`goods_${n.getName()}`); // plants have names like ball_red too
    if (names.has(n.getName())) throw new Error(`props.glb has another "${n.getName()}"`);
    scene.addChild(n.setExtras({ goods: 1 }));
  }
  s.dispose();
}
for (const m of root.listMaterials()) if (m.getName().startsWith('GOODS_')) m.setDoubleSided(false);

const { tableware, ...placed } = JSON.parse(fs.readFileSync(`${from}/goods.json`));
const laid = scene.listChildren().find((n) => n.getName() === 'laid');
const extras = laid.getExtras();
const instances = Object.fromEntries(Object.entries(extras.instances).filter(([k]) => !(extras.goodsKinds ?? []).includes(k)));
for (const [kind, rows] of Object.entries(tableware)) if (instances[kind]) instances[kind] = rows;
const own = {};
for (const things of Object.values(placed)) for (const [kind, rows] of Object.entries(things)) (own[`goods_${kind}`] ??= []).push(...rows);
laid.setExtras({ ...extras, instances: { ...instances, ...own }, goodsKinds: Object.keys(own) });
const missing = Object.keys(own).filter((k) => !scene.listChildren().some((n) => n.getName() === k));
if (missing.length > 0) console.warn('no model for', missing.join(' '));

await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }), unpartition());
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
const before = fs.statSync(to).size;
await io.write(to, doc);
console.log('props.glb', before, '->', fs.statSync(to).size, 'bytes;', Object.keys(own).length, 'kinds,', Object.values(own).flat().length, 'things');
