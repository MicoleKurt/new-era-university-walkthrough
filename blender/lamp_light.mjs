// node blender/lamp_light.mjs [public] : finds every lamp in the models and how far its light gets in each direction -> public/light/lamps.bin, read by src/world/lamp-light.ts.
// A lamp is a piece of a surface whose material is named LAMP_, no lamp is added here. Run it again when lamps, walls, roofs or stalls have changed.
// Needs @gltf-transform/core, /extensions, meshoptimizer, three and three-mesh-bvh. Takes about a minute.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { BufferAttribute, BufferGeometry, DoubleSide, Matrix4, Quaternion, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';

const at = process.argv[2] ?? 'public';
const SIDE = 20; // directions around each lamp, as a square folded round a ball
const PIECE = 1.5; // longer lamps are cut into pieces of about this many metres
/** Candela of one lamp, straight ahead for those that shine to one side: about 1 for 40 to 60 of the real ones, which suits the exposure of the night in environment.ts. */
const POWER = [
  [/^props lamp_globe/, 20], [/^props lamp_twin/, 11], [/^props lamp_/, 34],
  [/cc_lamp/, 30], [/stage_flood/, 60], [/stage_tube/, 5], [/rec_spot/, 7],
  [/LAMP_bulb/, 0.9], [/hall_bulb/, 0.1], [/hall_tube/, 2.6], [/utc_tube/, 2.6], [/utc_lamp/, 1.3], [/cafe_cove/, 0.9], [/cafe_down/, 1.2],
  [/entrance_tube/, 2.6], [/tube_light/, 4], [/g_lamp/, 0.7], [/main_strip/, 0.3], [/main_cove/, 1.4], [/main_spot/, 2.4], [/main_tube/, 2.4], [/main_gold/, 0.25],
  [/som_lantern/, 2], [/LAMP_lamp/, 6], [/management_panel/, 1.6], [/management_spot/, 1.2], [/management_strip/, 0.8], [/psb_tube/, 4],
  [/library_panel/, 6], [/library_spot/, 3], [/library_glow/, 0.6], [/lib_spot/, 5], [/rec_lamp/, 6], [/rec_soft/, 2],
  [/coal/, 0.12],
];
/** Rooms that show nothing of their lamps outside, and pictures of the sky and signs. */
const SKIP = /^(gym|hall|stage_x)(_|@)|rec_sky|rec_slot|rec_red|rec_glow/;
/**
 * Lamps that no photograph shows, a guess: the library is open until seven, and a sign of that size is lit in the evening. Three small floodlights lie
 * on the blue band under the letters, on short arms in front of its edge, and shine up at the wall.
 */
const GUESSED = [39.6, 42.2, 44.8].map((z) => ({ name: 'library sign', position: [82.2, 10.95, z], normal: [0.68, 0.73, 0], cd: 2.6, color: [1, 0.93, 0.82] }));
/** The charcoal of blender/goods.py: a trough along x, seen here as three flat lamps that shine up through the grate. */
const GRILL = 'goods_grill';
const EMBERS = { color: [1, 0.25, 0.045], list: [-0.45, 0, 0.45].map((x) => ({ position: new Vector3(x, 0.95, 0), normal: new Vector3(0, 1, 0), radius: 0.12, share: 1 })) };

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const data = JSON.parse(fs.readFileSync(`${at}/data/campus.json`));

async function eachPart(file, run) {
  const doc = await io.read(`${at}/models/${file}.glb`);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    let top = node;
    while (top.getParentNode()) top = top.getParentNode();
    const m = new Matrix4().fromArray(node.getWorldMatrix());
    for (const p of mesh.listPrimitives()) {
      const position = p.getAttribute('POSITION');
      const out = new Float32Array(position.getCount() * 3);
      const v = new Vector3();
      for (let i = 0; i < position.getCount(); i++) v.fromArray(position.getElement(i, [])).applyMatrix4(m).toArray(out, i * 3);
      run({ name: node.getName() || top.getName(), top, material: p.getMaterial(), points: out, index: p.getIndices().getArray() });
    }
  }
  return doc;
}

