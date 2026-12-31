// node blender/carve.mjs TAKE.bin MODEL.glb [OUT.glb] : takes the triangles listed by goods_places.py out of a finished model, together with the points that only they used.
// Everything else stays bit by bit: points, light, maps, names and order.
// A second run finds nothing to take and leaves the file alone. Needs meshoptimizer.
import fs from 'node:fs';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , list, model, out = model] = process.argv;
await MeshoptDecoder.ready;
await MeshoptEncoder.ready;

// ---- the file as it is
const file = fs.readFileSync(model);
const jsonLength = file.readUInt32LE(12);
const gltf = JSON.parse(file.subarray(20, 20 + jsonLength).toString());
const bin = file.subarray(28 + jsonLength);
const EXT = 'EXT_meshopt_compression';
const packed = (view) => view.extensions?.[EXT];
/** Bytes of a view. Without `filter` they are as the filter of the format wants them, so that they can be packed again without a loss. */
const unpack = (view, filter) => {
  const c = packed(view);
  const to = new Uint8Array(c.count * c.byteStride);
  MeshoptDecoder.decodeGltfBuffer(to, c.count, c.byteStride, bin.subarray(c.byteOffset ?? 0, (c.byteOffset ?? 0) + c.byteLength), c.mode, filter ? c.filter : undefined);
  return to;
};
const cache = new Map();
const bytes = (v) => cache.get(v) ?? cache.set(v, unpack(gltf.bufferViews[v], true)).get(v);
const TYPES = { 5120: [Int8Array, 127], 5121: [Uint8Array, 255], 5122: [Int16Array, 32767], 5123: [Uint16Array, 65535], 5125: [Uint32Array, 1], 5126: [Float32Array, 1] };
const stride = (a) => packed(gltf.bufferViews[a.bufferView]).byteStride;
const element = (a, i, k) => {
  const [Type, top] = TYPES[a.componentType];
  const data = bytes(a.bufferView);
  const v = new Type(data.buffer, data.byteOffset + (a.byteOffset ?? 0) + i * stride(a), 3)[k];
  return a.normalized ? Math.max(v / top, -1) : v;
};
const indices = (a) => {
  const [Type] = TYPES[a.componentType];
  const data = bytes(a.bufferView);
  return new Type(data.buffer, data.byteOffset + (a.byteOffset ?? 0), a.count);
};

// ---- where the primitives stand
const mul = (a, b) => Array.from({ length: 16 }, (_, i) => [0, 1, 2, 3].reduce((s, k) => s + a[k * 4 + (i % 4)] * b[Math.floor(i / 4) * 4 + k], 0));
const local = (n) => {
  if (n.matrix) return n.matrix;
  const [x, y, z, w] = n.rotation ?? [0, 0, 0, 1];
  const [a, b, c] = n.scale ?? [1, 1, 1];
  const [p, q, r] = n.translation ?? [0, 0, 0];
  return [(1 - 2 * (y * y + z * z)) * a, 2 * (x * y + z * w) * a, 2 * (x * z - y * w) * a, 0, 2 * (x * y - z * w) * b, (1 - 2 * (x * x + z * z)) * b, 2 * (y * z + x * w) * b, 0, 2 * (x * z + y * w) * c, 2 * (y * z - x * w) * c, (1 - 2 * (x * x + y * y)) * c, 0, p, q, r, 1];
};
const parts = [];
const walk = (n, above) => {
  const node = gltf.nodes[n];
  const m = mul(above, local(node));
  if (node.mesh !== undefined) for (const p of gltf.meshes[node.mesh].primitives) parts.push({ p, m });
  node.children?.forEach((c) => walk(c, m));
};
gltf.scenes[0].nodes.forEach((n) => walk(n, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]));

// ---- the faces to take, by the cells of their corners
const raw = fs.readFileSync(list);
const count = raw.readInt32LE(0);
const all = new Float32Array(raw.buffer.slice(raw.byteOffset + 4 + count * 4, raw.byteOffset + raw.length));
const CELL = 0.02;
const NEAR = 0.004;
const grid = new Map();
for (let f = 0, q = 0; f < count; f++) {
  for (let k = raw.readInt32LE(4 + f * 4); k > 0; k--, q += 3) {
    const id = [all[q], all[q + 1], all[q + 2]].map((v) => Math.floor(v / CELL)).join();
    (grid.get(id) ?? grid.set(id, []).get(id)).push(f, all[q], all[q + 1], all[q + 2]);
  }
}
const facesAt = (x, y, z) => {
  const found = new Set();
  const span = (v) => [...new Set([Math.floor((v - NEAR) / CELL), Math.floor((v + NEAR) / CELL)])];
  for (const a of span(x)) for (const b of span(y)) for (const c of span(z)) {
    const near = grid.get(`${a},${b},${c}`) ?? [];
    for (let i = 0; i < near.length; i += 4) if (Math.hypot(near[i + 1] - x, near[i + 2] - y, near[i + 3] - z) < NEAR) found.add(near[i]);
  }
  return found;
};

