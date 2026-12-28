import { addPoints, readAccessor } from './glb.mjs';

/**
 * Small parts carry their traced light in two spare texture coordinates of two decimal numbers each. The page reads four numbers from 0
 * to 1, as fine as those of the light maps, so four bytes do. This makes them one attribute, _LIGHT: a quarter of the memory.
 */
export function shrinkLight(model) {
  const jobs = new Map();
  for (const { primitives } of model.json.meshes ?? []) {
    for (const p of primitives) {
      const { TEXCOORD_1: a, TEXCOORD_2: b } = p.attributes;
      if (a === undefined || b === undefined) continue;
      const key = `${a}|${b}`;
      if (!jobs.has(key)) jobs.set(key, { a, b, users: [] });
      jobs.get(key).users.push(p);
    }
  }
  if (jobs.size === 0) return;
  const list = [...jobs.values()];
  const lists = list.map(({ a, b }) => {
    const [first, second] = [readAccessor(model, a), readAccessor(model, b)];
    const out = Buffer.alloc(first.length * 2);
    const byte = (v) => Math.round(Math.min(1, Math.max(0, v)) * 255);
    for (let i = 0; i < first.length; i += 2) [first[i], first[i + 1], second[i], second[i + 1]].forEach((v, k) => (out[i * 2 + k] = byte(v)));
    return out;
  });
  addPoints(model, lists, 4, { type: 'VEC4', componentType: 5121, normalized: true }).forEach((accessor, i) => {
    for (const { attributes } of list[i].users) {
      delete attributes.TEXCOORD_1;
      delete attributes.TEXCOORD_2;
      attributes._LIGHT = accessor;
    }
  });
}
