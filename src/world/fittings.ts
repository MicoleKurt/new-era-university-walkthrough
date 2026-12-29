import { BufferGeometry, DynamicDrawUsage, Float32BufferAttribute, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshStandardMaterial, Quaternion, Vector3 } from 'three';

/*
 * Small things that are seen only from a few steps away: the casing and louvres of air conditioners, knobs, hinges and the gaps round doors, switches with
 * their pipes. The shapes are made here, so only their places are downloaded (data/fittings.json). They lie over the plain shapes in the models, which
 * stand alone in the distance.
 */

type Point = [number, number, number];

/** Places as they are in the file: x, y, z and the turn, then the sizes, then light and colour from 0 to 255. */
export interface FittingPlaces {
  /** ... width, height, depth, light (4), colour (3), 1 for those of the school. */
  ac: number[][];
  /** ... width, height, side of the knob, light (4), 1 where the knob is missing in the model. */
  door: number[][];
  /** ... length, light (4), colour of the wall (3). */
  pipe: number[][];
}

/** Collects faces. Shades are factors for the colour of the copy: 1 is its paint, below 0.1 is a dark gap. */
export class Shape {
  private readonly position: number[] = [];
  private readonly normal: number[] = [];
  private readonly color: number[] = [];
  private readonly uv: number[] = [];
  private readonly index: number[] = [];

  get triangles(): number {
    return this.index.length / 3;
  }

  /** Corners run anticlockwise as seen from outside. */
  quad(corners: [Point, Point, Point, Point], shade: number, normals?: Point[]): this {
    const [a, b, , d] = corners.map((p) => new Vector3(...p));
    const flat = b.clone().sub(a).cross(d.clone().sub(a)).normalize().toArray() as Point;
    const start = this.position.length / 3;
    corners.forEach((p, i) => {
      const n = normals?.[i] ?? flat;
      this.position.push(...p);
      this.normal.push(...n);
      this.color.push(shade, shade, shade);
      const [x, y, z] = [Math.abs(flat[0]), Math.abs(flat[1]), Math.abs(flat[2])];
      this.uv.push((x > y && x > z ? p[2] : p[0]) / 2, (y > x && y > z ? p[2] : p[1]) / 2);
    });
    this.index.push(start, start + 1, start + 2, start, start + 2, start + 3);
    return this;
  }

