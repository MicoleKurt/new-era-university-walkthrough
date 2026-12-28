// Reads and writes GLB files whose shapes are packed with EXT_meshopt_compression, without loss: points stay as the format's filters
// left them. Views that several shapes share are cut down to what is still in use.
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const EXT = 'EXT_meshopt_compression';
const MAGIC = 0x46546c67;
export const ready = Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);

const WIDTH = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const BYTES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const elementBytes = (a) => WIDTH[a.type] * BYTES[a.componentType];

/** The JSON of a GLB, and the bytes of every view. Packed views come unpacked but with their filter still on. */
export function readGlb(file, name = 'file') {
  if (file.length < 20 || file.readUInt32LE(0) !== MAGIC) throw new Error(`${name} is not a GLB file.`);
  const jsonLength = file.readUInt32LE(12);
  const json = JSON.parse(file.toString('utf8', 20, 20 + jsonLength));
  const bin = file.subarray(28 + jsonLength);
  const views = (json.bufferViews ?? []).map((view) => {
    const packed = view.extensions?.[EXT];
    if (!packed) return bin.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength);
    const out = new Uint8Array(packed.count * packed.byteStride);
    MeshoptDecoder.decodeGltfBuffer(out, packed.count, packed.byteStride, bin.subarray(packed.byteOffset ?? 0, (packed.byteOffset ?? 0) + packed.byteLength), packed.mode);
    return out;
  });
  return { json, views };
}

const unfiltered = new WeakMap();
/** The bytes of a view with its filter taken off, as the page will see them. */
function plain(model, v) {
  const packed = model.json.bufferViews[v].extensions?.[EXT];
  const data = model.views[v];
  if (!packed?.filter || packed.filter === 'NONE') return data;
  const known = unfiltered.get(data);
  if (known) return known;
  // Filters are part of unpacking, so these points take the way through a packed copy.
  const out = new Uint8Array(data.length);
  MeshoptDecoder.decodeGltfBuffer(out, packed.count, packed.byteStride, MeshoptEncoder.encodeGltfBuffer(data, packed.count, packed.byteStride, packed.mode), packed.mode, packed.filter);
  unfiltered.set(data, out);
  return out;
}

const READ = {
  5120: (at, o) => at.getInt8(o), 5121: (at, o) => at.getUint8(o), 5122: (at, o) => at.getInt16(o, true),
  5123: (at, o) => at.getUint16(o, true), 5125: (at, o) => at.getUint32(o, true), 5126: (at, o) => at.getFloat32(o, true),
};
const TOP = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 };

/** The values of an accessor as the page will see them, one point after the other. */
export function readAccessor(model, index) {
  const a = model.json.accessors[index];
  const view = model.json.bufferViews[a.bufferView];
  const data = plain(model, a.bufferView);
  const stride = view.extensions?.[EXT]?.byteStride ?? view.byteStride ?? elementBytes(a);
  const at = new DataView(data.buffer, data.byteOffset, data.byteLength);
  const [width, read, top] = [WIDTH[a.type], READ[a.componentType], a.normalized ? TOP[a.componentType] : 1];
  const out = new Float64Array(a.count * width);
  for (let i = 0; i < a.count; i++) for (let k = 0; k < width; k++) out[i * width + k] = read(at, (a.byteOffset ?? 0) + i * stride + k * BYTES[a.componentType]) / top;
  return out;
}

/** Adds one packed view that holds several lists of points, and returns the index of an accessor for each. */
export function addPoints(model, lists, stride, accessor) {
  const { json, views } = model;
  const bytes = Buffer.concat(lists);
  json.bufferViews.push({ buffer: 0, byteLength: bytes.length, byteStride: stride, extensions: { [EXT]: { byteStride: stride, count: bytes.length / stride, mode: 'ATTRIBUTES' } } });
  views.push(bytes);
  let at = 0;
  return lists.map((list) => {
    json.accessors.push({ bufferView: views.length - 1, byteOffset: at, count: list.length / stride, ...accessor });
    at += list.length;
    return json.accessors.length - 1;
  });
}

/** A list with only the entries that are in use, and where each old one went. */
function compact(list, used) {
  const to = new Map();
  const out = [];
  (list ?? []).forEach((item, i) => {
    if (used.has(i)) to.set(i, out.push(item) - 1);
  });
  return { out, to };
}

const every = (nodes, run) => nodes?.forEach(run);

