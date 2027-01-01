// node blender/room_light.mjs PUBLIC DUMP : how much light comes from each side at points in the air of every room -> PUBLIC/light/rooms.bin, read by src/world/room-light.ts.
// DUMP is what `node blender/dump_models.mjs PUBLIC DUMP` wrote. Rays go out from each point; what they meet sends back its own traced light, so people
// and furniture get the light of the walls beside them. Run it again when light maps, walls or lamps of a room have changed. Takes some minutes.
// Needs three, three-mesh-bvh and sharp.
import fs from 'node:fs';
import zlib from 'node:zlib';
import sharp from 'sharp';
import { BufferAttribute, BufferGeometry, DoubleSide, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';

const [PUBLIC, DUMP] = process.argv.slice(2);
const only = process.argv[4] && new RegExp(process.argv[4]);
const RAYS = 320;
/** Rays towards lamps, for each point. */
const TO_LAMPS = 72;
/** Covered places without walls, where the traced light follows the time of day. */
const ROOFS = JSON.parse(fs.readFileSync(new URL('./roofs.json', import.meta.url)));
/** Radiance of the lamps as they were traced, see lamps.json. */
const LAMPS = JSON.parse(fs.readFileSync(new URL('./lamp_radiance.json', import.meta.url)));

const data = JSON.parse(fs.readFileSync(`${PUBLIC}/data/campus.json`));
const sky = JSON.parse(fs.readFileSync(`${PUBLIC}/sky/sky.json`)).morning;
const head = JSON.parse(fs.readFileSync(`${DUMP}/head.json`));
const raw = zlib.gunzipSync(fs.readFileSync(`${DUMP}/data.bin.gz`));
const view = (T, [at, n]) => new T(raw.buffer.slice(raw.byteOffset + at, raw.byteOffset + at + n * T.BYTES_PER_ELEMENT));
const SCALE = head.light.scale;
const open = sky.sky.map((v) => v / Math.PI);
const [el, az] = [(sky.elevation * Math.PI) / 180, (152 * Math.PI) / 180];
const toSun = new Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
const lin = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));

const maps = {};
for (const name of new Set(Object.values(head.light.maps))) {
  const read = async (f) => { const { data: px, info } = await sharp(`${PUBLIC}/light/${f}.webp`, { limitInputPixels: false }).raw().toBuffer({ resolveWithObject: true }); return { px, w: info.width, h: info.height, c: info.channels }; };
  maps[name] = { light: await read(name), sun: await read(`${name}_sun`) };
}
const texel = ({ px, w, h, c }, u, v, k) => px[(Math.min(h - 1, Math.max(0, Math.floor(v * h))) * w + Math.min(w - 1, Math.max(0, Math.floor(u * w)))) * c + k] / 255;

// What stops light: everything but glass, leaves and the city far away. Only what is near a room is needed.
const boxes = [...data.interiors.map((r) => ({ name: r.name, min: r.min, max: r.max, roof: false })), ...ROOFS.map((r) => ({ ...r, roof: true }))].filter((r) => !only || only.test(r.name));
const AROUND = 45;
const parts = [];
let count = 0;
for (const p of head.parts) {
  if (p.prop || p.file === 'around' || p.alpha === 'BLEND' || /^COL_/.test(p.name) || /^LEAF/.test(p.mat)) continue;
  const q = { mat: p.mat.split('.')[0], map: p.map, pos: view(Float32Array, p.pos), idx: view(Uint32Array, p.idx), col: view(Uint8Array, p.col), uv: view(Float32Array, p.uv), light: p.light[1] ? view(Uint8Array, p.light) : null, name: p.name, file: p.file };
  const near = [];
  for (let i = 0; i < q.idx.length; i += 3) {
    const at = [0, 1, 2].map((k) => Math.min(...[0, 1, 2].map((v) => q.pos[q.idx[i + v] * 3 + k])));
    const to = [0, 1, 2].map((k) => Math.max(...[0, 1, 2].map((v) => q.pos[q.idx[i + v] * 3 + k])));
    if (boxes.some((b) => [0, 1, 2].every((k) => at[k] < b.max[k] + AROUND && to[k] > b.min[k] - AROUND))) near.push(i);
  }
  if (!near.length) continue;
  q.near = near;
  q.first = count;
  count += near.length;
  parts.push(q);
}
const position = new Float32Array(count * 9);
const partOf = new Uint16Array(count);
parts.forEach((p, n) => p.near.forEach((i, k) => {
  partOf[p.first + k] = n;
  for (let v = 0; v < 3; v++) position.set(p.pos.subarray(p.idx[i + v] * 3, p.idx[i + v] * 3 + 3), (p.first + k) * 9 + v * 3);
}));
console.log(count, 'triangles');
const bvh = new MeshBVH(new BufferGeometry().setAttribute('position', new BufferAttribute(position, 3)), { indirect: true });