  /** A box whose edges are cut off, so that they catch the light. `skip`: sides that nobody sees, such as '-z'. */
  box([x0, y0, z0]: Point, [x1, y1, z1]: Point, cut: number, shade: number, skip = ''): this {
    const low: Point = [x0, y0, z0];
    const high: Point = [x1, y1, z1];
    const at = (axis: number, sign: number, k: number): number => (sign > 0 ? high[axis] - k : low[axis] + k);
    for (let axis = 0; axis < 3; axis++) {
      const [u, v] = [(axis + 1) % 3, (axis + 2) % 3];
      for (const s of [-1, 1]) {
        if (skip.includes(`${s < 0 ? '-' : '+'}${'xyz'[axis]}`)) continue;
        const corner = (a: number, b: number): Point => {
          const p: Point = [0, 0, 0];
          p[axis] = at(axis, s, 0);
          p[u] = at(u, a, cut);
          p[v] = at(v, b, cut);
          return p;
        };
        // The light in the file is that of the front. A top gets more of the sky and an underside little.
        const tone = shade * (axis === 1 ? (s > 0 ? 1.08 : 0.5) : axis === 0 ? 0.92 : 1);
        this.quad(s > 0 ? [corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)] : [corner(-1, -1), corner(-1, 1), corner(1, 1), corner(1, -1)], tone);
      }
    }
    if (cut <= 0) return this;
    for (let axis = 0; axis < 3; axis++) {
      const [u, v] = [(axis + 1) % 3, (axis + 2) % 3];
      for (const a of [-1, 1]) {
        for (const b of [-1, 1]) {
          if (skip.includes(`${a < 0 ? '-' : '+'}${'xyz'[u]}`) || skip.includes(`${b < 0 ? '-' : '+'}${'xyz'[v]}`)) continue;
          const corner = (end: number, first: boolean): Point => {
            const p: Point = [0, 0, 0];
            p[axis] = at(axis, end, cut);
            p[u] = at(u, a, first ? 0 : cut);
            p[v] = at(v, b, first ? cut : 0);
            return p;
          };
          const n = (first: boolean): Point => {
            const p: Point = [0, 0, 0];
            p[first ? u : v] = first ? a : b;
            return p;
          };
          const ring: [Point, Point, Point, Point] = [corner(-1, true), corner(1, true), corner(1, false), corner(-1, false)];
          const turned = a * b < 0;
          const normals = [n(true), n(true), n(false), n(false)];
          if (turned) this.quad(ring, shade, normals);
          else this.quad([ring[3], ring[2], ring[1], ring[0]], shade, [normals[3], normals[2], normals[1], normals[0]]);
        }
      }
    }
    return this;
  }

  /** Turns a profile of [distance along the axis, radius] around an axis through `foot`. */
  lathe(foot: Point, axis: 'y' | 'z', profile: [number, number][], shade: number, sides = 12): this {
    const place = (along: number, r: number, i: number): Point => {
      const t = (i / sides) * Math.PI * 2;
      const [c, s] = [Math.cos(t) * r, Math.sin(t) * r];
      return axis === 'z' ? [foot[0] + c, foot[1] + s, foot[2] + along] : [foot[0] + s, foot[1] + along, foot[2] + c];
    };
    const slopes = profile.slice(1).map(([z, r], k) => new Vector3(z - profile[k][0], profile[k][1] - r).normalize());
    // Edges sharper than about 50 degrees stay edges.
    const lean = (k: number, other: number): Vector3 => (slopes[other] && slopes[k].dot(slopes[other]) > 0.6 ? slopes[k].clone().add(slopes[other]).normalize() : slopes[k]);
    for (let k = 0; k + 1 < profile.length; k++) {
      const [n0, n1] = [lean(k, k - 1), lean(k, k + 1)];
      for (let i = 0; i < sides; i++) {
        const round = (n: Vector3, j: number): Point => {
          const t = (j / sides) * Math.PI * 2;
          return axis === 'z' ? [Math.cos(t) * n.x, Math.sin(t) * n.x, n.y] : [Math.sin(t) * n.x, n.y, Math.cos(t) * n.x];
        };
        this.quad(
          [place(...profile[k], i), place(...profile[k], i + 1), place(...profile[k + 1], i + 1), place(...profile[k + 1], i)],
          shade,
          [round(n0, i), round(n0, i + 1), round(n1, i + 1), round(n1, i)],
        );
      }
    }
    return this;
  }

  /** A hose or pipe through these points. */
  tube(points: Point[], radius: number, shade: number, sides = 6): this {
    const at = points.map((p) => new Vector3(...p));
    const rings = at.map((p, k) => {
      const way = (at[k + 1] ?? p).clone().sub(at[k - 1] ?? p).normalize();
      const side = new Vector3(Math.abs(way.x) < 0.9 ? 1 : 0, 0, Math.abs(way.x) < 0.9 ? 0 : 1).cross(way).normalize();
      const up = way.clone().cross(side);
      return Array.from({ length: sides }, (_, i) => {
        const t = (i / sides) * Math.PI * 2;
        const n = side.clone().multiplyScalar(Math.cos(t)).addScaledVector(up, Math.sin(t));
        return { p: p.clone().addScaledVector(n, radius).toArray() as Point, n: n.toArray() as Point };
      });
    });
    for (let k = 0; k + 1 < rings.length; k++) {
      for (let i = 0; i < sides; i++) {
        const ring = [rings[k][i], rings[k][(i + 1) % sides], rings[k + 1][(i + 1) % sides], rings[k + 1][i]];
        this.quad(ring.map((r) => r.p) as [Point, Point, Point, Point], shade, ring.map((r) => r.n));
      }
    }
    return this;
  }

  geometry(): BufferGeometry {
    return new BufferGeometry()
      .setAttribute('position', new Float32BufferAttribute(this.position, 3))
      .setAttribute('normal', new Float32BufferAttribute(this.normal, 3))
      .setAttribute('color', new Float32BufferAttribute(this.color, 3))
      .setAttribute('uv', new Float32BufferAttribute(this.uv, 2))
      .setIndex(this.index);
  }
}

/** Width, height and depth that the casing is drawn for. Copies are stretched a little to their own size. */
const CASE: Point = [0.66, 0.46, 0.46];

