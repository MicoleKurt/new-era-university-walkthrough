// node blender/ride_people.mjs IN [MODELS] : puts the people that ride_people.py made (IN) into MODELS/traffic.glb as nodes rider_<n>, each with close_, near_ and far_ shapes in the
// one material VEHICLE_people, and tells each vehicle where people sit in it ("seats" in its extras). Replaces only its own nodes; a second run changes nothing.
// Needs @gltf-transform/core, /extensions, /functions and meshoptimizer.
import fs from 'node:fs';
import path from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import { compactPrimitive, dedup, prune, reorder, unpartition } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const [, , from, models = 'public/models'] = process.argv;
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
/** Triangles of the three versions: clothes and arms, head, hair, helmet. The last one is for people who are a few pixels high. */
const SIZES = [['close_', 'near', [1250, 1000, 330, 450], 0.02], ['near_', 'far', [400, 260, 110, 130], 0.06], ['far_', 'far', null, 1]];
/**
 * Where people sit, by kind of vehicle: pose, how often somebody is there, and x to the left, y up, z ahead of the vehicle's middle, how far they are turned to the
 * left, their size. The places of wheels, benches and saddles are those of vehicles.py and town_vehicles.py. "close": only while the glass of a car is clear.
 */
const car = (x, y, z, size, seat, share) => [{ pose: ['drive'], share: 1, at: [x, y, z], size, close: true }, { pose: ['sit', 'phone'], share, at: [-x, seat[0], seat[1]], size, close: true }];
const bench = (z, share) => [1, -1].map((s) => ({ pose: ['sit', 'sit', 'sit', 'phone'], share, at: [s * 0.65, 1.06, z], yaw: (-s * Math.PI) / 2 }));
const SEATS = {
  drive_sedan: car(0.35, 0.545, -0.02, 0.95, [0.545, 0.08], 0.35),
  drive_hatch: car(0.34, 0.505, -0.19, 0.95, [0.56, -0.06], 0.3),
  drive_mpv: car(0.375, 0.66, 0.1, 0.98, [0.69, 0.18], 0.4),
  drive_suv: car(0.38, 0.75, 0.06, 0.98, [0.79, 0.16], 0.4),
  drive_pickup: car(0.38, 0.75, 0.29, 0.97, [0.79, 0.45], 0.4),
  drive_van: [{ pose: ['helm'], share: 1, at: [0.54, 0.84, 1.1], close: true }, { pose: ['sit'], share: 0.4, at: [-0.46, 0.88, 1.24], close: true }],
  drive_truck: [{ pose: ['helm'], share: 1, at: [0.54, 0.95, 1.86], close: true }],
  drive_jeepney: [{ pose: ['helm'], share: 1, at: [0.42, 1.0, 0.86] }, { pose: ['sit', 'phone'], share: 0.4, at: [-0.44, 1.0, 0.9] }, ...[0.17, -0.33, -0.83, -1.33, -1.83, -2.33].flatMap((z) => bench(z, 0.55))],
  drive_tricycle: [{ pose: ['trike'], share: 1, at: [0.52, 0.80, -0.24], size: 0.92 }, { pose: ['sit', 'phone'], share: 0.8, at: [-0.62, 0.74, -0.52], size: 0.93 }, { pose: ['sit'], share: 0.45, at: [-0.18, 0.74, -0.52], size: 0.93 }],
  drive_motorcycle: [{ pose: ['ride'], share: 1, at: [0, 0.83, -0.27] }],
};