const [A, B, C, N, U, V, P] = Array.from({ length: 7 }, () => new Vector3());
const corners = (t) => { A.fromArray(position, t * 9); B.fromArray(position, t * 9 + 3); C.fromArray(position, t * 9 + 6); N.crossVectors(U.subVectors(B, A), V.subVectors(C, A)); return N; };
/** Traced light on a triangle at a point, as the page shows it: what a white surface there would send out. Adds the sun if asked. */
function lightAt(t, at, sun, out) {
  const p = parts[partOf[t]];
  const i = p.near[t - p.first];
  corners(t);
  // U and V still hold two sides of the triangle.
  P.copy(at).sub(A);
  const [uu, uv, vv, pu, pv] = [U.dot(U), U.dot(V), V.dot(V), P.dot(U), P.dot(V)], all = uu * vv - uv * uv || 1e-12;
  const b = Math.min(1, Math.max(0, (vv * pu - uv * pv) / all)), c = Math.min(1 - b, Math.max(0, (uu * pv - uv * pu) / all)), w = [1 - b - c, b, c];
  const [x, y, z] = [p.idx[i], p.idx[i + 1], p.idx[i + 2]];
  const mix = (a, size, k) => w[0] * a[x * size + k] + w[1] * a[y * size + k] + w[2] * a[z * size + k];
  const paint = [0, 1, 2].map((k) => (mix(p.col, 3, k) / 255) ** 2);
  let lit = null, sunny = 0;
  if (p.light) { lit = [0, 1, 2].map((k) => (mix(p.light, 4, k) / 255) ** 2 * SCALE); sunny = mix(p.light, 4, 3) / 255; }
  else if (p.map) {
    const u = mix(p.uv, 2, 0), v = mix(p.uv, 2, 1), m = maps[p.map];
    const s = [0, 1, 2].map((k) => texel(m.light, u, v, k)), grey = (s[0] + s[1] + s[2]) / 3;
    lit = s.map((q) => (grey + (q - grey) / 3) ** 2 * SCALE); sunny = texel(m.sun, u, v, 0);
  }
  out.lit = lit; out.paint = paint; out.normal.copy(N).normalize(); out.sunny = sun ? sunny : 0; out.part = p;
  return out;
}

// Lamps in pieces of a hand's width or two.
const lamps = [];
for (let t = 0; t < count; t++) {
  const m = /^LAMP_(.*)/.exec(parts[partOf[t]].mat);
  const known = m && LAMPS[m[1]];
  if (!known) continue;
  const area = corners(t).length() / 2;
  const glow = lin(known[0]).map((c) => c * known[1]);
  const n = Math.min(40, Math.ceil(Math.sqrt(area / 0.12)));
  const normal = N.clone().normalize();
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    let [a, b] = [(i + 0.5) / n, (j + 0.5) / n];
    if (a + b > 1) [a, b] = [1 - a, 1 - b];
    lamps.push({ at: A.clone().addScaledVector(U.subVectors(B, A), a).addScaledVector(V.subVectors(C, A), b), normal, power: glow.map((g) => (g * area) / n / n), all: (glow[1] * area) / n / n, name: m[1] });
  }
}
console.log(lamps.length, 'pieces of lamps');

const ray = new Ray();
const dir = new Vector3();
const found = { normal: new Vector3() };
const golden = Math.PI * (3 - Math.sqrt(5));
/** Calls `add` with the light that reaches a point from each direction: radiance times solid angle over pi, and whether it came straight from a lamp. */
function gather(at, rays, local, seed, add, half = null) {
  let inside = 0, closest = Infinity;
  for (let r = 0; r < rays; r++) {
    const y = 1 - (2 * (r + 0.5)) / rays, s = Math.sqrt(1 - y * y), a = golden * r + seed * 6.283;
    dir.set(Math.cos(a) * s, y, Math.sin(a) * s);
    if (half && dir.dot(half) <= 0) continue;
    ray.origin.copy(at); ray.direction.copy(dir);
    const hit = bvh.raycastFirst(ray, DoubleSide);
    const w = 4 / rays;
    if (!hit) { const k = dir.y > 0 ? 1 : 0.25; add(dir, open.map((v) => v * k * w), false); continue; }
    closest = Math.min(closest, hit.distance);
    lightAt(hit.faceIndex, hit.point, true, found);
    if (found.normal.dot(dir) > 0) { inside++; if (found.part.mat !== 'fabric') continue; }
    if (!found.lit || /^LAMP_/.test(found.part.mat)) continue;
    const day = found.sunny * Math.max(0, found.normal.dot(toSun)) / Math.PI;
    const d = dir; add(d, found.lit.map((v, k) => found.paint[k] * 0.95 * (v + day * sky.sun[k]) * w), false);
  }
  if (local.length) {
    let sum = 0;
    const way = new Vector3();
    const weights = local.map((l) => { way.subVectors(l.at, at); const d2 = Math.max(way.lengthSq(), 0.15); if (half && way.dot(half) <= 0) return sum; return (sum += (l.all * Math.abs(way.dot(l.normal))) / (d2 * Math.sqrt(d2))); });
    if (sum > 0) for (let r = 0, i = 0; r < TO_LAMPS; r++) {
      const pick = ((r + ((seed * 7.77) % 1)) / TO_LAMPS) * sum;
      while (i < weights.length - 1 && weights[i] <= pick) i++;
      const l = local[i], own = weights[i] - (i ? weights[i - 1] : 0);
      if (own <= 0) continue;
      way.subVectors(l.at, at); const d = way.length(); way.divideScalar(d);
      ray.origin.copy(at); ray.direction.copy(way);
      const hit = bvh.raycastFirst(ray, DoubleSide);
      if (hit && hit.distance < d - 0.06) continue;
      const k = ((Math.abs(way.dot(l.normal)) / Math.max(d * d, 0.15)) * sum) / own / TO_LAMPS / Math.PI;
      add(way, l.power.map((v) => v * k), true);
    }
  }
  return { inside: inside / rays, closest };
}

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