/** Pieces of a shining surface that hang together, long ones cut up. */
function pieces(points, index, gap = 0.12) {
  let groups = [];
  const [a, b, c, u, v] = Array.from({ length: 5 }, () => new Vector3());
  for (let i = 0; i < index.length; i += 3) {
    a.fromArray(points, index[i] * 3), b.fromArray(points, index[i + 1] * 3), c.fromArray(points, index[i + 2] * 3);
    const normal = u.subVectors(b, a).cross(v.subVectors(c, a)).multiplyScalar(0.5).clone();
    if (normal.length() < 1e-9) continue;
    groups.push({ min: a.clone().min(b).min(c), max: a.clone().max(b).max(c), normal, area: normal.length() });
  }
  for (let again = true; again; ) {
    again = false;
    const next = [];
    for (const g of groups) {
      const near = next.find((h) => ['x', 'y', 'z'].every((k) => g.min[k] < h.max[k] + gap && g.max[k] > h.min[k] - gap));
      if (near) near.min.min(g.min), near.max.max(g.max), near.normal.add(g.normal), (near.area += g.area), (again = true);
      else next.push(g);
    }
    groups = next;
  }
  return groups.flatMap((g) => {
    const size = g.max.clone().sub(g.min);
    // Strips a hand wide or less shine round about, whichever way their one face looks.
    const one = g.normal.length() / g.area > 0.7 && Math.max(size.x, size.y, size.z) < 20 * [size.x, size.y, size.z].sort((p, q) => q - p)[1];
    const normal = one ? g.normal.clone().normalize() : new Vector3();
    const [n, k] = [Math.max(1, Math.round(size.x / PIECE)), Math.max(1, Math.round(size.z / PIECE))];
    const out = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < k; j++)
      out.push({ position: new Vector3(g.min.x + (size.x * (i + 0.5)) / n, (g.min.y + g.max.y) / 2, g.min.z + (size.z * (j + 0.5)) / k), normal, radius: Math.min(0.25, Math.max(size.x / n, size.y, size.z / k) / 2), share: Math.max(1, Math.max(size.x, size.z) / 1.2) / (n * k) });
    return out;
  });
}

/** The tubes of the way in under the Main Building: outside they only show through two doorways, and twenty directions would draw that as clouds on the porch. */
const HIDDEN = (name, { z }) => /entrance_tube/.test(name) && z > 11;
/** Tubes of the old galleries that now hang in the closed rooms CEA and CSD on the first floor, a hand behind the wall to the court, where they came through. */
const CLOSED = (name, { x, y, z }) => /main_tube/.test(name) && y < 2.4 && z > -30.3 && z < -10.1 && ((x > 24 && x < 30) || (x > 34.3 && x < 42));
const power = (name) => POWER.find(([p]) => p.test(name))?.[1];
const solid = [];
const lamps = [];
const add = (name, color, list, matrix) => {
  const cd = power(name);
  if (/entrance_led/.test(name)) return; // the floor number beside the lift
  if (cd === undefined) return console.warn('no strength for', name);
  const top = Math.max(...color);
  for (const p of list) {
    if (HIDDEN(name, p.position) || CLOSED(name, p.position)) continue;
    const position = p.position.clone();
    const normal = p.normal.clone();
    // Under the ceilings of the Main Building the tubes hang close below a broad fitting, which keeps their light off the paint above.
    if (/main_tube/.test(name)) normal.set(0, -1, 0);
    if (matrix) position.applyMatrix4(matrix), normal.transformDirection(matrix);
    if (p.normal.lengthSq() === 0 && !/main_tube/.test(name)) normal.set(0, 0, 0);
    lamps.push({ name, position, normal, radius: p.radius, cd: cd * p.share, color: color.map((c) => c / top) });
  }
};

for (const file of ['campus', 'gym', 'library', 'lokal', 'professional', 'school', 'unlad']) {
  await eachPart(file, ({ name, material, points, index }) => {
    const m = material?.getName() ?? '';
    if (/^LAMP_/.test(m)) {
      if (!SKIP.test(name) && !SKIP.test(m)) add(m, material.getEmissiveFactor(), pieces(points, index));
    } else if (material?.getAlphaMode() === 'OPAQUE' && !/^LEAF|leaf|foliage/i.test(m)) solid.push([points, index]);
  });
}
const kinds = new Map();
const props = await eachPart('props', ({ top, material, points, index }) => {
  const m = material?.getName() ?? '';
  if (/^LAMP_/.test(m)) kinds.set(top.getName(), [...(kinds.get(top.getName()) ?? []), { color: material.getEmissiveFactor(), list: pieces(points, index) }]);
});
const laid = props.getRoot().listNodes().find((n) => n.getName() === 'laid')?.getExtras().instances ?? {};
kinds.set(GRILL, [EMBERS]);
for (const [kind, parts] of kinds) {
  for (const [x, y, z, yaw, grown] of [...(data.instances[kind] ?? []), ...(laid[kind] ?? [])]) {
    const m = new Matrix4().compose(new Vector3(x, y, z), new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), yaw), new Vector3().setScalar(grown));
    for (const { color, list } of parts) add(kind === GRILL ? 'coal' : `props ${kind}`, color, list, m);
  }
}

