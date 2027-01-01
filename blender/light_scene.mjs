// Shared by room_light.mjs and relight.mjs: the models with the light they already carry, and rays through them.
// Every surface sends back its own traced light, so a look around from any point tells how much light gets there, lamps included.
import fs from 'node:fs';
import zlib from 'node:zlib';
import sharp from 'sharp';
import { BufferAttribute, BufferGeometry, DoubleSide, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';

/** Radiance of the lamps as they were traced. */
const LAMPS = JSON.parse(fs.readFileSync(new URL('./lamp_radiance.json', import.meta.url)));
/** Rays towards lamps, for each point. */
const TO_LAMPS = 72;

/** `dump`: what dump_models.mjs wrote. `boxes`: where points will be; what is far from all of them is left out. */
export async function openScene(PUBLIC, DUMP, boxes) {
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
const AROUND = 45;
const parts = [];
let count = 0;
for (const p of head.parts) {
  if (p.prop || p.file === 'around' || p.alpha === 'BLEND' || /^COL_/.test(p.name) || /^LEAF/.test(p.mat)) continue;
  const q = { mat: p.mat.split('.')[0], fullMat: p.mat, map: p.map, pos: view(Float32Array, p.pos), idx: view(Uint32Array, p.idx), col: view(Uint8Array, p.col), uv: view(Float32Array, p.uv), light: p.light[1] ? view(Uint8Array, p.light) : null, name: p.name, file: p.file };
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
corners.points = [A, B, C];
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
/** Calls `add` with the light that reaches a point from each direction: radiance times solid angle over pi, and whether it came straight from a lamp or from the sky. */
function gather(at, rays, local, seed, add, half = null) {
  let inside = 0, closest = Infinity;
  for (let r = 0; r < rays; r++) {
    const y = 1 - (2 * (r + 0.5)) / rays, s = Math.sqrt(1 - y * y), a = golden * r + seed * 6.283;
    dir.set(Math.cos(a) * s, y, Math.sin(a) * s);
    if (half && dir.dot(half) <= 0) continue;
    ray.origin.copy(at); ray.direction.copy(dir);
    const hit = bvh.raycastFirst(ray, DoubleSide);
    const w = 4 / rays;
    if (!hit) { const k = dir.y > 0 ? 1 : 0.25; add(dir, open.map((v) => v * k * w), false, true); continue; }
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


return { data, head, parts, partOf, count, position, corners, normal: N, lightAt, lamps, gather, maps, SCALE, open };
}
