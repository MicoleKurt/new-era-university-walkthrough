import { prune, readAccessor } from './glb.mjs';

const copyOf = (model) => ({ json: structuredClone(model.json), views: [...model.views] });
/** The variant of a material that GLTFLoader makes for a shape. */
const variant = (json, p) => `${json.materials?.[p.material]?.name}|${p.attributes.COLOR_0 !== undefined}|${p.attributes.NORMAL === undefined}|${p.attributes.TANGENT !== undefined}`;

/** Leaves only a name of every material, for shapes that find theirs in another file. */
function nameOnly(json) {
  json.materials = json.materials?.map(({ name }) => ({ name }));
  delete json.textures;
  delete json.images;
  delete json.samplers;
}

/**
 * The finest version of each thing in props.glb, which shows only from right beside it, goes to a file of its own.
 * Its shapes use materials of the first file. One whose material the first file does not have stays there.
 */
export function splitClose(model) {
  const { json } = model;
  const has = new Set();
  const close = [];
  const visit = (n, fine) => {
    const node = json.nodes[n];
    const is = fine || /^close_/.test(node.name ?? '');
    if (node.mesh !== undefined && !is) for (const p of json.meshes[node.mesh].primitives) has.add(variant(json, p));
    if (is) close.push(n);
    node.children?.forEach((c) => visit(c, is));
  };
  json.scenes[0].nodes.forEach((n) => visit(n, false));
  const moves = new Set(close.filter((n) => json.nodes[n].mesh !== undefined && json.meshes[json.nodes[n].mesh].primitives.every((p) => has.has(variant(json, p)))));
  if (moves.size === 0) return null;
  const rest = copyOf(model);
  const fine = new Set(close);
  /** Keeps nodes for which `wanted` holds, and those above them. */
  const cut = (part, wanted) => {
    const filter = (n) => {
      const node = part.nodes[n];
      node.children = node.children?.filter(filter);
      if (!node.children?.length) delete node.children;
      return wanted(n) || node.children !== undefined;
    };
    part.scenes[0].nodes = part.scenes[0].nodes.filter(filter);
  };
  cut(json, (n) => !moves.has(n) && (!fine.has(n) || json.nodes[n].mesh !== undefined));
  cut(rest.json, (n) => moves.has(n));
  for (const n of rest.json.nodes) delete n.extras;
  // What still hangs above a finest part is there for its place alone.
  rest.json.nodes.forEach((node, n) => !moves.has(n) && delete node.mesh);
  nameOnly(rest.json);
  delete rest.json.animations;
  prune(model);
  return prune(rest);
}

/**
 * Shared materials that no shape of the first files asks for go to a file of their own, except those whose pictures the first file
 * needs anyway. `wanted`: names of materials in the first files.
 */
export function splitSurfaces(model, wanted) {
  const { json } = model;
  const pictures = (m) => {
    const out = [];
    const find = (o) => {
      for (const [key, value] of Object.entries(o)) {
        if (value === null || typeof value !== 'object') continue;
        if (/texture$/i.test(key) && value.index !== undefined) out.push(value.index);
        find(value);
      }
    };
    find(m);
    return out;
  };
  const first = new Set(json.materials.flatMap((m, i) => (wanted.has((m.name ?? '').replace(/^S_/, '')) ? [i] : [])));
  for (let grown = true; grown; ) {
    grown = false;
    const there = new Set([...first].flatMap((i) => pictures(json.materials[i])));
    json.materials.forEach((m, i) => {
      if (first.has(i) || !pictures(m).some((t) => there.has(t))) return;
      first.add(i);
      grown = true;
    });
  }
  if (first.size === 0 || first.size === json.materials.length) return null;
  const rest = copyOf(model);
  for (const [part, take] of [[json, (i) => first.has(i)], [rest.json, (i) => !first.has(i)]]) {
    const filter = (n) => {
      const node = part.nodes[n];
      node.children = node.children?.filter(filter);
      if (!node.children?.length) delete node.children;
      return node.children !== undefined || (node.mesh !== undefined && part.meshes[node.mesh].primitives.every((p) => take(p.material)));
    };
    part.scenes[0].nodes = part.scenes[0].nodes.filter(filter);
  }
  prune(model);
  return prune(rest);
}

/** What of the city stands higher than this over the ground, seen from the start, shows above the trees of the campus. In degrees. */
const TALL = 3;

/**
 * Takes out of the city around the campus what shows above the trees, so that it can come first and no visitor sees a bare horizon.
 * The rest finds the materials that both need in the first file. Small parts of houses, whose groups end in _d, are not seen from the campus.
 */
export function splitTall(model, [x, y, z]) {
  const { json, views } = model;
  const tall = new Set(json.scenes[0].nodes.filter((n) => {
    if (/_d(_|@|$)/.test(json.nodes[n].name ?? '')) return false;
    const { min, max } = boundsOf({ json: { ...json, scenes: [{ nodes: [n] }] }, views });
    // Lawns and roads go up and down with the land, but nothing of them stands.
    if (max[0] - min[0] > 0 && names(json, n).every((name) => /^(lawn|soil|road|grass)/.test(name))) return false;
    const away = Math.hypot((min[0] + max[0]) / 2 - x, (min[2] + max[2]) / 2 - z);
    return Math.atan2(max[1] - y, Math.max(away, 30)) * (180 / Math.PI) > TALL;
  }));
  if (tall.size === 0 || tall.size === json.scenes[0].nodes.length) return null;
  const first = copyOf(model);
  first.json.scenes[0].nodes = first.json.scenes[0].nodes.filter((n) => tall.has(n));
  json.scenes[0].nodes = json.scenes[0].nodes.filter((n) => !tall.has(n));
  const known = new Set(first.json.scenes[0].nodes.flatMap((n) => names(json, n)));
  json.materials = json.materials.map((m) => (known.has(m.name) ? { name: m.name } : m));
  prune(model);
  return prune(first);
}

