import { type BufferAttribute, type BufferGeometry, type InterleavedBufferAttribute, Vector3 } from 'three';

/*
 * The lids of a head as they really are: where the ball lies, where the rims of both lids run, and how a place on the upper lid has to go
 * so that the eye shuts cleanly from corner to corner. Measured once for each head when it is first seen.
 */

type Attribute = BufferAttribute | InterleavedBufferAttribute;

/** Where the edge of the upper lid lies above the middle of the eye in radii of the ball, if nobody measured it. */
export const LID = 0.15;
/** What `_face_a` counts, in metres. */
const WAY = 0.02;

export interface Ball {
  centre: Vector3;
  radius: number;
}

/** A place where the skin ends before the eye. */
export interface Rim {
  at: Vector3;
  /** How the place moves when the lid shuts, up and forward, as in _face_a. */
  way: [number, number];
  /** Away from the middle of the ball. */
  out: Vector3;
  /** Where it is in the picture. */
  spot: [number, number];
}

const onBall = (uv: Attribute, i: number): boolean => Math.hypot(uv.getX(i) - 0.2647, uv.getY(i) - 0.9307) < 0.0605;

/** The ball on the person's left (1) or right (-1). Only its front half shows in the height and the width. */
export function ballOf(geometry: BufferGeometry, side: number): Ball | null {
  const { position, uv } = geometry.attributes as Record<string, Attribute>;
  if (!position || !uv) return null;
  const low = new Vector3(Infinity, Infinity, Infinity);
  const high = new Vector3(-Infinity, -Infinity, -Infinity);
  const p = new Vector3();
  for (let i = 0; i < position.count; i++) {
    if (!onBall(uv, i)) continue;
    p.fromBufferAttribute(position, i);
    if (p.x * side < 0.01 || p.z < 0.08) continue;
    low.min(p);
    high.max(p);
  }
  const radius = (high.y - low.y) / 2;
  if (!(radius > 0.01 && radius < 0.022)) return null;
  return { radius, centre: new Vector3((low.x + high.x) / 2, (low.y + high.y) / 2, high.z - radius) };
}

/** Finds the rims by cutting the skin along upright lines through an eye, `x` radii beside its middle. */
export function rimsOf(geometry: BufferGeometry, { centre, radius }: Ball, open: number): (x: number, upper: boolean) => Rim | null {
  const { position, uv, _face_a: way } = geometry.attributes as Record<string, Attribute>;
  const index = geometry.index;
  const near: number[] = [];
  const p = new Vector3();
  for (let t = 0; index && t < index.count; t += 3) {
    const corners = [index.getX(t), index.getX(t + 1), index.getX(t + 2)];
    if (corners.every((i) => !onBall(uv, i) && p.fromBufferAttribute(position, i).distanceTo(centre) < radius * 1.7 && p.z > centre.z + radius * 0.15)) near.push(...corners);
  }
  return (x, upper) => {
    let best: Rim | null = null;
    let least = Infinity;
    for (let t = 0; t < near.length; t += 3) {
      for (let e = 0; e < 3; e++) {
        const [i, j] = [near[t + e], near[t + ((e + 1) % 3)]];
        const [a, b] = [position.getX(i) - centre.x - x * radius, position.getX(j) - centre.x - x * radius];
        if (a * b > 0 || a === b) continue;
        const k = a / (a - b);
        const mix = (from: number, to: number): number => from + (to - from) * k;
        const at = new Vector3(centre.x + x * radius, mix(position.getY(i), position.getY(j)), mix(position.getZ(i), position.getZ(j)));
        const out = at.clone().sub(centre).divideScalar(radius);
        const middle = -0.085 - 0.06 * x * x;
        const up = (out.y - middle) * (upper ? 1 : -1);
        const far = out.length();
        // The outer edge of the rim: as near to the gap and as far out as can be.
        const cost = up - 1.1 * far;
        // Not the fold above it.
        const spot: [number, number] = [mix(uv.getX(i), uv.getX(j)), mix(uv.getY(i), uv.getY(j))];
        const beside = Math.abs(spot[0] - 0.5) - 0.067;
        // Nor the cheek below the lower one.
        if (!upper && spot[1] > 0.2962 - (beside > 0 ? 5 : 18) * beside * beside) continue;
        if ((upper && out.y > open - 0.42 * x * x + 0.10) || up < 0.01 || far < 1.0 || far > 1.3 || cost >= least) continue;
        least = cost;
        best = { at, way: [mix(way.getX(i), way.getX(j)), mix(way.getY(i), way.getY(j))], out: out.normalize(), spot };
      }
    }
    return best;
  };
}

