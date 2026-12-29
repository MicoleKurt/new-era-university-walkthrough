import { BufferAttribute, type Mesh, type Object3D, Vector3 } from 'three';
import { isMesh, materialsOf } from './scene-utils';

/*
 * Tells every point of a pane how far it is from the edges of its window and of its own pane. From that the shader in
 * surface-detail.ts works out the room behind the window, its curtains, and the dirt along the frame. Worked out while a model
 * loads, so the files stay as they are.
 */

/** Lengths up to this many metres fit in the attributes. */
export const WINDOW_REACH = 32;
/** Bars between the panes of one window are narrower than this, piers between two windows are wider. */
const BAR = 0.17;
/** Longer bands of glass belong to several rooms, one beside or above the other. */
const ROOM_WIDTH = 7.5;
const ROOM_HEIGHT = 3.3;

export interface Rect {
  u0: number;
  u1: number;
  v0: number;
  v1: number;
}

interface Pane extends Rect {
  mesh: Mesh;
  points: number[];
  /** Panes with the same key lie in one plane and look the same way. */
  plane: string;
}

const PANES = /^(GLASS_|pane)/;

/** Joins rectangles that are at most `gap` apart. Returns the number of the group of each. */
export function joinRects(rects: Rect[], gap = BAR): number[] {
  const parent = rects.map((_, i) => i);
  const find = (i: number): number => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]];
    return i;
  };
  const order = rects.map((_, i) => i).sort((a, b) => rects[a].u0 - rects[b].u0);
  let open: number[] = [];
  for (const i of order) {
    const r = rects[i];
    open = open.filter((k) => rects[k].u1 + gap >= r.u0);
    for (const k of open) if (rects[k].v0 - gap <= r.v1 && r.v0 - gap <= rects[k].v1) parent[find(k)] = find(i);
    open.push(i);
  }
  return rects.map((_, i) => find(i));
}

/** The part of `whole` that belongs to the room behind `part`. */
export function roomOf(whole: Rect, part: Rect): Rect {
  const cut = (a: number, b: number, middle: number, most: number): [number, number] => {
    const n = Math.max(1, Math.round((b - a) / most));
    const size = (b - a) / n;
    const k = Math.min(n - 1, Math.max(0, Math.floor((middle - a) / size)));
    return [a + k * size, a + (k + 1) * size];
  };
  const [u0, u1] = whole.u1 - whole.u0 > ROOM_WIDTH * 1.3 ? cut(whole.u0, whole.u1, (part.u0 + part.u1) / 2, ROOM_WIDTH) : [whole.u0, whole.u1];
  const [v0, v1] = whole.v1 - whole.v0 > ROOM_HEIGHT * 1.4 ? cut(whole.v0, whole.v1, (part.v0 + part.v1) / 2, ROOM_HEIGHT) : [whole.v0, whole.v1];
  // A sheet that runs past the cut keeps its room as far as it goes.
  return { u0: Math.min(u0, part.u0), u1: Math.max(u1, part.u1), v0: Math.min(v0, part.v0), v1: Math.max(v1, part.v1) };
}

const store = (metres: number): number => Math.round((Math.min(WINDOW_REACH, Math.max(0, metres)) / WINDOW_REACH) * 65535);