/** A window unit: the casing lies 5 mm outside the plain box. The face and the fan of the model stay in sight behind the louvres. */
export function casing(): Shape {
  const s = new Shape();
  const [w, h, d] = [CASE[0] / 2 + 0.005, CASE[1] + 0.005, CASE[2]];
  const front = d + 0.03;
  // Sides, top and bottom as one box without a front, then the frame round the front.
  s.box([-w, -0.005, 0], [w, h, d], 0, 1, '-z+z');
  const rim = 0.046;
  for (const x of [-1, 1]) s.box([x < 0 ? -w - 0.003 : w - rim, -0.008, d - 0.012], [x < 0 ? -w + rim : w + 0.003, h + 0.003, front], 0.008, 1, '-z');
  s.box([-w + rim - 0.004, h - rim, d - 0.012], [w - rim + 0.004, h + 0.003, front], 0.008, 1, '-z');
  s.box([-w + rim - 0.004, -0.008, d - 0.012], [w - rim + 0.004, rim - 0.008, front], 0.008, 1, '-z');
  const [low, high] = [rim + 0.012, h - rim - 0.014];
  for (let i = 0; i < 10; i++) {
    const y = low + ((high - low) * i) / 9;
    // Each blade leans outwards and down, and sheds the rain.
    s.quad([[-w + rim, y - 0.006, front - 0.004], [w - rim, y - 0.006, front - 0.004], [w - rim, y + 0.008, d + 0.02], [-w + rim, y + 0.008, d + 0.02]], 0.9);
    s.quad([[-w + rim, y - 0.008, front - 0.005], [w - rim, y - 0.008, front - 0.005], [w - rim, y - 0.006, front - 0.004], [-w + rim, y - 0.006, front - 0.004]], 1.05);
    s.quad([[w - rim, y - 0.008, front - 0.005], [-w + rim, y - 0.008, front - 0.005], [-w + rim, y + 0.006, d + 0.02], [w - rim, y + 0.006, d + 0.02]], 0.3);
  }
  // Slots in the sides, each under a small lip.
  for (const x of [-1, 1]) {
    for (let i = 0; i < 5; i++) {
      const y = 0.11 + i * 0.058;
      const [a, b] = x > 0 ? [d - 0.08, 0.13] : [0.13, d - 0.08];
      s.quad([[x * (w + 0.0008), y, a], [x * (w + 0.0008), y, b], [x * (w + 0.0008), y + 0.016, b], [x * (w + 0.0008), y + 0.016, a]], 0.06);
      s.quad([[x * (w + 0.007), y + 0.012, a], [x * (w + 0.007), y + 0.012, b], [x * w, y + 0.022, b], [x * w, y + 0.022, a]], 1.04);
    }
  }
  // The water runs out of a short hose.
  s.tube([[0.2, 0.004, 0.16], [0.2, -0.05, 0.16], [0.203, -0.14, 0.15], [0.196, -0.24, 0.135], [0.199, -0.33, 0.13]], 0.0085, 0.62);
  return s;
}

const LEAF: [number, number] = [0.86, 2.1];

/** Dark gaps round a door leaf and its hinges, for a knob on the right. */
export function leafEdges(): Shape {
  const s = new Shape();
  const [w, h] = [LEAF[0] / 2, LEAF[1]];
  const strip = (x0: number, y0: number, x1: number, y1: number): Shape => s.quad([[x0, y0, 0.0015], [x1, y0, 0.0015], [x1, y1, 0.0015], [x0, y1, 0.0015]], 0.03);
  strip(-w, 0, w, 0.011);
  strip(-w, h - 0.004, w, h);
  strip(w - 0.0035, 0.011, w, h - 0.004);
  strip(-w, 0.011, -w + 0.0025, h - 0.004);
  return s;
}

/** The metal parts of a door: three hinges on one edge. */
export function hinges(): Shape {
  const s = new Shape();
  const w = LEAF[0] / 2;
  for (const y of [0.2, 1.03, 1.83]) {
    s.quad([[-w + 0.004, y, 0.002], [-w + 0.03, y, 0.002], [-w + 0.03, y + 0.09, 0.002], [-w + 0.004, y + 0.09, 0.002]], 0.8);
    for (let k = 0; k < 3; k++) s.lathe([-w + 0.001, y + k * 0.03, 0.006], 'y', [[0, 0], [0.0004, 0.0055], [0.0286, 0.0055], [0.029, 0]], k === 1 ? 0.85 : 1, 8);
  }
  return s;
}