/** How high the edge of the upper lid lies: looks onto the ball from the front and goes up until skin covers it. */
function heightOf(geometry: BufferGeometry, { centre, radius }: Ball): number {
  const { position, uv } = geometry.attributes as Record<string, Attribute>;
  const index = geometry.index;
  let edge = Infinity;
  for (let t = 0; index && t < index.count; t += 3) {
    const [a, b, c] = [index.getX(t), index.getX(t + 1), index.getX(t + 2)];
    if (onBall(uv, a) || onBall(uv, b) || onBall(uv, c) || Math.min(position.getZ(a), position.getZ(b), position.getZ(c)) < centre.z) continue;
    // Where the upright line through the middle of the eye cuts the sides of this triangle.
    for (const [i, j] of [[a, b], [b, c], [c, a]]) {
      const [from, to] = [position.getX(i) - centre.x, position.getX(j) - centre.x];
      if (from * to > 0 || from === to) continue;
      const k = from / (from - to);
      const up = (position.getY(i) + (position.getY(j) - position.getY(i)) * k - centre.y) / radius;
      const out = position.getZ(i) + (position.getZ(j) - position.getZ(i)) * k;
      if (up > -0.12 && up < edge && out > centre.z + radius * 0.75) edge = up;
    }
  }
  return edge < 0.4 ? edge : LID;
}

/** A line over the eye from corner to corner: how far beside the middle of the face in the picture, how low in it, and where on the head. */
interface Line {
  beside: number;
  low: number;
  at: Vector3;
}
/** What lies on such a line at `where`, measured by `of`. Beyond its ends, the end. */
function along(line: Line[], of: (p: Line) => number, where: number, into: Vector3): number {
  const n = line.findIndex((p) => of(p) > where);
  const [a, b] = n < 0 ? [line[line.length - 1], line[line.length - 1]] : n === 0 ? [line[0], line[0]] : [line[n - 1], line[n]];
  const k = a === b ? 0 : (where - of(a)) / (of(b) - of(a));
  into.lerpVectors(a.at, b.at, k);
  return a.low + (b.low - a.low) * k;
}
const beside = (p: Line): number => p.beside;
const across = (p: Line): number => Math.abs(p.at.x);

/**
 * As the heads come, fold and edge of a lid go the same way, so that a strip one millimetre high is pulled over the whole eye, and some
 * lids stop short of the corners. Here the skin unrolls from the fold, and the edge ends on the rim of the lower lid everywhere. What the
 * mouth does means nothing up here, so the third number of these places tells the shader half of where on the lid they are: 0 in the
 * fold, 1 at the edge, more behind it, less above the fold.
 */