/** Drops nodes, meshes, materials, pictures and points that no scene shows any more. Changes `model`. */
export function prune(model) {
  const { json, views } = model;
  const nodes = new Set();
  const visit = (n) => {
    nodes.add(n);
    every(json.nodes[n].children, visit);
  };
  every(json.scenes, (s) => every(s.nodes, visit));
  // Bones can stand outside the scene.
  every(json.skins, (s) => every(s.joints, (j) => nodes.add(j)));
  if (nodes.size !== json.nodes.length) {
    const { out, to } = compact(json.nodes, nodes);
    json.nodes = out;
    for (const n of out) if (n.children) n.children = n.children.map((c) => to.get(c));
    for (const s of json.scenes) s.nodes = s.nodes.map((n) => to.get(n));
    every(json.skins, (s) => {
      s.joints = s.joints.map((j) => to.get(j));
      if (s.skeleton !== undefined) s.skeleton = to.get(s.skeleton);
    });
    every(json.animations, (a) => every(a.channels, (c) => (c.target.node = to.get(c.target.node))));
  }

  const keep = (name, used, relink) => {
    if (!json[name]) return;
    const { out, to } = compact(json[name], used);
    if (out.length === json[name].length) return;
    json[name] = out;
    if (out.length === 0) delete json[name];
    relink((i) => to.get(i));
  };
  const primitives = () => (json.meshes ?? []).flatMap((m) => m.primitives);
  keep('meshes', new Set(json.nodes.filter((n) => n.mesh !== undefined).map((n) => n.mesh)), (to) => json.nodes.forEach((n) => n.mesh !== undefined && (n.mesh = to(n.mesh))));
  keep('materials', new Set(primitives().map((p) => p.material)), (to) => primitives().forEach((p) => p.material !== undefined && (p.material = to(p.material))));
  const slots = [];
  const find = (o) => {
    for (const [key, value] of Object.entries(o)) {
      if (value === null || typeof value !== 'object') continue;
      if (/texture$/i.test(key) && value.index !== undefined) slots.push(value);
      find(value);
    }
  };
  every(json.materials, find);
  keep('textures', new Set(slots.map((s) => s.index)), (to) => slots.forEach((s) => (s.index = to(s.index))));
  const sources = (json.textures ?? []).flatMap((t) => [t, ...Object.values(t.extensions ?? {})]).filter((s) => s.source !== undefined);
  keep('images', new Set(sources.map((s) => s.source)), (to) => sources.forEach((s) => (s.source = to(s.source))));

  const holders = [];
  const hold = (o, key) => o[key] !== undefined && holders.push([o, key]);
  for (const p of primitives()) {
    hold(p, 'indices');
    for (const list of [p.attributes, ...(p.targets ?? [])]) for (const key of Object.keys(list)) hold(list, key);
  }
  for (const n of json.nodes) for (const key of Object.keys(n.extensions?.EXT_mesh_gpu_instancing?.attributes ?? {})) hold(n.extensions.EXT_mesh_gpu_instancing.attributes, key);
  every(json.skins, (s) => hold(s, 'inverseBindMatrices'));
  every(json.animations, (a) => every(a.samplers, (s) => (hold(s, 'input'), hold(s, 'output'))));
  keep('accessors', new Set(holders.map(([o, key]) => o[key])), (to) => holders.forEach(([o, key]) => (o[key] = to(o[key]))));

  // Views last: each keeps the stretches that accessors still read.
  const readers = new Map();
  every(json.accessors, (a) => a.bufferView !== undefined && readers.set(a.bufferView, [...(readers.get(a.bufferView) ?? []), a]));
  for (const [v, accessors] of readers) {
    const view = json.bufferViews[v];
    const packed = view.extensions?.[EXT];
    if (!packed) continue;
    const stride = packed.byteStride;
    const spans = new Map();
    for (const a of accessors) {
      const from = a.byteOffset ?? 0;
      if (from % stride !== 0 && packed.mode === 'ATTRIBUTES') spans.clear();
      spans.set(`${from}|${a.count}`, { from, length: a.count * stride });
    }
    const list = [...spans.values()].sort((p, q) => p.from - q.from);
    const total = list.reduce((sum, s) => sum + s.length, 0);
    const apart = list.every((s, i) => i === 0 || list[i - 1].from + list[i - 1].length <= s.from) && accessors.every((a) => (a.byteOffset ?? 0) % stride === 0);
    if (!apart || total >= views[v].length) continue;
    const bytes = new Uint8Array(total);
    const to = new Map();
    let at = 0;
    for (const { from, length } of list) {
      bytes.set(views[v].subarray(from, from + length), at);
      to.set(from, at);
      at += length;
    }
    views[v] = bytes;
    packed.count = total / stride;
    for (const a of accessors) a.byteOffset = to.get(a.byteOffset ?? 0);
  }
  const images = (json.images ?? []).filter((i) => i.bufferView !== undefined);
  const { out, to } = compact(json.bufferViews, new Set([...readers.keys(), ...images.map((i) => i.bufferView)]));
  model.views = views.filter((_, i) => to.has(i));
  json.bufferViews = out;
  every(json.accessors, (a) => a.bufferView !== undefined && (a.bufferView = to.get(a.bufferView)));
  for (const i of images) i.bufferView = to.get(i.bufferView);
  return model;
}

/** Packs the views again and returns the file. */
export function writeGlb({ json, views }) {
  const parts = [];
  let at = 0;
  let unpacked = 0;
  const add = (bytes) => {
    const from = at;
    parts.push(bytes);
    at += bytes.length;
    const rest = -at & 3;
    if (rest > 0) parts.push(new Uint8Array(rest));
    at += rest;
    return from;
  };
  const bufferViews = json.bufferViews?.map((view, i) => {
    const packed = view.extensions?.[EXT];
    if (!packed) return { ...view, buffer: 0, byteOffset: add(views[i]), byteLength: views[i].length };
    const data = MeshoptEncoder.encodeGltfBuffer(views[i], packed.count, packed.byteStride, packed.mode, 1);
    const out = { ...view, buffer: 1, byteOffset: unpacked, byteLength: views[i].length, extensions: { [EXT]: { ...packed, buffer: 0, byteOffset: add(data), byteLength: data.length } } };
    unpacked += views[i].length + (-views[i].length & 3);
    return out;
  });
  const buffers = [{ byteLength: at }];
  if (unpacked > 0) buffers.push({ byteLength: unpacked, extensions: { [EXT]: { fallback: true } } });
  const text = Buffer.from(JSON.stringify({ ...json, buffers, ...(bufferViews ? { bufferViews } : {}) }));
  const body = Buffer.concat([text, Buffer.alloc(-text.length & 3, 0x20)]);
  const head = Buffer.alloc(20);
  const total = 28 + body.length + at;
  [MAGIC, 2, total, body.length, 0x4e4f534a].forEach((v, i) => head.writeUInt32LE(v, i * 4));
  const bin = Buffer.alloc(8);
  bin.writeUInt32LE(at, 0);
  bin.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([head, body, bin, ...parts], total);
}
