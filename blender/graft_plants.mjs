// node blender/graft_plants.mjs [FOLDER] [PROPS.glb] : puts what near_plants.py made into public/models/props.glb. The plants that were there stay as the version for
// far away; everything that is not a plant stays as it is. It can run again on its own result. Needs @gltf-transform/core, /extensions, /functions and meshoptimizer.
import fs from 'node:fs';
import path from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRTextureBasisu } from '@gltf-transform/extensions';
import { prune, unpartition } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , from = 'renders/tmp/near_plants', to = 'public/models/props.glb'] = process.argv;
/** Share of the leaf cards that thinFoliage() of src/world/foliage-lod.ts kept for distant plants before they had a model of their own. */
const KEEP = 0.4;
/** Near parts lie on a grid this many times coarser than the old ones, about two millimetres, which makes them a quarter smaller. */
const STEP = 6;
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const plants = JSON.parse(fs.readFileSync(path.join(from, 'plants.json')));
const bin = fs.readFileSync(path.join(from, 'plants.bin'));
const data = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength);
const doc = await io.read(to);
const root = doc.getRoot();
const buffer = root.listBuffers()[0];
const nodes = new Map(root.listScenes()[0].listChildren().map((n) => [n.getName(), n]));
const materials = new Map(root.listMaterials().map((m) => [m.getName(), m]));

// The new sheets. Their materials are that of the other leaves with another picture.
const leaves = materials.get('LEAF_trees');
doc.createExtension(KHRTextureBasisu).setRequired(true);
for (const file of fs.readdirSync(from).filter((f) => f.endsWith('.ktx2'))) {
  const label = file.slice(0, -5);
  const sprays = materials.get(`LEAF_${label}`) ?? leaves.clone().setName(`LEAF_${label}`);
  const sheet = sprays.getBaseColorTexture() === leaves.getBaseColorTexture() ? doc.createTexture(label) : sprays.getBaseColorTexture();
  sheet.setMimeType('image/ktx2').setImage(new Uint8Array(fs.readFileSync(path.join(from, file))));
  sprays.setBaseColorTexture(sheet);
  sprays.getBaseColorTextureInfo().copy(leaves.getBaseColorTextureInfo());
  materials.set(`LEAF_${label}`, sprays);
}

const drop = (node) => {
  node.listChildren().forEach(drop);
  node.dispose();
};

/** Fewer, larger leaf cards, as in src/world/foliage-lod.ts, with only the vertices that are left. */
function thin(prim) {
  const index = prim.getIndices().getArray();
  const position = prim.getAttribute('POSITION');
  const parent = Uint32Array.from({ length: position.getCount() }, (_, i) => i);
  const find = (v) => {
    while (parent[v] !== v) v = parent[v] = parent[parent[v]];
    return v;
  };
  for (let i = 0; i < index.length; i += 3) for (const k of [1, 2]) parent[find(index[i + k])] = find(index[i]);
  const parts = new Map();
  for (let i = 0; i < index.length; i += 3) {
    const key = find(index[i]);
    if (!parts.has(key)) parts.set(key, []);
    parts.get(key).push(index[i], index[i + 1], index[i + 2]);
  }
  const at = new Map();
  const place = [];
  const faces = [];
  let share = 0;
  for (const corners of parts.values()) {
    share += KEEP;
    if (share < 1) continue;
    share -= 1;
    const own = [...new Set(corners)].map((v) => [v, position.getElement(v, [])]);
    const middle = [0, 1, 2].map((k) => own.reduce((sum, [, p]) => sum + p[k], 0) / own.length);
    for (const [v, p] of own) {
      at.set(v, place.length);
      place.push([v, p.map((c, k) => middle[k] + (c - middle[k]) / Math.sqrt(KEEP))]);
    }
    for (const v of corners) faces.push(at.get(v));
  }
  const out = prim.clone();
  for (const name of prim.listSemantics()) {
    const old = prim.getAttribute(name);
    const size = old.getElementSize();
    const array = new (old.getArray().constructor)(place.length * size);
    place.forEach(([v, p], i) => {
      if (name === 'POSITION') array.set(p.map((c) => Math.min(Math.max(Math.round(c), 0), 65535)), i * size);
      else for (let k = 0; k < size; k++) array[i * size + k] = old.getArray()[v * size + k];
    });
    out.setAttribute(name, old.clone().setArray(array));
  }
  return out.setIndices(prim.getIndices().clone().setArray(Uint16Array.from(faces)));
}