function mend(geometry: BufferGeometry, side: number, ball: Ball, open: number): void {
  const { position, uv, _face_a: way } = geometry.attributes as Record<string, Attribute>;
  const { centre, radius } = ball;
  const find = rimsOf(geometry, ball, open);
  const low: Line[] = [];
  const edge: Line[] = [];
  const line = (rim: Rim | null, to: Line[]): void => void (rim && to.push({ beside: Math.abs(rim.spot[0] - 0.5), low: rim.spot[1], at: rim.at }));
  for (let x = -0.72; x <= 0.84; x += 0.04) {
    line(find(x * side, false), low);
    line(find(x * side, true), edge);
  }
  const lid: number[] = [];
  const above: number[] = [];
  let fold: Line[] = [];
  const p = new Vector3();
  for (let i = 0; i < position.count; i++) {
    const [u, v, moves] = [Math.abs(uv.getX(i) - 0.5), uv.getY(i), way.getX(i)];
    if (v < 0.250 || v > 0.30 || Math.abs(u - 0.067) > 0.045 || position.getX(i) * side < 0.005) continue;
    if (moves > -0.004) {
      if (moves === 0 && v < 0.2848) above.push(i);
      continue;
    }
    lid.push(i);
    p.fromBufferAttribute(position, i);
    if (moves < -0.11 || p.distanceTo(centre) < radius * 1.05) continue;
    // Places that hardly move are in the fold or in the corners.
    if (v < 0.278) fold.push({ beside: u, low: v, at: p.clone() });
    else edge.push({ beside: u, low: v, at: p.clone() });
  }
  if (low.length < 12 || edge.length < 12 || fold.length < 3) return;
  // Near the corners the cut meets the far side of the edge. The near side lies here on all heads, or a little higher.
  for (const q of edge) q.low = Math.min(q.low, 0.2722 + (q.beside > 0.067 ? 19 : 17) * (q.beside - 0.067) ** 2);
  for (const row of [low, edge, fold]) row.sort((a, b) => a.beside - b.beside);
  fold = fold.filter((f, n) => !n || n === fold.length - 1 || f.low < along([fold[n - 1], fold[n + 1]], beside, f.beside, p) + 0.0015);
  low.sort((a, b) => across(a) - across(b));
  // The rim of the lower lid has few corners, and the upper one has others. Both meet on a smooth line.
  const even = low.map((_, n) => {
    const around = low.slice(Math.max(0, n - 5), n + 6);
    const at = new Vector3();
    let all = 0;
    for (const q of around) {
      const share = 1 - Math.abs(across(q) - across(low[n])) / (radius * 0.26);
      if (share <= 0) continue;
      at.addScaledVector(q.at, share);
      all += share;
    }
    return { ...low[n], at: at.divideScalar(all).setX(low[n].at.x) };
  });
  const [k, l, e] = [new Vector3(), new Vector3(), new Vector3()];
  for (const i of lid) {
    p.fromBufferAttribute(position, i);
    const u = Math.abs(uv.getX(i) - 0.5);
    const [top, end] = [along(fold, beside, u, k), along(edge, beside, u, e)];
    let t = (uv.getY(i) - top) / Math.max(0.002, end - top);
    // No head has anything between the middle of a lid and its edge.
    if (t > 0.62) t = Math.max(1, t);
    // What lies deeper belongs to the socket and stays as it is.
    if (p.z > centre.z + radius * 0.35 && t > 0.05) {
      along(fold, across, Math.abs(p.x), k);
      along(even, across, Math.abs(p.x), l);
      l.y -= radius * 0.012;
      const s = Math.min(1, t);
      const y = k.y + (l.y - k.y) * s;
      const far = k.distanceTo(centre) * (1 - s) + (l.distanceTo(centre) + radius * 0.045) * s;
      // The edge is a little thick. What lies behind it stays behind.
      const z = centre.z + Math.sqrt(Math.max(0, far * far - (y - centre.y) ** 2 - (p.x - centre.x) ** 2)) + (t > 1.08 ? Math.min(0, p.z - e.z) : 0);
      // Beside the corners nothing moves that did not before.
      const inside = Math.max(0, 1 - Math.max(0, across(low[0]) - Math.abs(p.x), Math.abs(p.x) - across(low[low.length - 1])) / (radius * 0.12));
      way.setX(i, Math.max(-1, Math.min(-0.002, way.getX(i) * (1 - inside) + ((y - p.y) / WAY) * inside)));
      way.setY(i, Math.max(-1, Math.min(1, way.getY(i) * (1 - inside) + ((z - p.z) / WAY) * inside)));
    }
    way.setZ(i, Math.max(0.001, Math.min(0.9, t / 2)));
  }
  // The skin above the fold does not move, but it has to know that it belongs to the lid.
  for (const i of above) {
    const u = Math.abs(uv.getX(i) - 0.5);
    const top = along(fold, beside, u, k);
    const t = (uv.getY(i) - top) / Math.max(0.004, along(edge, beside, u, e) - top);
    way.setX(i, -0.0001);
    // Beside the corners: plain skin, without the lashes.
    way.setZ(i, t > -0.02 ? 0.15 : Math.max(-0.5, t / 2));
  }
  way.needsUpdate = true;
}

/** Measures how far a head has its eyes open, and mends its lids. Once for each head. */
export function lidOf(geometry: BufferGeometry): number {
  const known = geometry.userData.lid as number | undefined;
  if (known !== undefined) return known;
  const balls = [1, -1].map((side) => ballOf(geometry, side));
  const lid = balls[0] && geometry.index ? heightOf(geometry, balls[0]) : LID;
  if (geometry.index && '_face_a' in geometry.attributes) balls.forEach((ball, n) => ball && mend(geometry, n ? -1 : 1, ball, lid));
  geometry.userData.lid = lid;
  return lid;
}
