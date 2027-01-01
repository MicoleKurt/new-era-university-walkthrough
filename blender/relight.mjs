// node blender/relight.mjs PUBLIC DUMP MAP x0,y0,z0,x1,y1,z1 [--rays 384] [--passes 1] [--small DIR] [--only regex] : measures the light of all surfaces in a box anew.
// For dark places that were traced with too few rays and came out cloudy, and for parts that were built or moved after the last trace. DUMP is what
// `node blender/dump_models.mjs PUBLIC DUMP` wrote. Changes PUBLIC/light/MAP.webp; wear and sun stay. With --small the light for the corners of small parts
// goes to DIR/small_<model>.json and .bin for put_small.mjs. New parts that had no light yet need --passes 3, so that it can travel from wall to wall.
import fs from 'node:fs';
import sharp from 'sharp';
import { Vector3 } from 'three';
import { openScene } from './light_scene.mjs';

const [PUBLIC, DUMP, MAP, where] = process.argv.slice(2);
const option = (k, d) => (process.argv.includes(k) ? process.argv[process.argv.indexOf(k) + 1] : d);
const [x0, y0, z0, x1, y1, z1] = where.split(',').map(Number);
const box = { min: [x0, y0, z0], max: [x1, y1, z1] };
const RAYS = +option('--rays', 384) * 2; // half of them point into the wall and are left out
const PASSES = +option('--passes', 1);
const SMALL = option('--small', null);
const only = new RegExp(option('--only', '.'));
/** Light is measured at every third texel and shared with its neighbours on the same surface. */
const EACH = 3;
/** Towards the edge of the box the old light takes over, in metres. */
const EDGE = 0.6;
const { parts, partOf, count, corners, normal: N, lightAt, lamps, gather, maps, SCALE, open } = await openScene(PUBLIC, DUMP, [box]);
const [A, B, C] = corners.points;
const inBox = (p, m = 0) => [0, 1, 2].every((k) => p.getComponent(k) > box.min[k] - m && p.getComponent(k) < box.max[k] + m);
const local = lamps.filter((l) => [0, 1, 2].every((k) => l.at.getComponent(k) > box.min[k] - 12 && l.at.getComponent(k) < box.max[k] + 12));
const { light } = maps[MAP];
const { w, h, c: channels, px } = light;

let seed = 1;
/** Light at a place on a surface, or null inside something else. */
function measure(at, normal) {
  const sum = [0, 0, 0, 0];
  seed = (seed * 16807) % 2147483647;
  const near = lamps.length > 400 ? local.filter((l) => l.at.distanceToSquared(at) < 400) : local;
  const { inside, closest } = gather(at.clone().addScaledVector(normal, 0.04), RAYS, near, seed / 2147483647, (d, e, lamp, sky) => { const c = Math.max(0, d.dot(normal)); for (let k = 0; k < 3; k++) sum[k] += e[k] * c; if (sky) sum[3] += e[1] * c; }, normal);
  return inside > 0.2 || closest < 0.012 ? null : sum;
}
/** Light from four numbers, the last of which is how much of the green came straight from the sky. Only what is dark or gets its light indoors is measured anew: open walls were traced well, and the sky here is the same all round. */
const DARK = process.argv.includes('--all') ? [1e6, 1e7] : [0.1, 0.28];
const ramp = (x, [a, b]) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return 1 - t * t * (3 - 2 * t); };
const dark = (before, now, sky) => Math.max(ramp(Math.max(before, now) / open[1], DARK), ramp(sky / Math.max(now, 1e-5), [0.12, 0.35]));
const feather = (p) => Math.min(1, Math.max(0, Math.min(...[0, 2].map((k) => Math.min(p.getComponent(k) - box.min[k], box.max[k] - p.getComponent(k)))) / EDGE));

