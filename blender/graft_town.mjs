// node blender/graft_town.mjs IN [MODELS] : puts what town_vehicles.py made (IN/town.glb, town.webp, town_orm.webp) into MODELS/traffic.glb and MODELS/props.glb
// (public/models). Replaces only the nodes drive_jeepney and drive_tricycle, the parts close_* of drive_truck, truck_white, bus_white, bus_lightblue and pole_line, and puts
// down the three parked sedans named below in `settled` of the node "laid". Everything else in both files stays as it is, and a second run changes nothing.
// Needs @gltf-transform/core, /extensions, /functions and meshoptimizer.
import fs from 'node:fs';
import path from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import { dedup, mergeDocuments, prune, quantize, reorder, unpartition, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , from, models = 'public/models'] = process.argv;
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
/** Sedans that hung over a kerb: x, z, and how far they move along x, up and along z, and the slope they stand on then. */
const PUT_DOWN = [[-52.14, 10.2, 0, -0.058, -0.25, 0, 0], [-42.44, 10.29, -0.1, -0.058, -0.3, 0, 0], [67.82, 182.75, 0, -0.033, 0, 0.0224, 0.0743]];
const linear = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
const drop = (node) => {
  node.listChildren().forEach(drop);
  node.dispose();
};

async function graft(file, whole, parts, sedans) {
  const to = path.join(models, file);
  const doc = await io.read(to);
  const root = doc.getRoot();
  const scene = root.listScenes()[0];
  const old = new Map(scene.listChildren().map((n) => [n.getName(), n]));
  const had = new Map(root.listMaterials().map((m) => [m.getName(), m]));
  const fresh = await io.read(path.join(from, 'town.glb'));
  for (const n of fresh.getRoot().listScenes()[0].listChildren()) if (!whole.includes(n.getName()) && !parts.includes(n.getName())) drop(n);
  await fresh.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }), dedup({ propertyTypes: ['Accessor', 'Mesh'] }), weld(), quantize({ quantizePosition: 14, quantizeNormal: 8, quantizeTexcoord: 12, quantizeColor: 8, quantizationVolume: 'mesh', cleanup: false }), reorder({ encoder: MeshoptEncoder, target: 'size', cleanup: false }), dedup({ propertyTypes: ['Accessor'] }));
  mergeDocuments(doc, fresh);
  const added = root.listScenes().filter((s) => s !== scene).flatMap((s) => s.listChildren());
  root.listScenes().slice(1).forEach((s) => s.dispose());

  // the materials of the file, and one of its own for the lettering
  let town = had.get('VEHICLE_town');
  town?.getBaseColorTexture()?.setImage(fs.readFileSync(path.join(from, 'town.webp')));
  town?.getMetallicRoughnessTexture()?.setImage(fs.readFileSync(path.join(from, 'town_orm.webp')));
  if (!town) {
    doc.createExtension(EXTTextureWebP).setRequired(true);
    const picture = (name) => doc.createTexture(name).setMimeType('image/webp').setImage(fs.readFileSync(path.join(from, `${name}.webp`)));
    town = doc.createMaterial('VEHICLE_town').setBaseColorTexture(picture('town')).setMetallicRoughnessTexture(picture('town_orm')).setMetallicFactor(1).setRoughnessFactor(1);
  }
  town.setDoubleSided(true);
  const known = (name, tone) => {
    if (name === 'VEHICLE_town') return town;
    if (name.startsWith('CARPAINT') && tone) {
      const m = root.listMaterials().find((q) => q.getName().startsWith('CARPAINT') && q.getName().endsWith(`_${tone}`) && q.getName() !== name);
      if (m) return m;
    }
    return had.get(name) ?? had.get(name.replace(/_1$/, '_0')) ?? [...had.values()].find((m) => m.getName().startsWith(name));
  };
  for (const node of added) {
    const tone = node.getName().startsWith('drive_') ? null : node.getName().split('_')[1];
    node.traverse((n) => n.getMesh()?.listPrimitives().forEach((p) => {
      const name = p.getMaterial().getName().replace(/\.\d+$/, '');
      const m = known(name, tone);
      if (!m) throw new Error(`${file}: no material for ${name}`);
      p.setMaterial(m);
    }));
    const place = old.get(node.getName());
    if (whole.includes(node.getName())) {
      if (place) drop(place);
      scene.addChild(node);
    } else {
      if (!place) throw new Error(`${file}: no node ${node.getName()}`);
      place.listChildren().filter((n) => n.getName().startsWith('close_')).forEach(drop);
      node.listChildren().forEach((n) => place.addChild(n));
      node.dispose();
    }
  }
  // whoever rides has folded the side stand away: nothing of a body, the wheels apart, reaches the road
  for (const [name, bike] of old) {
    if (!name.startsWith('drive_motorcycle')) continue;
    bike.traverse((n) => {
      if (!/body/.test(n.getName()) && !/body/.test(n.getParentNode()?.getName() ?? '')) return;
      const m = n.getWorldMatrix();
      for (const p of n.getMesh()?.listPrimitives() ?? []) {
        const at = p.getAttribute('POSITION');
        const index = p.getIndices();
        const y = (i) => ((v) => m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13])(at.getElement(i, []));
        const all = index.getArray();
        const kept = [];
        for (let i = 0; i < all.length; i += 3) if (Math.min(y(all[i]), y(all[i + 1]), y(all[i + 2])) > 0.07) kept.push(all[i], all[i + 1], all[i + 2]);
        if (kept.length > 0 && kept.length < all.length) index.setArray(new all.constructor(kept));
      }
    });
  }
  if (sedans) {
    const laid = scene.listChildren().find((n) => n.getName() === 'laid');
    const extras = structuredClone(laid.getExtras());
    extras.settled = [...(extras.settled ?? []).filter(([x, z]) => !PUT_DOWN.some(([a, b]) => Math.hypot(a - x, b - z) < 0.05)), ...PUT_DOWN];
    laid.setExtras(extras);
  }
  await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }), unpartition());
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const before = fs.statSync(to).size;
  await io.write(to, doc);
  console.log(file, before, '->', fs.statSync(to).size, 'bytes');
}
await graft('traffic.glb', ['drive_jeepney', 'drive_tricycle'], ['drive_truck'], false);
await graft('props.glb', [], ['truck_white', 'bus_white', 'bus_lightblue', 'pole_line', 'pole_line-1', 'pole_line-2'], true);
