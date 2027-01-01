import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  DynamicDrawUsage,
  InstancedMesh,
  Matrix4,
  type Mesh,
  MeshStandardMaterial,
  type Object3D,
  Quaternion,
  Vector3,
} from 'three';
import { atOnce } from '../core/slices';
import { isMesh, materialsOf } from './scene-utils';
import { LEAF_NORMAL } from './foliage';
import { GUST, windUniforms } from './wind';

const CELL = 0.5;
const TILE = 3;
/** The simple tufts that go on where the fine ones end: size of their squares, how much farther they reach, and how many there are for each fine one. */
const WIDE_TILE = 7.5;
const WIDE_REACH = 2.3;
const WIDE_SHARE = 0.42;
const HAIR = 3; // a blade is this many steps tall
const BLADES = 9;
const UP = new Vector3(0, 1, 0);

const LAWN = /^(grass|lawn|wildgrass)/;
/** Average brightness of the lawn pictures that look.py makes. The paint of the lawn is relative to it. */
const LAWN_MEAN = 0.478;
const PLAIN_LAWN = new Color(0.32, 0.41, 0.095);

/** Height and paint of the lawn on a fine grid, taken from every triangle whose material is grass. */
export class LawnMap {
  private readonly heights: Float32Array;
  private readonly paint: Uint8Array;
  /** 1 on mown lawn, less on wild and worn ground. */
  private readonly share: Float32Array;

  constructor(
    root: Object3D,
    private readonly minX: number,
    private readonly minZ: number,
    maxX: number,
    maxZ: number,
  ) {
    this.columns = Math.ceil((maxX - minX) / CELL);
    this.rows = Math.ceil((maxZ - minZ) / CELL);
    this.heights = new Float32Array(this.columns * this.rows).fill(Number.NaN);
    this.paint = new Uint8Array(this.columns * this.rows * 3);
    this.share = new Float32Array(this.columns * this.rows);
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      if (isMesh(o) && materialsOf(o).every((m) => LAWN.test(m.name))) this.addMesh(o);
    });
  }

  private readonly columns: number;
  private readonly rows: number;

  /** Lawn height at a point, or NaN where there is no lawn. */
  at(x: number, z: number): number {
    const c = Math.floor((x - this.minX) / CELL);
    const r = Math.floor((z - this.minZ) / CELL);
    return c < 0 || r < 0 || c >= this.columns || r >= this.rows ? Number.NaN : this.heights[r * this.columns + c];
  }

  /** How much of the ground carries turf, 0 to 1. */
  cover(x: number, z: number): number {
    return this.share[Math.floor((z - this.minZ) / CELL) * this.columns + Math.floor((x - this.minX) / CELL)] ?? 0;
  }

  /** Colour of the lawn at a point where at() found one. */
  color(x: number, z: number, out: Color): Color {
    const i = (Math.floor((z - this.minZ) / CELL) * this.columns + Math.floor((x - this.minX) / CELL)) * 3;
    const [r, g, b] = [this.paint[i] / 255, this.paint[i + 1] / 255, this.paint[i + 2] / 255];
    // The same turn to a duller, yellower green that ground-wear.ts gives the turf below.
    const grey = 0.18 * (0.3 * r + 0.6 * g + 0.1 * b);
    return out.setRGB((grey + 0.82 * r) * 1.24, (grey + 0.82 * g) * 1.17, (grey + 0.82 * b) * 1.10).multiplyScalar(LAWN_MEAN);
  }

  private addMesh(mesh: Mesh): void {
    const position = mesh.geometry.getAttribute('position');
    const tint = mesh.geometry.getAttribute('color');
    const index = mesh.geometry.getIndex();
    const count = index ? index.count : position.count;
    const p = [new Vector3(), new Vector3(), new Vector3()];
    const color = PLAIN_LAWN.clone();
    const share = materialsOf(mesh).every((m) => m.name.startsWith('wildgrass')) ? 0.25 : 1;
    for (let i = 0; i < count; i += 3) {
      for (let k = 0; k < 3; k++) p[k].fromBufferAttribute(position, index ? index.getX(i + k) : i + k).applyMatrix4(mesh.matrixWorld);
      if (tint) color.fromBufferAttribute(tint, index ? index.getX(i) : i);
      this.addTriangle(p[0], p[1], p[2], color, share);
    }
  }

  private addTriangle(a: Vector3, b: Vector3, c: Vector3, color: Color, share: number): void {
    const area = (b.x - a.x) * (c.z - a.z) - (c.x - a.x) * (b.z - a.z);
    if (Math.abs(area) < 1e-6) return;
    const c0 = Math.max(0, Math.floor((Math.min(a.x, b.x, c.x) - this.minX) / CELL));
    const c1 = Math.min(this.columns - 1, Math.floor((Math.max(a.x, b.x, c.x) - this.minX) / CELL));
    const r0 = Math.max(0, Math.floor((Math.min(a.z, b.z, c.z) - this.minZ) / CELL));
    const r1 = Math.min(this.rows - 1, Math.floor((Math.max(a.z, b.z, c.z) - this.minZ) / CELL));
    for (let r = r0; r <= r1; r++) {
      const z = this.minZ + (r + 0.5) * CELL;
      for (let q = c0; q <= c1; q++) {
        const x = this.minX + (q + 0.5) * CELL;
        const u = ((b.x - x) * (c.z - z) - (c.x - x) * (b.z - z)) / area;
        const v = ((c.x - x) * (a.z - z) - (a.x - x) * (c.z - z)) / area;
        const w = 1 - u - v;
        if (u < 0 || v < 0 || w < 0) continue;
        const i = r * this.columns + q;
        this.heights[i] = u * a.y + v * b.y + w * c.y;
        this.share[i] = share;
        this.paint.set([color.r * 255, color.g * 255, color.b * 255], i * 3);
      }
    }
  }
}

