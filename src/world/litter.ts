import { BufferAttribute, BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Euler, InstancedMesh, Matrix4, MeshStandardMaterial, Quaternion, Vector3 } from 'three';
import type { CollisionWorld } from './collision';
import type { WearMap } from './ground-wear';

/*
 * Fallen leaves, twigs and grit around the visitor: many under trees, a line of them along kerbs, single ones elsewhere. All are the
 * same little curled sheet, so they cost one draw call. A square of ground is strewn when it comes into reach and stays as it is until
 * the visitor is far away; the same square always gets the same leaves.
 */

const TILE = 2;
const EACH = 26;
const DROP = 3;

/** A pointed leaf of unit length, folded along its rib and curled at the tip. */
function leafGeometry(): BufferGeometry {
  const half = [0.03, 0.23, 0.29, 0.21, 0.02];
  const position: number[] = [];
  const index: number[] = [];
  half.forEach((w, i) => {
    const t = i / (half.length - 1);
    const rise = 0.22 * (2 * t - 1) ** 2;
    position.push(-w, rise + w * 0.42, t - 0.5, 0, rise, t - 0.5, w, rise + w * 0.30, t - 0.5);
    if (i > 0) for (const k of [0, 1]) {
      const a = (i - 1) * 3 + k;
      index.push(a, a + 3, a + 1, a + 1, a + 3, a + 4);
    }
  });
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

/** Leaves that have lain for a day, a week and a season. Linear colours. */
const TONES: [number, number, number][] = [[0.36, 0.22, 0.05], [0.25, 0.125, 0.045], [0.17, 0.09, 0.04], [0.115, 0.07, 0.036], [0.20, 0.135, 0.07], [0.13, 0.155, 0.035]];

interface Tile { x: number; z: number; from: number }

export class Litter {
  readonly mesh: InstancedMesh<BufferGeometry, MeshStandardMaterial>;
  private map: WearMap | null = null;
  private readonly tiles = new Map<string, Tile>();
  private readonly free: number[] = [];
  private readonly queue: Tile[] = [];
  private reach = 0;
  private atX = Number.NaN;
  private atZ = Number.NaN;
  private readonly use: [number, number, number] = [0, 0, 0];
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly e = new Euler();
  private readonly p = new Vector3();
  private readonly s = new Vector3();
  private readonly c = new Color();

  constructor(private readonly world: Pick<CollisionWorld, 'ground'>, private readonly most = 210) {
    const material = new MeshStandardMaterial({ roughness: 0.82, side: DoubleSide });
    material.name = 'litter';
    this.mesh = new InstancedMesh(leafGeometry(), material, most * EACH);
    this.mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    this.mesh.setColorAt(0, this.c.set(1, 1, 1));
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.name = 'litter';
    this.mesh.visible = false;
    this.clear();
  }

  strew(map: WearMap | null): void {
    this.map = map;
    this.clear();
  }

  /** How far away leaves still lie, in metres. Zero turns them off. */
  configure(reach: number): void {
    if (reach === this.reach) return;
    this.reach = reach;
    this.clear();
  }

  update(focus: Vector3): void {
    this.mesh.visible = this.map !== null && this.reach > 0;
    if (!this.mesh.visible) return;
    const [tx, tz] = [Math.floor(focus.x / TILE), Math.floor(focus.z / TILE)];
    if (tx !== this.atX || tz !== this.atZ) this.move(tx, tz);
    // A few squares in each picture, the nearest first, so that a step never costs a stutter.
    let left = this.queue.length > 60 ? this.queue.length : 5;
    let from = Infinity;
    let to = -1;
    while (left-- > 0) {
      const tile = this.queue.shift();
      if (!tile) break;
      if (this.tiles.get(`${tile.x},${tile.z}`) !== tile) continue;
      this.fill(tile, focus.y);
      from = Math.min(from, tile.from);
      to = Math.max(to, tile.from);
    }
    if (to < 0) return;
    for (const [attribute, size] of [[this.mesh.instanceMatrix, 16], [this.mesh.instanceColor, 3]] as const) {
      if (!attribute) continue;
      attribute.clearUpdateRanges();
      attribute.addUpdateRange(from * size, (to - from + EACH) * size);
      attribute.needsUpdate = true;
    }
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.mesh.dispose();
  }

  private clear(): void {
    this.tiles.clear();
    this.queue.length = 0;
    this.free.length = 0;
    for (let i = this.most - 1; i >= 0; i--) this.free.push(i * EACH);
    this.atX = this.atZ = Number.NaN;
    this.mesh.count = this.most * EACH;
    (this.mesh.instanceMatrix.array as Float32Array).fill(0);
    this.mesh.instanceMatrix.clearUpdateRanges();
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  private move(tx: number, tz: number): void {
    [this.atX, this.atZ] = [tx, tz];
    const r = this.reach / TILE;
    const near = (x: number, z: number, more = 0): boolean => (x - tx) ** 2 + (z - tz) ** 2 <= (r + more) ** 2;
    for (const [key, tile] of this.tiles) {
      if (near(tile.x, tile.z, 0.6)) continue;
      this.tiles.delete(key);
      this.free.push(tile.from);
    }
    const wanted: Tile[] = [];
    for (let z = Math.ceil(tz - r); z <= tz + r; z++) for (let x = Math.ceil(tx - r); x <= tx + r; x++) {
      if (near(x, z) && !this.tiles.has(`${x},${z}`)) wanted.push({ x, z, from: 0 });
    }
    wanted.sort((a, b) => (a.x - tx) ** 2 + (a.z - tz) ** 2 - (b.x - tx) ** 2 - (b.z - tz) ** 2);
    for (const tile of wanted) {
      const from = this.free.pop();
      if (from === undefined) break;
      tile.from = from;
      this.tiles.set(`${tile.x},${tile.z}`, tile);
      this.queue.push(tile);
    }
  }

  /** `feet`: their height. Looking from below the knee keeps leaves off the boxes that stand for parked cars. */
  private fill(tile: Tile, feet: number): void {
    let s = (Math.imul(tile.x, 73856093) ^ Math.imul(tile.z, 19349663) ^ 0x5bd1e995) >>> 0;
    const random = (): number => {
      s = (Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9) >>> 0;
      return ((s ^ (s >>> 13)) >>> 0) / 4294967296;
    };
    const map = this.map as WearMap;
    // Wind sweeps leaves together, so squares differ.
    const heap = 0.35 + 1.1 * random();
    for (let i = 0; i < EACH; i++) {
      const at = tile.from + i;
      this.m.makeScale(0, 0, 0);
      const x = (tile.x + random()) * TILE;
      const z = (tile.z + random()) * TILE;
      const [chance, kind, size, turn, tone, tip] = [random(), random(), random(), random() * Math.PI * 2, random(), random()];
      const [traffic, edge, tree] = map.at(x, z, this.use);
      const gather = Math.max(0, edge - 0.45) / 0.55;
      // Wheels and brooms keep the lanes clean.
      const leaves = (tree * (0.55 + 0.45 * gather) + 0.07 * gather + 0.012) * heap * (1 - 0.7 * traffic);
      const grit = 0.30 * gather + 0.04;
      if (chance < leaves + grit) {
        const hit = this.world.ground(x, feet + 0.6, z, DROP);
        if (hit && hit.normalY > 0.96) {
          const leaf = chance < leaves;
          if (leaf && kind > 0.12) {
            const length = 0.045 + 0.075 * size * size + (tree > 0.5 ? 0.02 : 0);
            this.s.set(length * (0.75 + 0.6 * tip), length * (0.35 + 0.9 * tone * tip), length);
            this.q.setFromEuler(this.e.set((tip - 0.5) * 0.35, turn, (size - 0.5) * 0.5 + (kind > 0.55 ? Math.PI : 0)));
            this.p.set(x, hit.y + 0.004 + (kind > 0.55 ? length * 0.16 : 0), z);
            const [r, g, b] = TONES[Math.min(TONES.length - 1, Math.floor(tone * tone * 0.6 * TONES.length + kind * 2.6))];
            this.c.setRGB(r, g, b).multiplyScalar(0.7 + 0.5 * tip);
          } else if (leaf) {
            this.s.set(0.012, 0.012, 0.06 + 0.16 * size); // A twig.
            this.q.setFromEuler(this.e.set(0, turn, 0));
            this.p.set(x, hit.y + 0.003, z);
            this.c.setRGB(0.10, 0.075, 0.05);
          } else {
            const r = 0.005 + 0.016 * size ** 3;
            this.s.set(r * 1.6, r * 1.2, r);
            this.q.setFromEuler(this.e.set(0, turn, Math.PI));
            this.p.set(x, hit.y + r * 0.42, z);
            this.c.setRGB(0.24, 0.22, 0.19).multiplyScalar(0.55 + 0.9 * tone);
          }
          this.m.compose(this.p, this.q, this.s);
          this.mesh.setColorAt(at, this.c);
        }
      }
      this.mesh.setMatrixAt(at, this.m);
    }
  }
}