for (const { name, position, normal, cd, color } of GUESSED) lamps.push({ name, position: new Vector3(...position), normal: new Vector3(...normal).normalize(), radius: 0.1, cd, color });

const count = solid.reduce((n, [, i]) => n + i.length, 0);
const position = new Float32Array(count * 3);
let n = 0;
for (const [points, index] of solid) for (const i of index) position.set(points.subarray(i * 3, i * 3 + 3), n), (n += 3);
const bvh = new MeshBVH(new BufferGeometry().setAttribute('position', new BufferAttribute(position, 3)));
const rooms = data.interiors;
const roomOf = (p) => rooms.find(({ min, max }) => p.x > min[0] && p.x < max[0] && p.y > min[1] && p.y < max[1] + 0.3 && p.z > min[2] && p.z < max[2]);

/** Up to where a lamp can be told from the dark. */
const reachOf = (cd) => Math.min(14, Math.sqrt(cd / 0.015));
const unfold = (u, v, out) => {
  out.set(u, v, 1 - Math.abs(u) - Math.abs(v));
  if (out.z < 0) out.set((1 - Math.abs(v)) * (u >= 0 ? 1 : -1), (1 - Math.abs(u)) * (v >= 0 ? 1 : -1), out.z);
  return out.normalize();
};
const kept = [];
const [ray, dir] = [new Ray(), new Vector3()];
for (const lamp of lamps) {
  const reach = reachOf(lamp.cd);
  const far = new Uint8Array(SIDE * SIDE);
  const room = roomOf(lamp.position);
  let out = 0;
  for (let j = 0; j < SIDE; j++) for (let i = 0; i < SIDE; i++) {
    const hits = [];
    for (const a of [0.25, 0.75]) for (const b of [0.25, 0.75]) {
      unfold(((i + a) / SIDE) * 2 - 1, ((j + b) / SIDE) * 2 - 1, dir);
      ray.direction.copy(dir);
      // From just outside the bulb, so that its holder shades but its own glass does not.
      const start = lamp.normal.lengthSq() > 0 ? 0.03 : lamp.radius < 0.12 ? lamp.radius + 0.02 : 0.05;
      ray.origin.copy(lamp.position).addScaledVector(lamp.normal.lengthSq() > 0 ? lamp.normal : dir, start);
      const hit = bvh.raycastFirst(ray, DoubleSide);
      hits.push(Math.min(reach, hit ? hit.distance + start : Infinity));
    }
    hits.sort((p, q) => p - q);
    const d = (hits[1] + hits[2]) / 2;
    far[j * SIDE + i] = Math.round((d / reach) * 255);
    if (room && (lamp.normal.lengthSq() === 0 || dir.dot(lamp.normal) > 0)) {
      const end = dir.clone().multiplyScalar(d).add(lamp.position);
      if (['x', 'y', 'z'].some((k, a) => end[k] < room.min[a] - 1 || end[k] > room.max[a] + 1)) out++;
    }
  }
  if (!room || out > 3) kept.push({ ...lamp, reach, far });
}

// Header: how many, and the side of the square. Then ten numbers for each lamp, then the distances in 255ths of its reach.
const head = Buffer.alloc(4);
head.writeUInt16LE(kept.length, 0), head.writeUInt16LE(SIDE, 2);
const numbers = Float32Array.from(kept.flatMap((l) => [...l.position.toArray(), ...l.normal.toArray().map((x) => Math.round(x * 100) / 100), l.cd, ...l.color, l.reach].map((x) => Math.round(x * 1000) / 1000)));
const raw = Buffer.concat([head, Buffer.from(numbers.buffer), ...kept.map((l) => Buffer.from(l.far))]);
fs.writeFileSync(`${at}/light/lamps.bin`, zlib.deflateSync(raw, { level: 9 }));
const by = {};
for (const l of kept) (by[l.name] ??= []).push(l);
for (const [k, l] of Object.entries(by)) console.log(k, l.length, 'of', lamps.filter((x) => x.name === k).length, l[0].cd.toFixed(2), 'cd', l[0].normal.lengthSq() > 0 ? `to one side ${l[0].normal.toArray().map((x) => x.toFixed(1))}` : 'all round');
console.log(kept.length, 'lamps,', raw.length, '->', fs.statSync(`${at}/light/lamps.bin`).size, 'bytes');