// ---- a triangle goes when all three of its corners are corners of one face
let gone = 0;
let kept = 0;
const newIndex = new Map(); // accessor -> what is left of it
const newPoints = new Map(); // accessor -> which points stay
const empty = new Set();
for (const { p, m } of parts) {
  const at = gltf.accessors[p.attributes.POSITION];
  const from = indices(gltf.accessors[p.indices]);
  const known = new Map();
  const faces = (i) => {
    if (!known.has(i)) {
      const [x, y, z] = [0, 1, 2].map((k) => element(at, i, k));
      known.set(i, facesAt(...[0, 1, 2].map((k) => m[k] * x + m[4 + k] * y + m[8 + k] * z + m[12 + k])));
    }
    return known.get(i);
  };
  const rest = [];
  for (let i = 0; i < from.length; i += 3) {
    const second = faces(from[i + 1]);
    const third = faces(from[i + 2]);
    if ([...faces(from[i])].some((f) => second.has(f) && third.has(f))) gone++;
    else rest.push(from[i], from[i + 1], from[i + 2]);
  }
  kept += rest.length / 3;
  if (rest.length === from.length) continue;
  if (newIndex.has(p.indices) || newPoints.has(p.attributes.POSITION)) throw new Error('two parts share their points');
  if (rest.length === 0) {
    empty.add(p);
    rest.push(from[0], from[0], from[0]);
  }
  const used = [...new Set(rest)].sort((a, b) => a - b);
  const place = new Map(used.map((v, i) => [v, i]));
  newIndex.set(p.indices, rest.map((v) => place.get(v)));
  for (const a of Object.values(p.attributes)) newPoints.set(a, used);
}
console.log(JSON.stringify({ model, taken: gone, kept, 'parts that are gone': empty.size }));
if (gone > 0) {
  // ---- the same views again, shorter
  const chunks = [];
  let size = 0;
  let plain = 0; // where the views would lie without the compression
  const store = (data) => {
    const at = size;
    chunks.push(data, new Uint8Array(-data.length & 3));
    size += data.length + (-data.length & 3);
    return at;
  };
  gltf.bufferViews.forEach((view, v) => {
    const c = packed(view);
    if (!c) {
      const from = bin.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength);
      view.byteOffset = store(from);
      return;
    }
    const mine = gltf.accessors.map((a, i) => [a, i]).filter(([a]) => a.bufferView === v).sort(([a], [b]) => (a.byteOffset ?? 0) - (b.byteOffset ?? 0));
    let data = bin.subarray(c.byteOffset ?? 0, (c.byteOffset ?? 0) + c.byteLength);
    if (mine.some(([, i]) => newIndex.has(i) || newPoints.has(i))) {
      const was = unpack(view, false);
      const pieces = [];
      let length = 0;
      for (const [a, i] of mine) {
        const start = a.byteOffset ?? 0;
        let now = was.subarray(start, start + a.count * c.byteStride);
        if (newPoints.has(i)) {
          const used = newPoints.get(i);
          now = new Uint8Array(used.length * c.byteStride);
          used.forEach((q, k) => now.set(was.subarray(start + q * c.byteStride, start + (q + 1) * c.byteStride), k * c.byteStride));
          a.count = used.length;
          if (a.min) for (const k of [0, 1, 2]) { // the bounds, in the numbers of the file
            const [Type] = TYPES[a.componentType];
            const values = used.map((_, j) => new Type(now.buffer, j * c.byteStride, 3)[k]);
            a.min[k] = values.reduce((x, y) => Math.min(x, y));
            a.max[k] = values.reduce((x, y) => Math.max(x, y));
          }
        } else if (newIndex.has(i)) {
          const [Type] = TYPES[a.componentType];
          now = new Uint8Array(Type.from(newIndex.get(i)).buffer);
          a.count = newIndex.get(i).length;
        }
        a.byteOffset = length;
        pieces.push(now);
        length += now.length;
      }
      const joined = new Uint8Array(length);
      let to = 0;
      for (const q of pieces) {
        joined.set(q, to);
        to += q.length;
      }
      c.count = length / c.byteStride;
      data = MeshoptEncoder.encodeGltfBuffer(joined, c.count, c.byteStride, c.mode, 0);
      view.byteLength = length;
    }
    c.byteLength = data.length;
    c.byteOffset = store(data);
    view.byteOffset = plain;
    plain += view.byteLength + (-view.byteLength & 3);
  });
  for (const mesh of gltf.meshes) if (mesh.primitives.some((p) => !empty.has(p))) mesh.primitives = mesh.primitives.filter((p) => !empty.has(p)); // an empty part of its own keeps one flat triangle that nobody sees
  gltf.buffers.forEach((b) => (b.byteLength = b.extensions?.[EXT]?.fallback ? plain : size));
  const json = Buffer.from(JSON.stringify(gltf));
  const pad = Buffer.alloc(-json.length & 3, ' ');
  const head = Buffer.alloc(20);
  head.write('glTF', 0);
  head.writeUInt32LE(2, 4);
  head.writeUInt32LE(28 + json.length + pad.length + size, 8);
  head.writeUInt32LE(json.length + pad.length, 12);
  head.write('JSON', 16);
  const next = Buffer.alloc(8);
  next.writeUInt32LE(size, 0);
  next.write('BIN\0', 4);
  fs.writeFileSync(out, Buffer.concat([head, json, pad, next, ...chunks]));
  console.log(file.length, '->', fs.statSync(out).size, 'bytes');
}
