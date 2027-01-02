// node blender/room_light.mjs PUBLIC DUMP : how much light comes from each side at points in the air of every room -> PUBLIC/light/rooms.bin, read by src/world/room-light.ts.
// DUMP is what `node blender/dump_models.mjs PUBLIC DUMP` wrote. Rays go out from each point; what they meet sends back its own traced light, so people
// and furniture get the light of the walls beside them. Run it again when light maps, walls or lamps of a room have changed. Takes some minutes.
// Needs three, three-mesh-bvh and sharp.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { Vector3 } from 'three';
import { openScene } from './light_scene.mjs';

const [PUBLIC, DUMP] = process.argv.slice(2);
const only = process.argv[4] && new RegExp(process.argv[4]);
const RAYS = 320;
/** Covered places without walls, where the traced light follows the time of day, and with "roof": false those with lamps of their own. */
const ROOFS = JSON.parse(fs.readFileSync(new URL('./roofs.json', import.meta.url)));

const data = JSON.parse(fs.readFileSync(`${PUBLIC}/data/campus.json`));
const boxes = [...data.interiors.map((r) => ({ name: r.name, min: r.min, max: r.max, roof: false })), ...ROOFS.map((r) => ({ roof: true, ...r }))].filter((r) => !only || only.test(r.name));
const { parts, partOf, count, corners, normal: N, lightAt, lamps, gather, SCALE } = await openScene(PUBLIC, DUMP, boxes);
const [A, B, C] = corners.points;
const found = { normal: new Vector3() };

const luma = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
const rooms = [];
for (const box of boxes) {
  const size = [0, 1, 2].map((k) => box.max[k] - box.min[k]);
  const middle = new Vector3(...[0, 1, 2].map((k) => (box.max[k] + box.min[k]) / 2));
  const local = lamps.filter((l) => l.at.distanceTo(middle) < Math.hypot(...size) / 2 + 12);

  // First a look at the walls, where the answer is known. It tells how strong the lamps were when they were traced.
  const wanted = [];
  for (let t = 0; t < count; t++) {
    const p = parts[partOf[t]];
    if (!p.map && !p.light || /^LAMP_/.test(p.mat)) continue;
    const area = corners(t).length() / 2;
    const c = A.clone().add(B).add(C).divideScalar(3);
    if (area > 0.3 && [0, 1, 2].every((k) => c.getComponent(k) > box.min[k] - 0.1 && c.getComponent(k) < box.max[k] + 0.1)) wanted.push([t, area]);
  }
  const rows = [];
  let state = 1;
  const random = () => (state = (state * 16807) % 2147483647) / 2147483647;
  for (let n = 0; n < 160 && wanted.length; n++) {
    const [t] = wanted[Math.floor(random() * wanted.length)];
    corners(t); const normal = N.clone().normalize(); let [a, b] = [random(), random()]; if (a + b > 1) [a, b] = [1 - a, 1 - b];
    const at = A.clone().multiplyScalar(1 - a - b).addScaledVector(B, a).addScaledVector(C, b);
    const known = luma(lightAt(t, at, false, found).lit);
    const sums = [0, 0];
    const { closest } = gather(at.addScaledVector(normal, 0.06), 512, local, random(), (d, e, straight) => (sums[+straight] += luma(e) * Math.max(0, d.dot(normal))), normal);
    if (known > 0.01 && closest > 0.03) rows.push([known, ...sums, normal.y]);
  }
  const middleOf = (l) => l.sort((a, b) => a - b)[Math.floor(l.length / 2)] ?? 0;
  const error = (k) => middleOf(rows.map(([w, far, straight]) => Math.abs(Math.log((far + k * straight + 1e-4) / w))));
  let best = 1;
  for (let k = 0.02; k <= 20; k *= 1.06) if (error(k) < error(best) - 0.002) best = k;
  const k = local.length && !box.roof ? best : 1;
  console.log(box.name, local.length, 'lamp pieces; lamps x', k.toFixed(2), '; off by', error(k).toFixed(2), '(x1:', `${error(1).toFixed(2)})`, 'median of point/wall', middleOf(rows.map(([w, far, s]) => (far + k * s) / w)).toFixed(2), rows.length, 'places');

  const cell = [0, 1, 2].map((a) => size[a] / Math.max(1, Math.round(size[a] / (a === 1 ? 1.3 : box.cell ?? Math.max(1.2, Math.min(2.2, Math.hypot(size[0], size[2]) / 22))))));
  const dims = [0, 1, 2].map((a) => Math.round(size[a] / cell[a]));
  const total = dims[0] * dims[1] * dims[2];
  const sides = new Float32Array(total * 6), tint = new Float32Array(total * 3), good = new Uint8Array(total);
  const at = new Vector3();
  for (let i = 0; i < total; i++) {
    const [x, y, z] = [i % dims[0], Math.floor(i / dims[0]) % dims[1], Math.floor(i / dims[0] / dims[1])];
    at.set(box.min[0] + (x + 0.5) * cell[0], box.min[1] + (y + 0.5) * cell[1], box.min[2] + (z + 0.5) * cell[2]);
    const sum = [0, 0, 0];
    const { inside, closest } = gather(at, RAYS, local, (i * 0.618) % 1, (d, e, straight) => {
      const l = luma(e) * (straight ? k : 1);
      for (let a = 0; a < 3; a++) { const c = d.getComponent(a); sides[i * 6 + a * 2 + (c > 0 ? 0 : 1)] += l * Math.abs(c); sum[a] += e[a] * (straight ? k : 1); }
    });
    good[i] = inside < 0.2 && closest > 0.02 ? 1 : 0;
    tint.set(sum.map((v) => v / Math.max(luma(sum), 1e-5)), i * 3);
  }
  // Closed hollows, such as the space above a ceiling, are no part of the room.
  const all = (i) => sides.subarray(i * 6, i * 6 + 6).reduce((n, v) => n + v, 0);
  const usual = middleOf(Array.from({ length: total }, (_, i) => i).filter((i) => good[i]).map(all));
  for (let i = 0; i < total; i++) if (all(i) < usual * 0.06) good[i] = 0;
  // Points inside a wall or a counter take the light of their neighbours.
  for (let again = 0; again < 12 && good.some((g) => !g); again++) {
    const was = good.slice();
    for (let i = 0; i < total; i++) {
      if (was[i]) continue;
      const [x, y, z] = [i % dims[0], Math.floor(i / dims[0]) % dims[1], Math.floor(i / dims[0] / dims[1])];
      const near = [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0], [0, -1, 0]].map(([a, b, c]) => [x + a, y + b, z + c]).filter((q) => q.every((v, a) => v >= 0 && v < dims[a])).map(([a, b, c]) => a + dims[0] * (b + dims[1] * c)).filter((j) => was[j]);
      if (!near.length) continue;
      for (let s = 0; s < 6; s++) sides[i * 6 + s] = near.reduce((n, j) => n + sides[j * 6 + s], 0) / near.length;
      for (let s = 0; s < 3; s++) tint[i * 3 + s] = near.reduce((n, j) => n + tint[j * 3 + s], 0) / near.length;
      good[i] = 1;
    }
  }
  const mean = [0, 1, 2, 3, 4, 5].map((s) => { let n = 0; for (let i = s; i < sides.length; i += 6) n += sides[i]; return (n / total).toFixed(2); });
  console.log('   ', dims.join('x'), 'points; light from +x -x +y -y +z -z', mean.join(' '));
  rooms.push({ box, dims, sides, tint });
}