/** A round knob on its plate, with a key hole. */
export function knob(): Shape {
  const s = new Shape();
  s.lathe([0, 0, 0], 'z', [[0, 0.034], [0.004, 0.034], [0.007, 0.03], [0.009, 0.013], [0.028, 0.0115], [0.034, 0.019], [0.043, 0.0265], [0.054, 0.0275], [0.061, 0.022], [0.0635, 0.012], [0.064, 0]], 1, 20);
  s.quad([[-0.0012, -0.005, 0.0645], [0.0012, -0.005, 0.0645], [0.0012, 0.005, 0.0645], [-0.0012, 0.005, 0.0645]], 0.05);
  return s;
}

/** A plate with two switches. */
export function switchPlate(): Shape {
  const s = new Shape();
  s.box([-0.036, -0.058, 0], [0.036, 0.058, 0.011], 0.003, 1, '-z');
  for (const y of [-0.021, 0.021]) {
    s.box([-0.013, y - 0.014, 0.009], [0.013, y + 0.014, 0.0135], 0.0015, 0.94, '-z');
    s.quad([[-0.0145, y - 0.0155, 0.0112], [0.0145, y - 0.0155, 0.0112], [0.0145, y + 0.0155, 0.0112], [-0.0145, y + 0.0155, 0.0112]], 0.3);
  }
  for (const y of [-0.049, 0.049]) s.lathe([0, y, 0.011], 'z', [[0, 0.003], [0.0008, 0.0025], [0.001, 0]], 0.55, 8);
  return s;
}

/** One metre of pipe along the wall. Copies are as long as they need to be. */
export const pipe = (): Shape => new Shape().tube([[0, 0, 0.0105], [0, 1, 0.0105]], 0.0095, 1, 8);
/** The clips that hold it, one for each copy of the pipe and always of the same size. */
export const clips = (): Shape => {
  const s = new Shape();
  for (const y of [0.1, 0.75]) s.box([-0.02, y, 0], [0.02, y + 0.016, 0.0215], 0.002, 0.9, '-z');
  return s;
};

interface Layer {
  mesh: InstancedMesh;
  light: InstancedBufferAttribute;
  tint: InstancedBufferAttribute;
  matrices: Float32Array;
  lights: Uint8Array;
  tints: Float32Array;
  range: number;
}

/** Copies of one shape that are drawn at the same time. More than this never stand within reach. */
const MOST = 96;
const up = new Vector3(0, 1, 0);

/** Draws the fittings around the visitor. */
export class Fittings {
  readonly root = new Group();
  /** 1 is full reach. */
  detail = 1;
  private readonly layers: Layer[] = [];
  private readonly last = new Vector3(Infinity, 0, 0);
  private lastDetail = 0;

  constructor(places: FittingPlaces) {
    this.root.name = 'fittings';
    const at = ([x, y, z, yaw]: number[], right: number, rise: number, scale: Point): Matrix4 => {
      const turn = new Quaternion().setFromAxisAngle(up, yaw);
      return new Matrix4().compose(new Vector3(right, rise, 0).applyQuaternion(turn).add(new Vector3(x, y, z)), turn, new Vector3(...scale));
    };
    const { ac, door, pipe: pipes } = places;
    const linear = (c: number[]): number[] => c.map((v) => v / 255);
    this.add('metal', casing(), 24, ac.map((a) => ({ matrix: at(a, 0, 0, [a[4] / CASE[0], a[5] / CASE[1], a[6] / CASE[2]]), light: a.slice(7, 11), tint: linear(a.slice(11, 14)) })), true);
    const leaf = (d: number[]): Matrix4 => at(d, 0, 0, [d[4] / LEAF[0], d[5] / LEAF[1], 1]);
    // Hinges are on the side away from the knob. For a knob on the left the copy is moved, not mirrored, which would turn its faces inside out.
    this.add('metal', leafEdges(), 12, door.map((d) => ({ matrix: leaf(d), light: d.slice(7, 11), tint: [0.5, 0.45, 0.4] })));
    this.add('steel', hinges(), 9, door.map((d) => ({ matrix: at(d, d[6] > 0 ? 0 : d[4], 0, [d[4] / LEAF[0], d[5] / LEAF[1], 1]), light: d.slice(7, 11), tint: [0.5, 0.5, 0.5] })));
    this.add('steel', knob(), 14, door.filter((d) => d[11] === 1).map((d) => ({ matrix: at(d, d[6] * (d[4] / 2 - 0.07), 0.99, [1, 1, 1]), light: d.slice(7, 11), tint: [0.62, 0.62, 0.61] })));
    this.add('plastic', switchPlate(), 9, pipes.map((p) => ({ matrix: at(p, 0, 0, [1, 1, 1]), light: p.slice(5, 9), tint: [0.66, 0.64, 0.57] })));
    const wall = (p: number[]): number[] => linear(p.slice(9, 12)).map((v) => Math.min(1, v * 1.06));
    this.add('metal', pipe(), 16, pipes.map((p) => ({ matrix: at(p, 0, 0.055, [1, p[4] - 0.055, 1]), light: p.slice(5, 9), tint: wall(p) })));
    this.add('metal', clips(), 9, pipes.map((p) => ({ matrix: at(p, 0, 0.055, [1, 1, 1]), light: p.slice(5, 9), tint: wall(p) })));
  }