/** Gives all panes below `root` the attributes aWindow and aPane: left, right, bottom, top. */
export function markWindows(root: Object3D): void {
  root.updateMatrixWorld(true);
  const planes = new Map<string, Pane[]>();
  const places = new Map<Mesh, Float32Array>();
  root.traverse((o) => {
    if (!isMesh(o) || !o.geometry.index || !materialsOf(o).some((m) => PANES.test(m.name))) return;
    for (const pane of panesOf(o, places)) {
      const same = planes.get(pane.plane);
      if (same) same.push(pane);
      else planes.set(pane.plane, [pane]);
    }
    const { count } = o.geometry.getAttribute('position');
    for (const name of ['aWindow', 'aPane']) o.geometry.setAttribute(name, new BufferAttribute(new Uint16Array(count * 4), 4, true));
  });
  for (const panes of planes.values()) {
    const groups = joinRects(panes);
    const wholes = new Map<number, Rect>();
    panes.forEach((p, i) => {
      const w = wholes.get(groups[i]);
      if (!w) wholes.set(groups[i], { u0: p.u0, u1: p.u1, v0: p.v0, v1: p.v1 });
      else Object.assign(w, { u0: Math.min(w.u0, p.u0), u1: Math.max(w.u1, p.u1), v0: Math.min(w.v0, p.v0), v1: Math.max(w.v1, p.v1) });
    });
    panes.forEach((p, i) => {
      const at = places.get(p.mesh) as Float32Array;
      for (const [name, r] of [['aWindow', roomOf(wholes.get(groups[i]) as Rect, p)], ['aPane', p]] as const) {
        const { array } = p.mesh.geometry.getAttribute(name) as BufferAttribute;
        for (const k of p.points) [at[k * 2] - r.u0, r.u1 - at[k * 2], at[k * 2 + 1] - r.v0, r.v1 - at[k * 2 + 1]].forEach((v, c) => (array[k * 4 + c] = store(v)));
      }
    });
  }
}

/** Connected faces make one pane. Level ones, such as table tops, are left out. */
function panesOf(mesh: Mesh, places: Map<Mesh, Float32Array>): Pane[] {
  const { geometry, matrixWorld } = mesh;
  const [position, index] = [geometry.getAttribute('position'), geometry.index!];
  const parent = Uint32Array.from({ length: position.count }, (_, i) => i);
  const find = (i: number): number => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]];
    return i;
  };
  for (let i = 0; i < index.count; i += 3) {
    parent[find(index.getX(i + 1))] = find(index.getX(i));
    parent[find(index.getX(i + 2))] = find(index.getX(i));
  }
  const points = new Map<number, number[]>();
  const facing = new Map<number, Vector3>();
  const [a, b, c] = [new Vector3(), new Vector3(), new Vector3()];
  const place = (v: Vector3, i: number): Vector3 => v.fromBufferAttribute(position, i).applyMatrix4(matrixWorld);
  for (let i = 0; i < index.count; i += 3) {
    const [p, q, r] = [0, 1, 2].map((k) => index.getX(i + k));
    place(a, p);
    const n = place(b, q).sub(a).cross(place(c, r).sub(a));
    const group = find(p);
    const sum = facing.get(group);
    if (sum) sum.add(n);
    else facing.set(group, n.clone());
  }
  for (let i = 0; i < position.count; i++) {
    const group = find(i);
    const list = points.get(group);
    if (list) list.push(i);
    else points.set(group, [i]);
  }
  const at = new Float32Array(position.count * 2);
  places.set(mesh, at);
  const out: Pane[] = [];
  for (const [group, list] of points) {
    const n = facing.get(group)?.normalize();
    if (!n || Math.abs(n.y) > 0.6) continue;
    const flat = Math.hypot(n.x, n.z);
    if (flat < 0.1) continue;
    // The same axis as in the shader.
    const [x, z] = [-n.z / flat, n.x / flat];
    const r: Rect = { u0: Infinity, u1: -Infinity, v0: Infinity, v1: -Infinity };
    for (const i of list) {
      place(a, i);
      const u = a.x * x + a.z * z;
      at[i * 2] = u;
      at[i * 2 + 1] = a.y;
      Object.assign(r, { u0: Math.min(r.u0, u), u1: Math.max(r.u1, u), v0: Math.min(r.v0, a.y), v1: Math.max(r.v1, a.y) });
    }
    place(a, list[0]);
    out.push({ ...r, mesh, points: list, plane: `${Math.round(Math.atan2(n.x, n.z) * 28)}|${Math.round((a.x * n.x + a.z * n.z) / flat / 0.12)}` });
  }
  return out;
}