/** The materials that a node and everything below it show. */
function names(json, n) {
  const { mesh, children = [] } = json.nodes[n];
  return [...(mesh === undefined ? [] : json.meshes[mesh].primitives.map((p) => json.materials[p.material]?.name ?? '')), ...children.flatMap((c) => names(json, c))];
}

/** Moves the collision shapes of a room to a file of their own, because they have to be there before the visitor walks. */
export function splitWalls(model) {
  const { json } = model;
  const walls = copyOf(model);
  const solid = (n) => /^COL_/.test(json.nodes[n].name ?? '');
  const has = (n) => solid(n) || (json.nodes[n].children?.some(has) ?? false);
  const roots = json.scenes[0].nodes;
  if (!roots.some(has)) return null;
  const filter = (part, keep) => (n) => {
    const node = part.nodes[n];
    if (solidNames.has(n)) return keep;
    const before = node.children;
    node.children = before?.filter(filter(part, keep));
    if (!node.children?.length) delete node.children;
    if (keep) delete node.mesh;
    return !keep || node.children !== undefined;
  };
  const solidNames = new Set(json.nodes.flatMap((_, n) => (solid(n) ? [n] : [])));
  json.scenes[0].nodes = roots.filter(filter(json, false));
  walls.json.scenes[0].nodes = roots.filter(filter(walls.json, true));
  delete walls.json.animations;
  prune(model);
  return prune(walls);
}

/** Collision shapes need only their places. */
export function placesOnly(model) {
  const { json } = model;
  const visit = (n, solid) => {
    const node = json.nodes[n];
    const is = solid || /^COL_/.test(node.name ?? '');
    if (is && node.mesh !== undefined) for (const p of json.meshes[node.mesh].primitives) p.attributes = { POSITION: p.attributes.POSITION };
    node.children?.forEach((c) => visit(c, is));
  };
  json.scenes[0].nodes.forEach((n) => visit(n, false));
}

const multiply = (a, b) => Array.from({ length: 16 }, (_, i) => [0, 1, 2, 3].reduce((s, k) => s + a[k * 4 + (i % 4)] * b[Math.floor(i / 4) * 4 + k], 0));
function matrixOf({ matrix, translation: [p, q, r] = [0, 0, 0], rotation: [x, y, z, w] = [0, 0, 0, 1], scale: [a, b, c] = [1, 1, 1] }) {
  return matrix ?? [
    (1 - 2 * (y * y + z * z)) * a, 2 * (x * y + z * w) * a, 2 * (x * z - y * w) * a, 0, 2 * (x * y - z * w) * b, (1 - 2 * (x * x + z * z)) * b, 2 * (y * z + x * w) * b, 0,
    2 * (x * z + y * w) * c, 2 * (y * z - x * w) * c, (1 - 2 * (x * x + y * y)) * c, 0, p, q, r, 1,
  ];
}

/** The matrices of the copies that a node stands for. */
function copiesOf(model, node) {
  const { TRANSLATION, ROTATION, SCALE } = node.extensions?.EXT_mesh_gpu_instancing?.attributes ?? {};
  const count = model.json.accessors[TRANSLATION ?? ROTATION ?? SCALE]?.count;
  if (count === undefined) return [matrixOf({})];
  const [t, r, s] = [TRANSLATION, ROTATION, SCALE].map((a) => a !== undefined && readAccessor(model, a));
  const row = (list, width, i) => (list ? list.subarray(i * width, (i + 1) * width) : undefined);
  return Array.from({ length: count }, (_, i) => matrixOf({ translation: row(t, 3, i), rotation: row(r, 4, i), scale: row(s, 3, i) }));
}

/** The box around everything in a model. */
export function boundsOf(model) {
  const { json } = model;
  const box = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] };
  const visit = (n, above) => {
    const node = json.nodes[n];
    const m = multiply(above, matrixOf(node));
    for (const p of node.mesh === undefined ? [] : json.meshes[node.mesh].primitives) {
      const { min, max, normalized, componentType } = json.accessors[p.attributes.POSITION];
      const top = normalized ? { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[componentType] : 1;
      for (const copy of copiesOf(model, node)) for (let corner = 0; corner < 8; corner++) {
        const put = multiply(m, copy);
        const v = [0, 1, 2].map((k) => (corner & (1 << k) ? max[k] : min[k]) / top);
        for (let k = 0; k < 3; k++) {
          const at = put[k] * v[0] + put[4 + k] * v[1] + put[8 + k] * v[2] + put[12 + k];
          box.min[k] = Math.min(box.min[k], at);
          box.max[k] = Math.max(box.max[k], at);
        }
      }
    }
    node.children?.forEach((c) => visit(c, m));
  };
  json.scenes[0].nodes.forEach((n) => visit(n, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]));
  return box;
}