  private add(material: string, shape: Shape, range: number, copies: { matrix: Matrix4; light: number[]; tint: number[] }[], shadow = false): void {
    if (copies.length === 0) return;
    const geometry = shape.geometry();
    const most = Math.min(MOST, copies.length);
    const light = new InstancedBufferAttribute(new Uint8Array(most * 4), 4, true).setUsage(DynamicDrawUsage);
    geometry.setAttribute('_light', light);
    const mesh = new InstancedMesh(geometry, new MeshStandardMaterial({ name: material, vertexColors: true, color: 0xcccccc }), most);
    mesh.instanceColor = new InstancedBufferAttribute(new Float32Array(most * 3), 3).setUsage(DynamicDrawUsage);
    mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    mesh.name = `fittings_${material}`;
    mesh.count = 0;
    mesh.visible = false;
    mesh.frustumCulled = false;
    mesh.userData.shadow = shadow;
    this.root.add(mesh);
    const matrices = new Float32Array(copies.length * 16);
    copies.forEach((c, i) => c.matrix.toArray(matrices, i * 16));
    this.layers.push({ mesh, light, tint: mesh.instanceColor, matrices, lights: Uint8Array.from(copies.flatMap((c) => c.light)), tints: Float32Array.from(copies.flatMap((c) => c.tint)), range });
  }

  /** After the materials are on: only the casings are large enough for a shadow. */
  settle(): void {
    for (const { mesh } of this.layers) mesh.castShadow = mesh.userData.shadow === true;
  }

  update(eye: Vector3): void {
    if (this.detail === this.lastDetail && eye.distanceToSquared(this.last) < 1) return;
    this.last.copy(eye);
    this.lastDetail = this.detail;
    for (const { mesh, light, tint, matrices, lights, tints, range } of this.layers) {
      const reach = (range * this.detail) ** 2;
      const most = mesh.instanceMatrix.count;
      let n = 0;
      for (let i = 0; i * 16 < matrices.length && n < most; i++) {
        const [x, y, z] = [matrices[i * 16 + 12] - eye.x, matrices[i * 16 + 13] - eye.y, matrices[i * 16 + 14] - eye.z];
        if (x * x + y * y + z * z > reach) continue;
        for (let k = 0; k < 16; k++) mesh.instanceMatrix.array[n * 16 + k] = matrices[i * 16 + k];
        for (let k = 0; k < 4; k++) light.array[n * 4 + k] = lights[i * 4 + k];
        for (let k = 0; k < 3; k++) tint.array[n * 3 + k] = tints[i * 3 + k];
        n++;
      }
      mesh.count = n;
      mesh.visible = n > 0;
      mesh.instanceMatrix.needsUpdate = light.needsUpdate = tint.needsUpdate = true;
    }
  }

  dispose(): void {
    for (const { mesh } of this.layers) {
      mesh.geometry.dispose();
      mesh.dispose();
    }
  }
}

/** Null where the campus has none, as in the tests. */
export async function loadFittings(url: string): Promise<FittingPlaces | null> {
  const response = await fetch(url);
  if (!response.ok || !/json/.test(response.headers.get('content-type') ?? 'json')) return null;
  return (await response.json()) as FittingPlaces;
}