// Header: how many rooms. For each: least and largest corner (6 floats), points along x, y, z and 1 for a roof without walls (4 shorts).
// Then eight planes of bytes for each room: the light from six sides, as the root of its share of `scale`, and red and blue against the brightness in 64ths.
const bytes = [];
const first = Buffer.alloc(4); first.writeUInt16LE(rooms.length, 0); bytes.push(first);
for (const { box, dims } of rooms) { const b = Buffer.alloc(32); [...box.min, ...box.max].forEach((v, i) => b.writeFloatLE(v, i * 4)); [...dims, box.roof ? 1 : 0].forEach((v, i) => b.writeUInt16LE(v, 24 + i * 2)); bytes.push(b); }
for (const { dims, sides, tint } of rooms) {
  const total = dims[0] * dims[1] * dims[2];
  for (let s = 0; s < 6; s++) bytes.push(Buffer.from(Uint8Array.from({ length: total }, (_, i) => Math.min(255, Math.round(Math.sqrt(sides[i * 6 + s] / SCALE) * 255)))));
  for (const s of [0, 2]) bytes.push(Buffer.from(Uint8Array.from({ length: total }, (_, i) => Math.min(255, Math.round(tint[i * 3 + s] * 64)))));
}
const all = Buffer.concat(bytes);
fs.writeFileSync(`${PUBLIC}/light/rooms.bin`, zlib.deflateSync(all, { level: 9 }));
console.log(rooms.length, 'rooms,', all.length, '->', fs.statSync(`${PUBLIC}/light/rooms.bin`).size, 'bytes');