// Which triangle covers each texel.
const own = new Int32Array(w * h).fill(-1);
const list = [];
for (let t = 0; t < count; t++) {
  const p = parts[partOf[t]];
  if (p.map !== MAP || !only.test(p.name)) continue;
  corners(t);
  // Both halves of a wall count as soon as they reach into the box. Which of their texels do is asked later.
  const low = A.clone().min(B).min(C), high = A.clone().max(B).max(C);
  if (![0, 1, 2].every((k) => low.getComponent(k) < box.max[k] && high.getComponent(k) > box.min[k])) continue;
  const i = p.near[t - p.first];
  const uv = [0, 1, 2].map((v) => [p.uv[p.idx[i + v] * 2] * w - 0.5, p.uv[p.idx[i + v] * 2 + 1] * h - 0.5]);
  const det = (uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1]);
  if (Math.abs(det) < 1e-6) continue;
  const normal = N.clone().normalize();
  const entry = list.push({ t, normal, uv, det, a: A.clone(), ab: B.clone().sub(A), ac: C.clone().sub(A) }) - 1;
  const xs = uv.map((q) => q[0]), ys = uv.map((q) => q[1]);
  for (let y = Math.max(0, Math.floor(Math.min(...ys)) - 1); y <= Math.min(h - 1, Math.ceil(Math.max(...ys)) + 1); y++) for (let x = Math.max(0, Math.floor(Math.min(...xs)) - 1); x <= Math.min(w - 1, Math.ceil(Math.max(...xs)) + 1); x++) {
    const [b, c] = weights(list[entry], x, y), rim = 1.05 / Math.sqrt(Math.abs(det));
    const inner = b >= 0 && c >= 0 && b + c <= 1;
    if (inner || (own[y * w + x] < 0 && b > -rim && c > -rim && b + c < 1 + rim)) own[y * w + x] = entry;
  }
}
function weights({ uv: [o, p, q], det }, x, y) {
  return [((x - o[0]) * (q[1] - o[1]) - (q[0] - o[0]) * (y - o[1])) / det, ((p[0] - o[0]) * (y - o[1]) - (x - o[0]) * (p[1] - o[1])) / det];
}
function place(entry, x, y) {
  let [b, c] = weights(entry, x, y);
  b = Math.max(0.002, b), c = Math.max(0.002, c);
  const s = Math.max(1, (b + c) / 0.998);
  return entry.a.clone().addScaledVector(entry.ab, b / s).addScaledVector(entry.ac, c / s);
}
const texels = own.reduce((n, v) => n + (v >= 0), 0);
console.log(list.length, 'triangles of', MAP, texels, 'texels,', local.length, 'pieces of lamps');

const show = (v) => Math.sqrt(Math.min(1, Math.max(0, v / SCALE)));
for (let pass = 0; pass < PASSES; pass++) {
  const found = new Map();
  let bad = 0, last = Date.now(), n = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = own[y * w + x];
    if (k < 0) continue;
    // Small patches and corners get their own points, large ones every third.
    const lone = ![[-EACH, 0], [EACH, 0], [0, -EACH], [0, EACH]].some(([a, b]) => { const m = own[(y + b) * w + x + a]; return m >= 0 && list[m].normal.dot(list[k].normal) > 0.95; });
    if (!(x % EACH === 0 && y % EACH === 0) && !(lone && (x + y) % 2 === 0)) continue;
    const at = place(list[k], x, y);
    if (!inBox(at, 0.05)) continue;
    const got = measure(at, list[k].normal);
    if (got) found.set(y * w + x, { at, got, k }); else bad++;
    n++;
    if (Date.now() - last > 60000) { last = Date.now(); console.log('pass', pass, 'row', y, 'of', h, n, 'points'); }
  }
  // What small parts get, worked out from the same light as the walls.
  const small = SMALL ? corners_(pass === PASSES - 1) : null;
  const next = Buffer.from(px);
  let changed = 0, moved = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = own[y * w + x];
    if (k < 0) continue;
    const entry = list[k], at = place(entry, x, y);
    if (!inBox(at, 0.3)) continue;
    let sum = [0, 0, 0, 0], all = 0;
    for (let b = -5; b <= 5; b++) for (let a = -5; a <= 5; a++) {
      const f = found.get((y + b) * w + x + a);
      if (!f || list[f.k].normal.dot(entry.normal) < 0.95) continue;
      const d = f.at.distanceTo(at), off = Math.abs(f.at.clone().sub(at).dot(entry.normal));
      if (d > 0.9 || off > 0.04) continue;
      const weight = Math.exp(-(a * a + b * b) / 7);
      for (let c = 0; c < 4; c++) sum[c] += Math.sqrt(f.got[c]) * weight;
      all += weight;
    }
    if (all < 0.05) continue;
    const i = (y * w + x) * channels, s = [0, 1, 2].map((c) => px[i + c] / 255), g0 = (s[0] + s[1] + s[2]) / 3;
    const before = s.map((q) => g0 + (q - g0) / 3), t = PASSES > 1 ? feather(at) : feather(at) * dark(before[1] ** 2 * SCALE, (sum[1] / all) ** 2, (sum[3] / all) ** 2);
    const v = sum.slice(0, 3).map((q, c) => before[c] * (1 - t) + show((q / all) ** 2) * t);
    moved += Math.abs(Math.log((v[1] + 0.02) / (before[1] + 0.02))), changed++;
    // Colours stand three times as far from grey as they are, see store() in fit_light.py. A little noise hides the steps of eight bits.
    const grey = (v[0] + v[1] + v[2]) / 3;
    let much = 3;
    for (const q of v) much = Math.min(much, (q > grey ? 1 - grey : grey) / Math.max(Math.abs(q - grey), 1e-5));
    const noise = (((x * 0.7548777 + y * 0.5698403) % 1) - 0.5) * 0.9;
    v.forEach((q, c) => (next[i + c] = Math.min(255, Math.max(0, Math.round((grey + (q - grey) * Math.max(1, much)) * 255 + noise)))));
  }
  next.copy(px);
  small?.();
  console.log('pass', pass, found.size, 'points,', bad, 'inside other things,', changed, 'texels, changed by', (100 * (Math.exp(moved / Math.max(1, changed)) - 1)).toFixed(0), '% on average');
}
await sharp(px, { raw: { width: w, height: h, channels } }).webp({ quality: 89, alphaQuality: 75, exact: true, effort: 6, smartSubsample: true }).toFile(`${PUBLIC}/light/${MAP}.webp.new`);
fs.renameSync(`${PUBLIC}/light/${MAP}.webp.new`, `${PUBLIC}/light/${MAP}.webp`);
console.log(`${MAP}.webp`, fs.statSync(`${PUBLIC}/light/${MAP}.webp`).size);