const drop = (node) => {
  node.listChildren().forEach(drop);
  node.dispose();
};
/** The colours of the simple figures in the picture that all vehicles share: shirts, trousers, skin. Nothing else on these vehicles has them. */
const CLOTHES = new Set([13, 14, 15, 16]);
const TROUSERS = 29;
const SKIN = new Set([45, 46]);
/** Takes the simple figures out of a node: pieces in their colours, and the heads, hair, helmets and shoes that touch them. */
function undress(node) {
  let gone = 0;
  const pieces = [];
  node.traverse((n) => {
    const m = n.getWorldMatrix();
    for (const p of n.getMesh()?.listPrimitives() ?? []) {
      const town = p.getMaterial().getName() === 'VEHICLE_town';
      if (!town && p.getMaterial().getName() !== 'VEHICLE_parts') continue;
      const [at, uv, index] = [p.getAttribute('POSITION'), p.getAttribute('TEXCOORD_0'), p.getIndices().getArray()];
      const n = at.getCount();
      const points = Array.from({ length: n }, (_, i) => ((v) => [0, 1, 2].map((r) => m[r] * v[0] + m[4 + r] * v[1] + m[8 + r] * v[2] + m[12 + r]))(at.getElement(i, [])));
      const same = new Map();
      const up = points.map((v, i) => {
        const key = v.map((c) => Math.round(c * 2000)).join();
        return same.get(key) ?? (same.set(key, i), i);
      });
      const find = (i) => {
        while (up[i] !== i) i = up[i] = up[up[i]];
        return i;
      };
      for (let i = 0; i < index.length; i += 3) for (const j of [1, 2]) up[find(index[i])] = find(index[i + j]);
      const own = new Map();
      for (let i = 0; i < index.length; i += 3) {
        const key = find(index[i]);
        const piece = own.get(key) ?? { p, town, triangles: [], lo: [9, 9, 9], hi: [-9, -9, -9], cells: new Map() };
        own.set(key, piece);
        piece.triangles.push(i);
        for (const j of [index[i], index[i + 1], index[i + 2]]) {
          points[j].forEach((v, k) => {
            piece.lo[k] = Math.min(piece.lo[k], v);
            piece.hi[k] = Math.max(piece.hi[k], v);
          });
          const [a, b] = uv.getElement(j, []);
          const cell = town ? `${Math.floor(a * 8)},${Math.floor(b * 8)}` : Math.floor((b * 2048 - 1216) / 8) * 16 + Math.floor((a * 2048 - 1640) / 24);
          piece.cells.set(cell, (piece.cells.get(cell) ?? 0) + 1);
        }
      }
      pieces.push(...own.values());
    }
  });
  for (const q of pieces) {
    q.cell = [...q.cells].sort((a, b) => b[1] - a[1])[0][0];
    q.size = q.lo.map((v, k) => q.hi[k] - v);
    q.middle = q.lo.map((v, k) => (q.hi[k] + v) / 2);
  }
  const body = pieces.filter((q) => !q.town && (CLOTHES.has(q.cell) || q.cell === TROUSERS || SKIN.has(q.cell)));
  if (!body.some((q) => q.cell === TROUSERS)) return 0;
  const out = new Set(body);
  const tops = body.filter((q) => CLOTHES.has(q.cell));
  const legs = body.filter((q) => q.cell === TROUSERS);
  for (const q of pieces) {
    if (Math.max(...q.size) > 0.42) continue;
    // a head, its hair or its helmet: above a shirt, and as wide as a head
    if (tops.some((t) => q.lo[1] > t.hi[1] - 0.32 && q.middle[1] > t.hi[1] - 0.1 && q.hi[1] < t.hi[1] + 0.42 && Math.hypot(q.middle[0] - t.middle[0], q.middle[2] - t.middle[2]) < 0.24 && q.size[0] < 0.32 && q.size[2] < 0.36) && (q.town ? /^[4-7],[346]$/.test(q.cell) : true)) out.add(q);
    // a shoe: a small long thing at the end of a leg
    if (!q.town && Math.max(q.size[0], q.size[2]) > 0.13 && Math.max(...q.size) < 0.27 && q.size[1] < 0.15 && legs.some((t) => q.middle[1] < t.lo[1] + 0.12 && q.hi[1] > t.lo[1] - 0.09 && q.lo[0] > t.lo[0] - 0.3 && q.hi[0] < t.hi[0] + 0.3 && q.lo[2] > t.lo[2] - 0.3 && q.hi[2] < t.hi[2] + 0.3 && q.middle[1] > t.lo[1] - 0.08)) out.add(q);
  }
  const lists = new Map();
  for (const q of out) lists.set(q.p, [...(lists.get(q.p) ?? []), ...q.triangles]);
  for (const [p, starts] of lists) {
    const index = p.getIndices();
    const all = index.getArray();
    const drop = new Set(starts);
    const kept = [];
    for (let i = 0; i < all.length; i += 3) if (!drop.has(i)) kept.push(all[i], all[i + 1], all[i + 2]);
    gone += drop.size;
    if (kept.length > 0) index.setArray(new all.constructor(kept));
    else p.dispose();
  }
  return gone;
}
/** Shapes without the points that no triangle uses any more. */
async function save(doc, file) {
  await doc.transform(compact(), dedup({ propertyTypes: ['Accessor'] }), prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }), unpartition());
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const before = fs.statSync(file).size;
  await io.write(file, doc);
  console.log(path.basename(file), before, '->', fs.statSync(file).size, 'bytes');
}
const touched = new Set();
function compact() {
  return () => touched.forEach((p) => !p.isDisposed() && compactPrimitive(p));
}

