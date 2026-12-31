// node blender/put_small.mjs LIGHT_DIR MODELS_DIR : writes the light that trace_shipped.py measured for small parts into the corners of the models.
// LIGHT_DIR holds small_<model>.json and .bin from fit_light.py. A part is recognised by its name, its number of corners and their places, so any version of
// a model will do: parts that have changed since keep their light. Nothing else in the file is touched. Needs meshoptimizer and @gltf-transform.
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , from, models] = process.argv;
const EXT = 'EXT_meshopt_compression';
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
/** The same number for the same places, to a centimetre. */
export function mark(node, primitive) {
  const m = node.getWorldMatrix(), p = primitive.getAttribute('POSITION'), v = [];
  let x = 0, y = 0, z = 0;
  for (let i = 0; i < p.getCount(); i++) {
    p.getElement(i, v);
    x += m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12], y += m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13], z += m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14];
  }
  return [x, y, z].map((s) => Math.round((s / p.getCount()) * 100));
}
for (const f of fs.readdirSync(from).filter((n) => /^small_.*\.json$/.test(n))) {
  const list = JSON.parse(fs.readFileSync(`${from}/${f}`));
  const light = fs.readFileSync(`${from}/${f.replace('.json', '.bin')}`);
  const file = `${models}/${f.slice(6, -5)}.glb`;
  const raw = fs.readFileSync(file), n = raw.readUInt32LE(12), gltf = JSON.parse(raw.toString('utf8', 20, 20 + n)), bin = raw.subarray(28 + n);
  const doc = await io.readBinary(raw);
  const views = new Map();
  const open = (i) => {
    if (views.has(i)) return views.get(i);
    const e = gltf.bufferViews[i].extensions[EXT], plain = new Uint8Array(e.count * e.byteStride);
    MeshoptDecoder.decodeGltfBuffer(plain, e.count, e.byteStride, bin.subarray(e.byteOffset ?? 0, (e.byteOffset ?? 0) + e.byteLength), e.mode);
    views.set(i, plain);
    return plain;
  };
  const known = new Map(list.map((p) => [`${p.name}|${p.count}|${p.mat}`, []]));
  for (const p of list) known.get(`${p.name}|${p.count}|${p.mat}`).push(p);
  let done = 0, left = 0;
  // The order of nodes and primitives is that of the file.
  const nodes = doc.getRoot().listNodes();
  nodes.forEach((node, k) => node.getMesh()?.listPrimitives().forEach((primitive, q) => {
    if (!primitive.getAttribute('TEXCOORD_2')) return;
    let top = node;
    while (top.getParentNode()) top = top.getParentNode();
    const place = mark(node, primitive);
    const own = (known.get(`${node.getName() || top.getName()}|${primitive.getAttribute('POSITION').getCount()}|${primitive.getMaterial()?.getName() ?? ''}`) ?? []).find((p) => p.at.every((v, i) => Math.abs(v - place[i]) < 3));
    if (!own) return void left++;
    const { TEXCOORD_1: a, TEXCOORD_2: b } = gltf.meshes[gltf.nodes[k].mesh].primitives[q].attributes;
    for (const [index, put] of [[a, [0, 1]], [b, [2]]]) {
      const c = gltf.accessors[index], plain = open(c.bufferView), stride = gltf.bufferViews[c.bufferView].byteStride ?? 8, view = new DataView(plain.buffer, plain.byteOffset);
      // Filtered numbers are kept as they are stored: eight bits of exponent, then the figure. Light is written in 256ths.
      const filtered = gltf.bufferViews[c.bufferView].extensions[EXT].filter === 'EXPONENTIAL';
      for (let i = 0; i < c.count; i++) put.forEach((channel, j) => {
        const at = (c.byteOffset ?? 0) + i * stride + j * 4, v = Math.round((light[own.from + i * 3 + channel] / 255) * 256);
        if (filtered) view.setUint32(at, (0xf8000000 | v) >>> 0, true);
        else view.setFloat32(at, v / 256, true);
      });
    }
    done++;
  }));
  // Put the file together again, with the changed views packed anew.
  const parts = [];
  let at = 0;
  const seen = new Set();
  const take = (data) => { const start = at, pad = (4 - (data.length % 4)) % 4; parts.push(data, Buffer.alloc(pad)); at += data.length + pad; return start; };
  gltf.bufferViews.forEach((v, i) => {
    const e = v.extensions?.[EXT], q = e ?? v;
    if (q.buffer !== 0) throw new Error(`${file}: view ${i} lies in another buffer`);
    let data = bin.subarray(q.byteOffset ?? 0, (q.byteOffset ?? 0) + q.byteLength);
    if (views.has(i)) {
      data = Buffer.from(MeshoptEncoder.encodeGltfBuffer(views.get(i), e.count, e.byteStride, e.mode));
    }
    q.byteOffset = take(data);
    q.byteLength = data.length;
    seen.add(i);
  });
  gltf.buffers[0].byteLength = at;
  const text = Buffer.from(JSON.stringify(gltf)), json = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, ' ')]), body = Buffer.concat(parts);
  const head = Buffer.alloc(20), mid = Buffer.alloc(8);
  head.write('glTF'), head.writeUInt32LE(2, 4), head.writeUInt32LE(28 + json.length + body.length, 8), head.writeUInt32LE(json.length, 12), head.write('JSON', 16);
  mid.writeUInt32LE(body.length, 0), mid.write('BIN\0', 4);
  fs.writeFileSync(file, Buffer.concat([head, json, mid, body]));
  console.log(file, done, 'parts,', left, 'unknown,', raw.length, '->', 28 + json.length + body.length);
}
