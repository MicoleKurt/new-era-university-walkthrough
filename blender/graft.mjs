// node blender/graft.mjs [STREET.glb] [PROPS.glb] : puts what close_ups.py made into public/models/props.glb, in the place of the old vehicles and street furniture. Plants stay as they are.
// Needs @gltf-transform/core, /extensions, /functions and meshoptimizer.
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { mergeDocuments, prune, unpartition } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , from = 'renders/tmp/street/public/models/street.glb', to = 'public/models/props.glb'] = process.argv;
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const { colours, laid, settled } = JSON.parse(fs.readFileSync(from.replace(/public\/models\/street\.glb$/, 'street.json')));
const doc = await io.read(to);
const root = doc.getRoot();
const scene = root.listScenes()[0];
const old = new Map(scene.listChildren().map((n) => [n.getName(), n]));
const fresh = await io.read(from);
// places in the shared pictures lie between 0 and 1, so 16 bits do for them
for (const uv of new Set(fresh.getRoot().listMeshes().flatMap((m) => m.listPrimitives().map((p) => p.getAttribute('TEXCOORD_0'))))) {
  const all = Array.from({ length: uv.getCount() }, (_, i) => uv.getElement(i, [])).flat();
  if (all.every((v) => v >= 0 && v <= 1)) uv.setArray(Uint16Array.from(all, (v) => Math.round(v * 65535))).setNormalized(true);
}
mergeDocuments(doc, fresh);
const added = root.listScenes().filter((s) => s !== scene).flatMap((s) => s.listChildren());
root.listScenes().slice(1).forEach((s) => s.dispose());

const drop = (node) => {
  node.listChildren().forEach(drop);
  node.dispose();
};
const linear = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
const paints = new Map();
/** Cars of all colours share their shape; only the paint is a material of its own. */
function paint(material, name, [hex, metal]) {
  const key = `CARPAINT_${metal > 0.3 ? 1 : 0}_${name}`;
  if (!paints.has(key)) paints.set(key, material.clone().setName(key).setBaseColorFactor([...linear(hex), 1]).setMetallicFactor(metal > 0.3 ? 0.35 : 0));
  return paints.get(key);
}

for (const node of added) {
  const name = node.getName();
  if (!name.startsWith('body_')) {
    if (old.has(name)) drop(old.get(name));
    scene.addChild(node);
    continue;
  }
  const body = name.slice(5);
  node.traverse((n) => n.getMesh()?.listPrimitives().forEach((p) => p.getMaterial().getName() !== 'VEHICLE_glass' && p.setAttribute('COLOR_0', null)));
  for (const [tone, look] of Object.entries(colours[body])) {
    const kind = `${body}_${tone}`;
    if (old.has(kind)) drop(old.get(kind));
    const car = doc.createNode(kind);
    const copy = (n, parent) => {
      const c = doc.createNode(`${n.getName()}_${tone}`).setMatrix(n.getMatrix());
      const mesh = n.getMesh();
      if (mesh) {
        const m = mesh.clone().setName(`${mesh.getName()}_${tone}`);
        for (const p of mesh.listPrimitives()) {
          if (!p.getMaterial().getName().startsWith('CARPAINT')) continue;
          m.removePrimitive(p).addPrimitive(p.clone().setMaterial(paint(p.getMaterial(), tone, look)));
        }
        c.setMesh(m);
      }
      parent.addChild(c);
      n.listChildren().forEach((q) => copy(q, c));
    };
    node.listChildren().forEach((n) => copy(n, car));
    scene.addChild(car);
  }
  drop(node);
}
for (const m of root.listMaterials()) if (m.getName() === 'VEHICLE_glass') m.setAlphaMode('BLEND').setBaseColorFactor([1, 1, 1, 1]).setDoubleSided(false);
// where the tableware stands, and vehicles that move a little, see props.ts
old.get('laid')?.dispose();
scene.addChild(doc.createNode('laid').setExtras({ instances: laid, settled }));

await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }), unpartition());
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
const before = fs.statSync(to).size;
await io.write(to, doc);
console.log('props.glb', before, '->', fs.statSync(to).size, 'bytes;', root.listMeshes().length, 'meshes,', root.listMaterials().length, 'materials');