const to = path.join(models, 'traffic.glb');
const doc = await io.read(to);
const root = doc.getRoot();
const scene = root.listScenes()[0];
for (const node of scene.listChildren()) {
  if (!SEATS[node.getName().replace(/_\d+$/, '')]) continue;
  node.listChildren().filter((n) => /body/.test(n.getName())).forEach((part) => {
    const n = undress(part);
    if (n > 0) console.log(part.getName(), 'loses', n, 'triangles of simple figures');
    if (n > 0) part.traverse((q) => q.getMesh()?.listPrimitives().forEach((p) => touched.add(p)));
  });
}
scene.listChildren().filter((n) => n.getName().startsWith('rider_')).forEach(drop);
await doc.transform(prune({ keepExtras: true, keepAttributes: true, keepLeaves: true }));
const buffer = root.listBuffers()[0] ?? doc.createBuffer();
const picture = (name) => (root.listTextures().find((t) => t.getName() === name) ?? doc.createTexture(name)).setMimeType('image/webp').setImage(fs.readFileSync(path.join(from, `${name}.webp`)));
doc.createExtension(EXTTextureWebP).setRequired(true);
const material = (root.listMaterials().find((m) => m.getName() === 'VEHICLE_people') ?? doc.createMaterial('VEHICLE_people'))
  .setBaseColorTexture(picture('riders')).setMetallicRoughnessTexture(picture('riders_orm')).setMetallicFactor(0).setRoughnessFactor(1).setDoubleSided(true).setAlphaMode('MASK').setAlphaCutoff(0.42);

function thin(k, level, targets, error) {
  const read = (s, Type) => new Type(new Uint8Array(fs.readFileSync(path.join(from, `${k}_${level}_${s}`))).buffer);
  const [P, N, U, C, I] = [read('P', Float32Array), read('N', Float32Array), read('U', Float32Array), read('C', Float32Array), read('I', Uint32Array)];
  const n = P.length / 3;
  const extra = new Float32Array(n * 8);
  for (let i = 0; i < n; i++) {
    extra.set(N.subarray(i * 3, i * 3 + 3), i * 8);
    extra.set(U.subarray(i * 2, i * 2 + 2), i * 8 + 3);
    extra.set(C.subarray(i * 4, i * 4 + 3), i * 8 + 5);
  }
  const weights = [0.25, 0.25, 0.25, 3, 1.5, 0.3, 0.3, 0.3];
  let index;
  if (!targets) {
    // From afar only the outline and the colours count, so the seams of the picture may tear.
    // Points that share a cube of six centimetres become one, whatever they belong to.
    const cell = new Map();
    const first = Uint32Array.from({ length: n }, (_, i) => {
      const key = [0, 1, 2].map((k) => Math.round(P[i * 3 + k] / 0.06)).join();
      return cell.get(key) ?? (cell.set(key, i), i);
    });
    const kept = new Map();
    for (let i = 0; i < I.length; i += 3) {
      const t = [first[I[i]], first[I[i + 1]], first[I[i + 2]]];
      if (new Set(t).size === 3) kept.set([...t].sort((x, y) => x - y).join(), t);
    }
    [index] = MeshoptSimplifier.simplify(Uint32Array.from([...kept.values()].flat()), P, 3, 390, 1);
  } else {
    const kinds = read('K', Uint8Array);
    index = targets.flatMap((target, kind) => {
      const part = I.filter((_, i) => kinds[Math.floor(i / 3)] === kind);
      return part.length <= target * 3 ? [...part] : [...MeshoptSimplifier.simplifyWithAttributes(part, P, 3, extra, 8, weights, null, target * 3, error)[0]];
    });
  }
  const used = new Map();
  const list = Uint32Array.from(index, (i) => used.get(i) ?? (used.set(i, used.size), used.size - 1));
  const pick = (from, size) => {
    const out = new Float32Array(used.size * size);
    for (const [a, b] of used) out.set(from.subarray(a * size, a * size + size), b * size);
    return out;
  };
  const accessor = (type, array) => doc.createAccessor().setBuffer(buffer).setType(type).setArray(array);
  return doc.createPrimitive().setMaterial(material).setIndices(accessor('SCALAR', used.size < 65535 ? Uint16Array.from(list) : list)).setAttribute('POSITION', accessor('VEC3', pick(P, 3))).setAttribute('NORMAL', accessor('VEC3', pick(N, 3)))
    .setAttribute('TEXCOORD_0', accessor('VEC2', pick(U, 2))).setAttribute('COLOR_0', accessor('VEC4', pick(C, 4)));
}