/** A part from plants.bin in the packed units of its node, which begin where those of the old model do: the wind in src/world/foliage.ts counts on that. */
function part({ material, vertices, indices, position, normal, uv, color, index }, move, scale) {
  const float = (from_, size) => sorted(new Float32Array(data, from_, vertices * size), size);
  const attribute = (type, array, normalized) => doc.createAccessor().setBuffer(buffer).setType(type).setArray(array).setNormalized(normalized);
  const leaf = material.startsWith('LEAF_');
  // Points in the order in which the triangles first name them take a third less room in the index.
  const faces = new Uint32Array(data, index, indices);
  const order = [];
  const place = new Int32Array(vertices).fill(-1);
  for (const v of faces) if (place[v] < 0) place[v] = order.push(v) - 1;
  const sorted = (array, size) => {
    const out = new array.constructor(order.length * size);
    order.forEach((v, i) => out.set(array.subarray(v * size, v * size + size), i * size));
    return out;
  };
  const places = Uint16Array.from(float(position, 3), (v, i) => Math.min(Math.max(Math.round((v - move[i % 3]) / scale[i % 3]), 0), 65535));
  // four vertices each stay together, so the order of the file is good enough for the cache of the graphics card
  return doc
    .createPrimitive()
    .setMaterial(materials.get(material))
    .setIndices(doc.createAccessor().setBuffer(buffer).setType('SCALAR').setArray(Uint16Array.from(faces, (v) => place[v])))
    .setAttribute('POSITION', attribute('VEC3', places, false))
    .setAttribute('NORMAL', attribute('VEC3', Int8Array.from(float(normal, 3), (v) => Math.round(v * 127)), true))
    .setAttribute('TEXCOORD_0', attribute('VEC2', leaf ? Uint16Array.from(float(uv, 2), (v) => Math.min(Math.max(Math.round(v * 65536), 0), 65535)) : Float32Array.from(float(uv, 2), (v) => Math.round(v * 128) / 128), leaf))
    .setAttribute('COLOR_0', attribute('VEC4', sorted(new Uint8Array(data, color, vertices * 4), 4), true));
}

const count = (mesh) => mesh.listPrimitives().reduce((n, p) => n + p.getIndices().getCount() / 3, 0);
for (const [name, { near, far, close, like }] of Object.entries(plants)) {
  // Another piece of the same hedge gets a node of its own, in the same packed units.
  const plant = nodes.get(name) ?? (like && nodes.has(like) ? doc.createNode(name) : null);
  if (!plant) {
    console.warn('no plant', name);
    continue;
  }
  const holder = [];
  plant.traverse((n) => n.getMesh() && holder.push(n));
  const kept = holder.find((n) => n.getName().startsWith('far_'));
  let frame = kept ?? holder[0];
  if (!frame) {
    root.listScenes()[0].addChild(plant);
    nodes.get(like).traverse((n) => n.getMesh() && n.getName().startsWith('far_') && (frame = n));
  }
  const add = (label, rows, step) => {
    const mesh = doc.createMesh(label);
    const scale = frame.getScale().map((s) => s * step);
    for (const row of rows) mesh.addPrimitive(part(row, frame.getTranslation(), scale));
    return doc.createNode(label).setTranslation(frame.getTranslation()).setScale(scale).setMesh(mesh);
  };
  const before = kept || like ? null : count(frame.getMesh());
  const fresh = add(`near_${name}`, near, STEP);
  const finest = close && add(`close_${name}`, close, STEP);
  let distant = kept;
  if (far) distant = add(`far_${name}`, far, 1);
  else if (!kept) {
    const mesh = doc.createMesh(`far_${name}`);
    for (const p of frame.getMesh().listPrimitives()) mesh.addPrimitive(p.getMaterial().getName().startsWith('LEAF_') ? thin(p) : p);
    distant = doc.createNode(`far_${name}`).setTranslation(frame.getTranslation()).setScale(frame.getScale()).setMesh(mesh);
  }
  for (const child of plant.listChildren()) if (child !== distant) drop(child);
  if (finest) plant.addChild(finest);
  plant.addChild(fresh).addChild(distant);
  console.log(name, 'near', before ?? '', '->', count(fresh.getMesh()), ...(finest ? ['close', count(finest.getMesh())] : []), 'far', count(distant.getMesh()));
}

await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }), unpartition());
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
const before = fs.statSync(to).size;
await io.write(to, doc);
console.log('props.glb', before, '->', fs.statSync(to).size, 'bytes');
