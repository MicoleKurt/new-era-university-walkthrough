import { type BufferGeometry, BufferAttribute, BufferGeometry as Geometry } from 'three';

const MIN_PARTS = 24;

/**
 * A lighter copy of a foliage mesh for use at a distance. It keeps about `keep` of the leaf cards
 * and enlarges them so the crown covers the same area. Returns null when the mesh is not made of
 * many separate cards. Other vertex attributes are shared with the original.
 */
export function thinFoliage(source: BufferGeometry, keep: number): BufferGeometry | null {
  const index = source.getIndex();
  const position = source.getAttribute('position');
  if (!index || !position) return null;

  const parent = new Uint32Array(position.count).map((_, i) => i);
  const find = (v: number): number => {
    while (parent[v] !== v) {
      parent[v] = parent[parent[v]];
      v = parent[v];
    }
    return v;
  };
  for (let i = 0; i < index.count; i += 3) {
    const a = find(index.getX(i));
    parent[find(index.getX(i + 1))] = a;
    parent[find(index.getX(i + 2))] = a;
  }

  const parts = new Map<number, number[]>();
  for (let i = 0; i < index.count; i += 3) {
    const root = find(index.getX(i));
    const triangles = parts.get(root);
    if (triangles) triangles.push(i);
    else parts.set(root, [i]);
  }
  if (parts.size < MIN_PARTS) return null;

  const xyz = new Float32Array(position.count * 3);
  for (let v = 0; v < position.count; v++) xyz.set([position.getX(v), position.getY(v), position.getZ(v)], v * 3);
  const grow = 1 / Math.sqrt(keep);
  const kept: number[] = [];
  let share = 0;
  for (const triangles of parts.values()) {
    // Spreads the kept cards evenly through the list, which also spreads them over the crown.
    share += keep;
    if (share < 1) continue;
    share -= 1;
    const vertices = new Set<number>();
    for (const t of triangles) for (let k = 0; k < 3; k++) vertices.add(index.getX(t + k));
    const center = [0, 0, 0];
    for (const v of vertices) for (let k = 0; k < 3; k++) center[k] += xyz[v * 3 + k] / vertices.size;
    for (const v of vertices) for (let k = 0; k < 3; k++) xyz[v * 3 + k] = center[k] + (xyz[v * 3 + k] - center[k]) * grow;
    for (const t of triangles) kept.push(index.getX(t), index.getX(t + 1), index.getX(t + 2));
  }

  const out = new Geometry();
  for (const [name, attribute] of Object.entries(source.attributes)) if (name !== 'position') out.setAttribute(name, attribute);
  out.setAttribute('position', new BufferAttribute(xyz, 3));
  out.setIndex(kept);
  return out;
}
