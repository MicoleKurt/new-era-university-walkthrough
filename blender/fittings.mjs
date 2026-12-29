// node blender/fittings.mjs PUBLIC places.json OUT.json : how light and which colour each air conditioner and door is, from the finished models, and free spots of wall
// beside doors for a switch with its pipe -> public/data/fittings.json, read by src/world/fittings.ts.
import fs from 'node:fs';
import sharp from 'sharp';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { BufferAttribute, BufferGeometry, DoubleSide, Matrix4, Ray, Triangle, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
const [, , PUBLIC, PLACES, OUT] = process.argv;
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const maps = JSON.parse(fs.readFileSync(`${PUBLIC}/data/campus.json`)).light.maps;
const names = Object.keys(maps).sort((a, b) => b.length - a.length);
const pictures = new Map();
const picture = async (name) => {
  if (!pictures.has(name)) { const { data, info } = await sharp(`${PUBLIC}/light/${name}.webp`).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); pictures.set(name, { data, w: info.width, h: info.height }); }
  return pictures.get(name);
};
const parts = [];
for (const file of ['campus', 'school', 'lokal']) {
  const doc = await io.read(`${PUBLIC}/models/${file}.glb`);
  for (const node of doc.getRoot().listNodes()) {
    if (!node.getMesh()) continue;
    const chain = []; for (let n = node; n; n = n.getParentNode()) chain.push(n.getName());
    if (chain.some((n) => /^(ground|street|walk)/.test(n))) continue;
    const m = new Matrix4().fromArray(node.getWorldMatrix());
    for (const p of node.getMesh().listPrimitives()) {
      if (p.getMaterial()?.getAlphaMode() === 'BLEND') continue;
      const [at, uv1, uv2, colour] = ['POSITION', 'TEXCOORD_1', 'TEXCOORD_2', 'COLOR_0'].map((k) => p.getAttribute(k));
      const group = names.find((g) => chain.some((n) => n.startsWith(`${g}_`) || n.startsWith(`${g}@`)));
      const map = uv2 || !group ? null : maps[group];
      if (map) { await picture(map); await picture(`${map}_sun`); }
      const v = new Vector3(), points = new Float32Array(at.getCount() * 3);
      for (let i = 0; i < at.getCount(); i++) v.fromArray(at.getElement(i, [])).applyMatrix4(m).toArray(points, i * 3);
      parts.push({ points, index: p.getIndices().getArray(), uv1, uv2, colour, map, material: p.getMaterial().getName() });
    }
  }
}
let total = 0; for (const p of parts) total += p.index.length;
const all = new Float32Array(total * 3), owner = new Uint32Array(total / 3), first = [];
let o = 0;
parts.forEach((p, k) => { first.push(o); for (const i of p.index) { all.set(p.points.subarray(i * 3, i * 3 + 3), o * 3); if (o % 3 === 0) owner[o / 3] = k; o++; } });
const bvh = new MeshBVH(new BufferGeometry().setAttribute('position', new BufferAttribute(all, 3)), { indirect: true });
console.log('triangles', total / 3);
const ray = new Ray(), bary = new Vector3(), tri = [new Vector3(), new Vector3(), new Vector3()];
function look(from, way, far) {
  ray.origin.copy(from); ray.direction.copy(way);
  const hit = bvh.raycastFirst(ray, DoubleSide, 0, far); if (!hit) return null;
  const part = parts[owner[hit.faceIndex]], base = hit.faceIndex * 3 - first[owner[hit.faceIndex]];
  tri.forEach((t, k) => t.fromArray(all, (hit.faceIndex * 3 + k) * 3)); Triangle.getBarycoord(hit.point, ...tri, bary);
  const w = [bary.x, bary.y, bary.z], ids = [0, 1, 2].map((k) => part.index[base + k]);
  const mix = (a) => ids.map((i) => a.getElement(i, [])).reduce((s, e, k) => e.map((x, c) => (s[c] ?? 0) + x * w[k]), []);
  let light = null;
  if (part.uv2 && part.uv1) light = [...mix(part.uv1).slice(0, 2), ...mix(part.uv2).slice(0, 2)];
  else if (part.map && part.uv1) {
    const [u, v] = mix(part.uv1); const read = (n, c) => { const q = pictures.get(n); return q.data[(Math.min(q.h - 1, Math.max(0, Math.floor(v * q.h))) * q.w + Math.min(q.w - 1, Math.max(0, Math.floor(u * q.w)))) * 4 + c] / 255; };
    light = [0, 1, 2].map((c) => read(part.map, c)); light.push(read(`${part.map}_sun`, 0));
  }
  return { distance: hit.distance, light, colour: part.colour ? mix(part.colour).slice(0, 3) : null, normal: tri[1].clone().sub(tri[0]).cross(tri[2].clone().sub(tri[0])).normalize(), material: part.material };
}
const mean = (list) => list[0].map((_, c) => list.reduce((s, l) => s + l[c], 0) / list.length);
const r3 = (x) => +x.toFixed(3), byte = (l) => l.map((x) => Math.round(Math.min(1, Math.max(0, x)) * 255));
const out = { ac: [], door: [], pipe: [] }, V = (a) => new Vector3(...a); let dark = 0, rest = 0;
JSON.parse(fs.readFileSync(PLACES)).forEach((q, n) => {
  const [a, b, c, d] = q.p.map(V), u = b.clone().sub(a), w = u.length(), h = c.y - a.y, z = d.clone().sub(a), deep = Math.hypot(z.x, z.z); u.normalize(); z.setY(0).normalize();
  const spot = (x, y, f) => a.clone().addScaledVector(u, x).add(new Vector3(0, y, 0)).addScaledVector(z, f), back = z.clone().negate(), yaw = r3(Math.atan2(z.x, z.z));
  const sees = (xs, ys, f) => xs.flatMap((x) => ys.map((y) => look(spot(x, y, f), back, f + 0.4))).filter((l) => l?.light);
  if (q.kind === 'ac') {
    const seen = sees([0.02, w - 0.02], [0.02, h - 0.02], deep + 0.2); if (!seen.length) { dark++; return; }
    // The traced light of some units is wrong: nearly black in full sun. What falls on the wall around them is a better guess then.
    const round = [...seen, ...sees([-0.3, -0.12, w + 0.12, w + 0.3], [-0.2, h / 2, h + 0.2], deep + 0.2)].sort((p, q) => q.light[1] - p.light[1]); const good = round.slice(0, Math.ceil(round.length * 0.4));
    out.ac.push([...spot(w / 2, 0, 0).toArray().map(r3), yaw, r3(w), r3(h), r3(deep), ...byte(mean(good.map((s) => s.light))), ...byte(seen.map((s) => s.colour).filter(Boolean)[0] ?? [0.7, 0.7, 0.68]), q.owner === 'main' ? 0 : 1]);
    return;
  }
  const seen = sees([w * 0.3, w * 0.5], [0.5, 0.95, 1.3], 0.25); if (!seen.length) { dark++; return; }
  const light = byte(mean(seen.map((s) => s.light)));
  out.door.push([...spot(w / 2, 0, 0).toArray().map(r3), yaw, r3(w), r3(h), q.side, ...light, q.kind === 'door' ? 1 : 0]);
  if (q.kind !== 'door' || (n * 7919) % 10 >= 6) return;
  // Free wall on the side of the knob: flat, and with nothing in front of it, from the switch up to the beam.
  for (const away of [0.2, 0.32]) {
    const x = q.side > 0 ? w + away : -away; let plane = null, top = 0; const lit = [];
    for (let y = 1.12; y < 3.4; y += 0.06) {
      const row = [-0.06, 0, 0.06].map((e) => look(spot(x + e, y, 0.45), back, 0.6));
      if (row.some((s) => !s)) break; plane ??= row[1].distance;
      if (row.some((s) => Math.abs(s.distance - plane) > 0.006 || Math.abs(s.normal.dot(z)) < 0.95)) break;
      top = y; if (row[1].light) lit.push(row[1]);
    }
    if (top < 2.2 || !lit.length) continue;
    out.pipe.push([...spot(x, 1.28, 0.45 - plane).toArray().map(r3), yaw, r3(top + 0.05 - 1.28), ...byte(mean(lit.map((s) => s.light))), ...byte(lit[0].colour ?? [0.6, 0.55, 0.45])]); return;
  }
  rest++;
});
console.log({ ac: out.ac.length, door: out.door.length, pipe: out.pipe.length, dark, 'no room for a switch': rest });
fs.writeFileSync(OUT, JSON.stringify(out)); console.log(fs.statSync(OUT).size, 'bytes'); console.log(JSON.stringify(out.ac.slice(0, 2)), JSON.stringify(out.door.slice(0, 2)), JSON.stringify(out.pipe.slice(0, 2)));