/** Repeatable random numbers for a tile, so that tufts stay where they were when the player returns. */
function* randoms(x: number, z: number): Generator<number, never> {
  let s = (Math.imul(x, 73856093) ^ Math.imul(z, 19349663)) >>> 0;
  for (;;) {
    s = (Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9) >>> 0;
    yield ((s ^ (s >>> 13)) >>> 0) / 4294967296;
  }
}

/** A smooth random field over the ground, about -1 to 1, with features of roughly `size` metres. */
export function field(x: number, z: number, size: number, seed: number): number {
  const k = 6.283 / size;
  return (
    (Math.sin(k * (0.83 * x + 0.36 * z) + seed) +
      Math.sin(k * (-0.41 * x + 0.71 * z) + seed * 2.3 + 1.7 * Math.sin(k * 0.37 * x + seed)) +
      Math.sin(k * (0.27 * x - 0.93 * z) + seed * 4.1 + 1.3 * Math.sin(k * 0.45 * z))) /
    2.2
  );
}

/** A tuft of curved blades. Its colour is relative to the lawn's and runs from a shaded root to a lighter, yellower tip. */
function tuftGeometry(wide: boolean): BufferGeometry {
  const position: number[] = [];
  const color: number[] = [];
  const index: number[] = [];
  const random = randoms(7, 11);
  const blades = wide ? 5 : BLADES;
  const hair = wide ? 1 : HAIR;
  const root = new Color(0.66, 0.66, 0.60);
  const tip = new Color(1.66, 1.58, 1.25);
  // Among the green ones stand dry blades of last month.
  const straw = new Color(2.1, 1.65, 2.4);
  const shade = new Color();
  for (let b = 0; b < blades; b++) {
    const angle = random.next().value * Math.PI * 2;
    // Most blades are short, one or two in a tuft stand out.
    const height = 0.03 + 0.085 * random.next().value ** 2.2;
    const lean = height * (0.25 + random.next().value * 1.1);
    const x0 = (random.next().value - 0.5) * 0.24;
    const z0 = (random.next().value - 0.5) * 0.24;
    const width = (0.0045 + random.next().value * 0.0045) * (wide ? 2.4 : 1);
    const start = position.length / 3;
    const end = random.next().value < 0.2 ? straw : tip;
    for (let i = 0; i <= hair; i++) {
      const t = i / hair;
      const reach = lean * t * t;
      const half = width * (1 - t);
      // All blades end in a single point.
      for (const side of i < hair ? [-1, 1] : [0]) {
        position.push(x0 + Math.cos(angle) * reach - Math.sin(angle) * half * side, height * t, z0 + Math.sin(angle) * reach + Math.cos(angle) * half * side);
        shade.lerpColors(root, end, t).multiplyScalar(0.92 + random.next().value * 0.16);
        color.push(shade.r, shade.g, shade.b);
      }
      if (i > 0) {
        const k = start + i * 2;
        index.push(k - 2, k - 1, k);
        if (i < hair) index.push(k, k - 1, k + 1);
      }
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setAttribute('color', new BufferAttribute(new Float32Array(color), 3));
  // Blades take the light of the lawn they stand on, which hides where they end.
  const normal = new Float32Array(position.length);
  for (let i = 1; i < normal.length; i += 3) normal[i] = 1;
  g.setAttribute('normal', new BufferAttribute(normal, 3));
  g.setIndex(index);
  return g;
}

/** Real blades of grass around the camera's focus: fine tufts close by, and simple ones behind them, which keep the lawn from turning into a flat cloth there. */
export class Grass {
  private readonly fine: Turf;
  private readonly wide: Turf;
  readonly meshes: InstancedMesh[];

  constructor(lawn: LawnMap) {
    this.fine = new Turf(lawn, false, 26000);
    this.wide = new Turf(lawn, true, 24000);
    this.meshes = [this.fine.mesh, this.wide.mesh];
  }

  /** `density`: tufts per square metre. Zero turns the grass off. */
  configure(density: number, radius: number): void {
    this.fine.configure(density, radius);
    // Simple machines do without the rest.
    this.wide.configure(density > 15 ? density * WIDE_SHARE : 0, radius * WIDE_REACH, radius - 1);
  }

  update(focus: Vector3): void {
    this.fine.update(focus);
    this.wide.update(focus);
  }

  dispose(): void {
    this.fine.dispose();
    this.wide.dispose();
  }
}

/** The field moves in whole tiles as the player walks. */
class Turf {
  readonly mesh: InstancedMesh<BufferGeometry, MeshStandardMaterial>;
  private readonly center = { value: new Vector3() };
  private readonly fade = { value: 20 };
  /** Inside this distance the finer tufts stand. */
  private readonly from = { value: 0 };
  private readonly tile: number;
  private tileX = Number.NaN;
  private tileZ = Number.NaN;
  private perTile = 0;
  private radius = 0;
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly p = new Vector3();
  private readonly s = new Vector3();
  private readonly c = new Color();
  private readonly straw = new Color();

  constructor(private readonly lawn: LawnMap, private readonly simple: boolean, private readonly capacity: number) {
    this.tile = simple ? WIDE_TILE : TILE;
    const material = new MeshStandardMaterial({ vertexColors: true, roughness: 0.85, side: DoubleSide });
    material.name = 'grass_blades'; // One shader for both.
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, windUniforms, { uCenter: this.center, uFade: this.fade, uFrom: this.from });
      shader.vertexShader =
        `${GUST}uniform vec3 uCenter;\nuniform float uFade;\nuniform float uFrom;\n` +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          /* glsl */ `#include <begin_vertex>
          vec3 anchor = ( modelMatrix * instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
          float grassAway = distance( anchor.xz, uCenter.xz );
          float grown = ( 1.0 - smoothstep( uFade * 0.55, uFade, grassAway ) ) * ( uFrom > 0.0 ? smoothstep( uFrom * 0.50, uFrom * 0.95, grassAway ) : 1.0 );
          transformed.y *= grown;
          // Towards the rim root and tip take the same colour, that of the lawn, so that nothing shows where the blades end.
          vColor.rgb *= mix( vec3( 0.85 ) / color, vec3( 1.0 ), smoothstep( 0.0, 0.9, grown ) );
// The tuft lies down before the gust and nods back. A bent blade turns more of its light side up, so puffs show as waves on the lawn.
          float gust = windGustAt( anchor.xz );
          float nod = sin( uWindTime * 5.3 + dot( anchor.xz, vec2( 2.9, 2.1 ) ) ) + 0.5 * sin( uWindTime * 8.9 + anchor.x * 7.7 + position.x * 30.0 );
          vec2 bow = ( WIND_AIM * gust * ( 0.62 + 0.22 * nod ) + vec2( - WIND_AIM.y, WIND_AIM.x ) * 0.12 * gust * nod ) * position.y * grown;
          transformed.xz += ( vec3( bow.x, 0.0, bow.y ) * mat3( instanceMatrix ) ).xz / dot( instanceMatrix[ 0 ].xyz, instanceMatrix[ 0 ].xyz );
          transformed.y *= 1.0 - 0.28 * gust * gust;
          vColor.rgb *= 1.0 + 0.16 * ( gust - 0.4 ) * grown;`,
        );
      // Both sides of a blade take the light of the ground. Flipped normals would make every second blade black.
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <normal_fragment_begin>', LEAF_NORMAL)
        // A blade that mirrors the whole sky would shine grey in the shade. The turf below does not do that either.
        // Blades shade each other and let light through. In the sun they would look darker than the lawn between them.
        .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.indirectSpecular *= 0.0;\nreflectedLight.directSpecular *= 0.3;\nreflectedLight.directDiffuse *= 1.5;\nreflectedLight.indirectDiffuse *= 1.45;');
    };
    this.mesh = new InstancedMesh(tuftGeometry(simple), material, capacity);
    this.mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.count = 0;
    this.mesh.name = 'grass-blades';
  }

  /** `density`: tufts per square metre. Zero turns the grass off. */
  configure(density: number, radius: number, from = 0): void {
    this.perTile = Math.round(density * this.tile * this.tile);
    this.radius = radius;
    this.from.value = from;
    this.fade.value = Math.max(radius - 1, 1);
    this.tileX = Number.NaN;
    this.mesh.visible = density > 0;
  }

  update(focus: Vector3): void {
    if (!this.mesh.visible) return;
    this.center.value.copy(focus);
    const tx = Math.floor(focus.x / this.tile);
    const tz = Math.floor(focus.z / this.tile);
    if (tx !== this.tileX || tz !== this.tileZ) {
      // Somewhere else, or for the first time, it is needed at once.
      const near = Math.abs(tx - this.tileX) + Math.abs(tz - this.tileZ) <= 2;
      this.tileX = tx;
      this.tileZ = tz;
      this.work = this.fill(tx, tz);
      if (!near) atOnce(this.work);
    }
    // Ten thousand tufts take a while. The graphics card keeps the old ones until all new ones stand, a few pictures later.
    for (const until = performance.now() + 1.5; this.work && performance.now() < until; ) if (this.work.next().done) this.work = null;
  }
  private work: Generator<void, void> | null = null;

  dispose(): void {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.mesh.dispose();
  }

  private *fill(tx: number, tz: number): Generator<void, void> {
    const { tile, simple } = this;
    const reach = Math.ceil(this.radius / tile);
    // Nothing stands so close to the visitor, wherever in the square he is.
    const hollow = this.from.value * 0.5 - tile * 1.5;
    let n = 0;
    for (let i = -reach; i <= reach; i++) {
      for (let j = -reach; j <= reach; j++) {
        if (i * i + j * j > (reach + 0.5) * (reach + 0.5)) continue;
        if (Math.hypot(i, j) * tile < hollow - tile) continue;
        yield;
        const random = randoms(tx + i + (simple ? 977 : 0), tz + j);
        // Twice as many close by, where single blades can be seen, and half as many at the rim.
        const share = simple ? 1 : i * i + j * j <= 5 ? 2 : i * i + j * j <= 13 ? 1 : 0.55;
        for (let k = 0; k < this.perTile * share && n < this.capacity; k++) {
          const x = (tx + i + random.next().value) * tile;
          const z = (tz + j + random.next().value) * tile;
          const turn = random.next().value * Math.PI * 2;
          const chance = random.next().value;
          const tall = random.next().value;
          const y = this.lawn.at(x, z);
          if (Number.isNaN(y)) continue;
          // Worn spots, dry patches and lush ones.
          const lush = 0.6 * field(x, z, 7, 1) + 0.4 * field(x, z, 1.9, 5);
          if (lush < -1.15 + 0.75 * chance || tall > this.lawn.cover(x, z)) continue;
          // Feet and mowers leave the turf uneven from one step to the next.
          const size = (0.5 + 0.6 * chance) * (1 + 0.3 * lush + 0.3 * field(x, z, 0.8, 3)) * (tall > 0.985 ? 1.5 : 1) * (simple ? 1.15 : 1);
          const dry = Math.min(1, Math.max(0, 0.18 - 0.4 * field(x, z, 13, 9) - 0.35 * lush + (tall < 0.08 ? 0.5 : 0)));
          this.q.setFromAxisAngle(UP, turn);
          this.m.compose(this.p.set(x, y, z), this.q, this.s.set(size, size, size));
          this.lawn.color(x, z, this.c);
          const bright = this.c.r + this.c.g;
          this.mesh.setColorAt(n, this.c.lerp(this.straw.setRGB(0.58 * bright, 0.50 * bright, 0.25 * bright), dry * 0.7));
          this.mesh.setMatrixAt(n++, this.m);
        }
      }
    }
    this.mesh.count = n;
    this.mesh.instanceMatrix.needsUpdate = true;
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }
}
