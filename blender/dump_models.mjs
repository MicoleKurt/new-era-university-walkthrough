// dump.mjs PUBLIC OUT : the shipped models as plain arrays for the light tracer
import fs from 'node:fs'; import vm from 'node:vm'; import zlib from 'node:zlib'; import { createRequire } from 'node:module';
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder } from 'meshoptimizer';
const [P, OUT] = process.argv.slice(2); fs.mkdirSync(OUT, { recursive: true });
const dir = P + '/../node_modules/three/examples/jsm/libs/basis/';
const mod = { exports: {} }; vm.runInThisContext('(function(module,exports,require,__dirname,__filename){' + fs.readFileSync(dir + 'basis_transcoder.js') + '\n})')(mod, mod.exports, createRequire(import.meta.url), dir, dir + 'x.js');
const B = await mod.exports({ wasmBinary: fs.readFileSync(dir + 'basis_transcoder.wasm') }); B.initializeBasis();
const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const memo = new Map();
async function mean(tex) {
  if (!tex) return [1, 1, 1]; if (memo.has(tex)) return memo.get(tex); let out = [0.5, 0.5, 0.5]; const im = tex.getImage();
  try {
    if (/ktx2/.test(tex.getMimeType())) {
      const k = new B.KTX2File(new Uint8Array(im)); k.startTranscoding(); const l = Math.max(0, k.getLevels() - 5), i = k.getImageLevelInfo(l, 0, 0); const px = new Uint8Array(k.getImageTranscodedSizeInBytes(l, 0, 0, 13)); k.transcodeImage(px, l, 0, 0, 13, 0, -1, -1);
      out = [0, 1, 2].map((c) => { let s = 0, w = 0; for (let q = 0; q < i.origWidth * i.origHeight; q++) { const a = px[q * 4 + 3] / 255; s += lin(px[q * 4 + c] / 255) * a; w += a; } return s / Math.max(w, 1e-3); }); k.close(); k.delete();
    } else { const sharp = (await import('sharp')).default; const px = await sharp(Buffer.from(im)).resize(8, 8).ensureAlpha().raw().toBuffer(); out = [0, 1, 2].map((c) => { let s = 0; for (let q = 0; q < 64; q++) s += lin(px[q * 4 + c] / 255); return s / 64; }); }
  } catch (e) { console.log('no mean', tex.getName(), String(e).slice(0, 80)); }
  memo.set(tex, out); return out;
}
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const data = JSON.parse(fs.readFileSync(P + '/data/campus.json')); const L = data.light; const groups = [...new Set([...Object.keys(L.maps), ...L.indoor])].sort((a, b) => b.length - a.length);
const surf = new Map(); { const d = await io.read(P + '/models/surfaces.glb'); for (const m of d.getRoot().listMaterials()) surf.set(m.getName().replace(/^S_/, ''), await mean(m.getBaseColorTexture())); }
const chunks = [], head = []; let at = 0; const put = (a) => { const b = Buffer.from(a.buffer, a.byteOffset, a.byteLength); chunks.push(b); const r = [at, a.length]; at += b.length; const pad = (4 - (at % 4)) % 4; if (pad) { chunks.push(Buffer.alloc(pad)); at += pad; } return r; };
const at16 = (m, x, y, z) => [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];
const leaf = /^LEAF/;
async function part(p, m, name, extra) {
  const pos = p.getAttribute('POSITION'), n = pos.getCount(), P3 = new Float32Array(n * 3), v = []; for (let i = 0; i < n; i++) { pos.getElement(i, v); P3.set(at16(m, ...v), i * 3); }
  const nn = p.getAttribute('NORMAL'), N3 = new Float32Array(n * 3); for (let i = 0; i < n; i++) { nn.getElement(i, v); const a = at16(m, ...v), b = at16(m, 0, 0, 0), q = [a[0] - b[0], a[1] - b[1], a[2] - b[2]], l = Math.hypot(...q) || 1; N3.set(q.map((x) => x / l), i * 3); }
  const mat = p.getMaterial(), mn = mat?.getName() ?? ''; const t0 = surf.get(mn) ?? (await mean(mat?.getBaseColorTexture())); const f = surf.has(mn) ? [1, 1, 1] : mat?.getBaseColorFactor() ?? [1, 1, 1];
  const c = p.getAttribute('COLOR_0'), col = new Uint8Array(n * 3); for (let i = 0; i < n; i++) { const q = c ? c.getElement(i, []) : [1, 1, 1]; for (let k = 0; k < 3; k++) col[i * 3 + k] = Math.round(255 * Math.sqrt(Math.min(1, q[k] * f[k] * t0[k]))); }
  const uv = p.getAttribute('TEXCOORD_1'), U = new Float32Array(n * 2); if (uv && !p.getAttribute('TEXCOORD_2')) for (let i = 0; i < n; i++) U.set(uv.getElement(i, []), i * 2);
  // What small parts know of the light at their corners: three colours and the sun, as room_light.mjs reads it.
  const second = p.getAttribute('TEXCOORD_2'), own = new Uint8Array(uv && second ? n * 4 : 0); for (let i = 0; i < own.length / 4; i++) own.set([...uv.getElement(i, []).slice(0, 2), ...second.getElement(i, []).slice(0, 2)].map((x) => Math.round(Math.min(1, Math.max(0, x)) * 255)), i * 4);
  head.push({ name, mat: mn, alpha: mat?.getAlphaMode(), emit: mat?.getEmissiveFactor(), pos: put(P3), nor: put(Int8Array.from(N3, (x) => Math.round(x * 127))), idx: put(new Uint32Array(p.getIndices().getArray())), col: put(col), uv: put(U), light: put(own), ...extra });
}
// University Hall lies deep under the campus, where the page puts it.
const at0 = data.models.find((m) => m.url === 'models/hall.glb')?.position ?? [0, 0, 0];
const placed = (f, m) => (f === 'hall' ? m.map((v, i) => (i > 11 && i < 15 ? v + at0[i - 12] : v)) : m);
for (const f of ['campus', 'gym', 'library', 'lokal', 'professional', 'school', 'unlad', 'hall', 'around']) {
  const d = await io.read(`${P}/models/${f}.glb`);
  for (const n of d.getRoot().listNodes()) { const m = n.getMesh(); if (!m) continue; let top = n; while (top.getParentNode()) top = top.getParentNode(); const name = n.getName() || top.getName();
    for (const p of m.listPrimitives()) { const g = f === 'around' ? null : groups.find((x) => name === x || name.startsWith(x + '_') || name.startsWith(x + '@')); const map = g && p.getAttribute('TEXCOORD_1') && !p.getAttribute('TEXCOORD_2') ? L.maps[g] ?? null : null; await part(p, placed(f, n.getWorldMatrix()), name, { file: f, group: g, map, small: !!p.getAttribute('TEXCOORD_2') }); } }
  console.log(f, head.length, (at / 1e6).toFixed(1));
}
const d = await io.read(P + '/models/props.glb'); const laid = d.getRoot().listNodes().find((n) => n.getName() === 'laid')?.getExtras() ?? {}; const inst = {};
const tops = new Map(); for (const n of d.getRoot().listNodes()) if (n.getName()) tops.set(n.getName(), n);
const settle = (row) => { const mv = (laid.settled ?? []).find(([x, z]) => Math.abs(x - row[0]) < 0.02 && Math.abs(z - row[2]) < 0.02); if (!mv) return row; const [x, y, z, yaw, s, a, b] = row; return [x + mv[2], y + mv[3], z + mv[4], yaw, s, mv[5] ?? a ?? 0, mv[6] ?? b ?? 0]; };
for (const [k, list] of [...Object.entries(data.instances).map(([k, l]) => [k, l.map(settle)]), ...Object.entries(laid.instances ?? {})]) {
  const node = tops.get(k); if (!node) { console.log('missing', k); continue; } const all = []; const inv = invert(node.getWorldMatrix());
  const walk = (n) => { if (n.getMesh()) all.push([n, n.getName()]); for (const c of n.listChildren()) walk(c); }; walk(node);
  const named = (n) => { let q = n; while (q && q !== node) { if (/^(far_|near_|close_)/.test(q.getName())) return q.getName(); q = q.getParentNode(); } return n.getName(); };
  let use = all.filter(([n]) => /^far_/.test(named(n))); if (!use.length) use = all.filter(([n]) => !/^(close_)/.test(named(n)));
  for (const [n] of use) for (const p of n.getMesh().listPrimitives()) await part(p, mul(inv, n.getWorldMatrix()), k, { file: 'props', prop: k });
  inst[k] = list.map((r) => r.slice(0, 7));
}
function mul(a, b) { const o = Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; }
function invert(m) { const a = [...Array(4)].map((_, r) => [...Array(4)].map((_, c) => m[c * 4 + r]).concat([0, 1, 2, 3].map((c) => +(c === r)))); for (let i = 0; i < 4; i++) { let p = i; for (let r = i; r < 4; r++) if (Math.abs(a[r][i]) > Math.abs(a[p][i])) p = r; [a[i], a[p]] = [a[p], a[i]]; const q = a[i][i]; a[i] = a[i].map((v) => v / q); for (let r = 0; r < 4; r++) if (r !== i) { const w = a[r][i]; a[r] = a[r].map((v, c) => v - w * a[i][c]); } } const o = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o.push(a[r][4 + c]); return o; }
fs.writeFileSync(OUT + '/head.json', JSON.stringify({ parts: head, inst, light: L })); fs.writeFileSync(OUT + '/data.bin.gz', zlib.gzipSync(Buffer.concat(chunks), { level: 6 }));
console.log(head.length, 'parts', at, 'bytes', fs.statSync(OUT + '/data.bin.gz').size, 'maps', [...new Set(head.map((h) => h.map))].join());