/** Measures the corners of small parts in the box, a little inside their faces. Returns what puts the light in; on the last pass it writes the files as well. */
function corners_(write) {
  const todo = [];
  for (const p of parts) {
    if (!p.light || /^LAMP_/.test(p.mat) || !only.test(p.name)) continue;
    const n = p.pos.length / 3, sum = new Float32Array(n * 3), way = new Float32Array(n * 3), used = new Float32Array(n);
    const at = new Vector3(), mid = new Vector3();
    for (let f = 0; f < p.near.length; f++) {
      corners(p.first + f); const normal = N.clone().normalize(); mid.copy(A).add(B).add(C).divideScalar(3);
      if (!inBox(mid)) continue;
      [A, B, C].forEach((q, v) => { const i = p.idx[p.near[f] + v]; at.copy(mid).addScaledVector(q.clone().sub(mid), 0.78); used[i]++; for (let k = 0; k < 3; k++) sum[i * 3 + k] += at.getComponent(k), way[i * 3 + k] += normal.getComponent(k); });
    }
    const known = new Map(), out = new Map();
    for (let i = 0; i < n; i++) {
      if (!used[i]) continue;
      at.fromArray(sum, i * 3).divideScalar(used[i]); const normal = new Vector3().fromArray(way, i * 3).normalize();
      const key = [...at.toArray().map((v) => Math.round(v * 12)), ...normal.toArray().map((v) => Math.round(v * 3))].join();
      if (!known.has(key)) known.set(key, measure(at, normal));
      if (known.get(key)) out.set(i, known.get(key));
    }
    if (out.size) todo.push([p, out]);
  }
  return () => {
    for (const [p, out] of todo) for (const [i, got] of out) { const t = PASSES > 1 ? 1 : dark((p.light[i * 4 + 1] / 255) ** 2 * SCALE, got[1], got[3]); got.slice(0, 3).forEach((v, k) => (p.light[i * 4 + k] = Math.round(p.light[i * 4 + k] * (1 - t) + show(v) * 255 * t))); }
    if (!write) return;
    fs.mkdirSync(SMALL, { recursive: true });
    for (const file of new Set(todo.map(([p]) => p.file))) {
      const rows = [], bytes = [];
      let from = 0;
      for (const [p] of todo.filter(([q]) => q.file === file)) {
        const n = p.pos.length / 3, mean = [0, 1, 2].map((k) => { let s = 0; for (let i = 0; i < n; i++) s += p.pos[i * 3 + k]; return Math.round((s / n) * 100); });
        rows.push({ name: p.name, mat: p.fullMat, count: n, at: mean, from });
        bytes.push(Buffer.from(Uint8Array.from({ length: n * 3 }, (_, i) => Math.min(254, Math.round(p.light[Math.floor(i / 3) * 4 + (i % 3)] / 2) * 2))));
        from += n * 3;
      }
      fs.writeFileSync(`${SMALL}/small_${file}.json`, JSON.stringify(rows));
      fs.writeFileSync(`${SMALL}/small_${file}.bin`, Buffer.concat(bytes));
      console.log('small', file, rows.length, 'parts');
    }
  };
}