const figures = JSON.parse(fs.readFileSync(path.join(from, 'figures.json')));
const fresh = [];
figures.forEach(({ pose, who }, k) => {
  const node = doc.createNode(`rider_${k}`).setExtras({ pose, who });
  const count = [];
  for (const [name, level, target, error] of SIZES) {
    const p = thin(k, level, target, error);
    count.push(p.getIndices().getCount() / 3);
    const mesh = doc.createMesh(`${name}rider_${k}`).addPrimitive(p);
    fresh.push(mesh);
    node.addChild(doc.createNode(`${name}rider_${k}`).setMesh(mesh));
  }
  scene.addChild(node);
  console.log(k, pose, who, count.join(' '));
});
for (const node of scene.listChildren()) {
  const kind = node.getName().replace(/_\d+$/, '');
  if (SEATS[kind]) node.setExtras({ ...node.getExtras(), seats: SEATS[kind] });
}
{
  // Only the new shapes are packed anew.
  const quiet = new Set(fresh.flatMap((m) => m.listPrimitives()));
  for (const p of quiet) {
    const color = p.getAttribute('COLOR_0');
    color.setArray(Uint8Array.from(color.getArray(), (v) => Math.round(Math.min(1, Math.max(0, v)) * 255))).setNormalized(true);
    const uv = p.getAttribute('TEXCOORD_0');
    uv.setArray(Uint16Array.from(uv.getArray(), (v) => Math.round(v * 65535))).setNormalized(true);
    const normal = p.getAttribute('NORMAL');
    normal.setArray(Int8Array.from(normal.getArray(), (v) => Math.round(v * 127))).setNormalized(true);
    // Twelve bits over two metres and a half: half a millimetre.
    const at = p.getAttribute('POSITION');
    at.setArray(Int16Array.from(at.getArray(), (v) => Math.round((v / 1.25) * 2047) * 16)).setNormalized(true);
  }
  for (const node of scene.listChildren()) if (node.getName().startsWith('rider_')) node.listChildren().forEach((c) => c.setScale([1.25 * 32767 / 32752, 1.25 * 32767 / 32752, 1.25 * 32767 / 32752]));
}
await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size', cleanup: false }));
await save(doc, to);

// Lorries and buses that are parked have nobody in them.
const props = path.join(models, 'props.glb');
if (fs.existsSync(props)) {
  touched.clear();
  const all = await io.read(props);
  let n = 0;
  for (const node of all.getRoot().listScenes()[0].listChildren()) {
    if (!/^(truck|bus)_/.test(node.getName())) continue;
    for (const part of node.listChildren()) {
      const lost = undress(part);
      n += lost;
      if (lost > 0) part.traverse((q) => q.getMesh()?.listPrimitives().forEach((p) => touched.add(p)));
      if (lost > 0) console.log(part.getName(), 'loses', lost);
    }
  }
  if (n > 0) await save(all, props);
}
