import { BufferAttribute, BufferGeometry, type Camera, DataTexture, DoubleSide, DynamicDrawUsage, Frustum, Group, Matrix4, Mesh, MeshStandardMaterial, type Object3D, Quaternion, Sphere, Vector3 } from 'three';
import type { CampusData } from '../types';
import { isMesh, materialsOf } from './scene-utils';
import { gustAt, windAim, windUniforms } from './wind';

/* The flags in front of the Main Building are real cloth: points on threads that the wind pushes and that their weight pulls down. */

const STEP = 1 / 90;
/** More than this many steps for one picture are left out, so a slow device slows the flag down instead of itself. */
const MOST_STEPS = 5;
const ROUNDS = 3;
/** Metres in a second that the air still moves between two gusts, and how much a full gust adds. */
const CALM = 0.7;
const BREEZE = 4.6;
const GRAVITY = 9.81;
/** Push of moving air against a surface that faces it, for each kilogram of cloth: half the density of air times the shape, over 0.13 kg/m2. */
const PUSH = 5.2;
/** How much of it drags along the surface. */
const DRAG = 0.05;
/** Flags further away than this keep their folds. */
const SIGHT = 160;

export class FlagCloth {
  readonly points: Float32Array;
  private readonly before: Float32Array;
  private readonly threads: { a: number; b: number; length: number; stiff: number }[] = [];
  private readonly force: Float32Array;
  private clock = 0;
  private left = 0;

  /** `long` from the pole outwards, `high` along it. Points run from the top of the pole outwards, row by row. */
  constructor(readonly long: number, readonly high: number, readonly columns = 13, readonly rows = 7, private readonly phase = 0) {
    const n = columns * rows;
    this.points = new Float32Array(n * 3);
    this.force = new Float32Array(n * 3);
    const at = (i: number, j: number): number => j * columns + i;
    for (let j = 0; j < rows; j++) {
      for (let i = 0; i < columns; i++) {
        const s = (i / (columns - 1)) * long;
        // It starts out half fallen, with a wave in it.
        this.points.set([s * 0.75, -(j / (rows - 1)) * high - s * 0.6, 0.1 * s * Math.sin(s * 5 + phase)], at(i, j) * 3);
        const join = (a: number, b: number, stiff: number): void => {
          const [ax, ay] = [a % columns, Math.floor(a / columns)];
          const [bx, by] = [b % columns, Math.floor(b / columns)];
          this.threads.push({ a, b, stiff, length: Math.hypot(((bx - ax) / (columns - 1)) * long, ((by - ay) / (rows - 1)) * high) });
        };
        if (i + 1 < columns) join(at(i, j), at(i + 1, j), 1);
        if (j + 1 < rows) join(at(i, j), at(i, j + 1), 1);
        if (i + 1 < columns && j + 1 < rows) {
          join(at(i, j), at(i + 1, j + 1), 0.35);
          join(at(i + 1, j), at(i, j + 1), 0.35);
        }
        // Cloth has a little body, so it folds in waves and does not crumple.
        if (i + 2 < columns) join(at(i, j), at(i + 2, j), 0.08);
        if (j + 2 < rows) join(at(i, j), at(i, j + 2), 0.12);
      }
    }
    this.before = this.points.slice();
  }

  /** `gust` as gustAt() gives it. The wind blows to [x, z]. */
  move(dt: number, gust: number, [wx, wz]: readonly [number, number]): void {
    this.left = Math.min(this.left + dt, STEP * MOST_STEPS);
    while (this.left >= STEP) {
      this.left -= STEP;
      this.clock += STEP;
      this.step(CALM + BREEZE * gust, wx, wz);
    }
  }

  private step(speed: number, wx: number, wz: number): void {
    const { points: p, before: q, force, columns, rows } = this;
    const t = this.clock;
    // Behind the pole the air swings from side to side, and it never comes from quite the same direction.
    const turn = 0.22 * Math.sin(t * 0.9 + this.phase) + 0.14 * Math.sin(t * 2.3 + this.phase * 2);
    const ux = wx * Math.cos(turn) - wz * Math.sin(turn);
    const uz = wz * Math.cos(turn) + wx * Math.sin(turn);
    force.fill(0);
    for (let j = 0; j + 1 < rows; j++) {
      for (let i = 0; i + 1 < columns; i++) {
        const a = (j * columns + i) * 3;
        const b = a + 3;
        const c = a + columns * 3;
        const d = c + 3;
        const x1 = p[d] - p[a];
        const y1 = p[d + 1] - p[a + 1];
        const z1 = p[d + 2] - p[a + 2];
        const x2 = p[c] - p[b];
        const y2 = p[c + 1] - p[b + 1];
        const z2 = p[c + 2] - p[b + 2];
        let nx = y1 * z2 - z1 * y2;
        let ny = z1 * x2 - x1 * z2;
        let nz = x1 * y2 - y1 * x2;
        const area = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1e-9;
        nx /= area;
        ny /= area;
        nz /= area;
        const s = i / (columns - 1);
        const side = 0.32 * speed * Math.sin(s * 7 - t * (2.2 + speed * 1.7) + j * 0.35 + this.phase);
        const vx = ux * speed - uz * side - ((p[a] - q[a] + p[d] - q[d]) * 0.5) / STEP;
        const vy = 0.12 * speed * Math.sin(t * 1.7 + s * 3) - ((p[a + 1] - q[a + 1] + p[d + 1] - q[d + 1]) * 0.5) / STEP;
        const vz = uz * speed + ux * side - ((p[a + 2] - q[a + 2] + p[d + 2] - q[d + 2]) * 0.5) / STEP;
        const across = vx * nx + vy * ny + vz * nz;
        const total = Math.sqrt(vx * vx + vy * vy + vz * vz);
        // Each of the four corners carries a quarter of what the wind does to the square, and belongs to up to four squares.
        const k = (PUSH * Math.abs(across) * across) / 4;
        const l = (PUSH * DRAG * total) / 4;
        for (let m = 0; m < 4; m++) {
          const o = m === 0 ? a : m === 1 ? b : m === 2 ? c : d;
          force[o] += nx * k + vx * l;
          force[o + 1] += ny * k + vy * l;
          force[o + 2] += nz * k + vz * l;
        }
      }
    }
    for (let i = 0; i < p.length; i += 3) {
      const column = (i / 3) % columns;
      if (column === 0) continue; // On the halyard.
      const edge = (column === columns - 1 ? 2 : 1) * (i / 3 < columns || i / 3 >= columns * (rows - 1) ? 2 : 1);
      for (let k = 0; k < 3; k++) {
        const v = clampTo((p[i + k] - q[i + k]) * 0.998 + (force[i + k] * edge - (k === 1 ? GRAVITY : 0)) * STEP * STEP, 0.09);
        q[i + k] = p[i + k];
        p[i + k] += v;
      }
    }
    for (let round = 0; round < ROUNDS; round++) {
      for (let m = 0; m < this.threads.length; m++) {
        const thread = this.threads[m];
        const i = thread.a * 3;
        const j = thread.b * 3;
        const fa = thread.a % columns === 0 ? 0 : 1;
        const fb = thread.b % columns === 0 ? 0 : 1;
        if (fa + fb === 0) continue;
        const x = p[j] - p[i];
        const y = p[j + 1] - p[i + 1];
        const z = p[j + 2] - p[i + 2];
        const now = Math.sqrt(x * x + y * y + z * z) || 1e-9;
        const k = (thread.stiff * (now - thread.length)) / now / (fa + fb);
        p[i] += x * k * fa;
        p[i + 1] += y * k * fa;
        p[i + 2] += z * k * fa;
        p[j] -= x * k * fb;
        p[j + 1] -= y * k * fb;
        p[j + 2] -= z * k * fb;
      }
    }
  }
}

const clampTo = (v: number, most: number): number => (v > most ? most : v < -most ? -most : v);

/** Length and height in metres, as in blender/b_street.py, for flags whose models say nothing else. */
const SIZES: Record<string, [number, number]> = { flag_ph: [2.0, 1.0], flag_neu: [1.8, 1.2] };

/** Poles in front of the recreation centre, x and z, and the size of their flags, as in blender/b_around.py. */
const RECREATION: [number, number][] = [[-292.9, 175.4], [-290.2, 174.4], [-287.6, 173.4]];
const RECREATION_SIZE = [2.2, 1.35] as const;
/** Stripes that the stiff flags there are made of. */
const STRIPES = 4;

interface Flag {
  cloth: FlagCloth;
  mesh: Mesh<BufferGeometry, MeshStandardMaterial>;
  ball: Sphere;
}

/** Takes the stiff flags out of the models and flies soft ones on the same poles. */
export class Flags {
  readonly root = new Group();
  private readonly flags: Flag[] = [];
  private readonly frustum = new Frustum();
  private readonly matrix = new Matrix4();

  /** Call it before the poles are copied to their places. */
  constructor(props: Object3D, instances: CampusData['instances']) {
    this.root.name = 'flags';
    props.updateMatrixWorld(true);
    for (const [name, [long, high]] of Object.entries(SIZES)) {
      const [place] = instances[name] ?? [];
      const pole = props.getObjectByName(name);
      let stiff: Mesh | null = null;
      pole?.traverse((o) => {
        if (isMesh(o) && materialsOf(o)[0].name.startsWith('STREET_flag')) stiff = o;
      });
      if (!place || !pole || !stiff) continue;
      this.fly(stiff as Mesh, pole, place, long, high);
    }
  }

  private fly(stiff: Mesh, pole: Object3D, [x, y, z, yaw, scale]: CampusData['instances'][string][number], long: number, high: number): void {
    const toPole = pole.matrixWorld.clone().invert().multiply(stiff.matrixWorld);
    const position = stiff.geometry.getAttribute('position');
    const uv = stiff.geometry.getAttribute('uv');
    const p = new Vector3();
    // The point next to the pole at the top tells where the flag hangs and which corner of the picture that is.
    let best = -Infinity;
    const corner = { at: new Vector3(), u: 0, v: 0 };
    const picture = [Infinity, Infinity, -Infinity, -Infinity];
    for (let i = 0; i < position.count; i++) {
      p.fromBufferAttribute(position, i).applyMatrix4(toPole);
      const [u, v] = [uv.getX(i), uv.getY(i)];
      picture[0] = Math.min(picture[0], u);
      picture[1] = Math.min(picture[1], v);
      picture[2] = Math.max(picture[2], u);
      picture[3] = Math.max(picture[3], v);
      const far = p.y - 3 * Math.hypot(p.x, p.z);
      if (far <= best) continue;
      best = far;
      corner.at.copy(p);
      [corner.u, corner.v] = [u, v];
    }
    const [u0, v0, u1, v1] = picture;
    const [fromU, toU] = Math.abs(corner.u - u0) < Math.abs(corner.u - u1) ? [u0, u1] : [u1, u0];
    const [fromV, toV] = Math.abs(corner.v - v0) < Math.abs(corner.v - v1) ? [v0, v1] : [v1, v0];
    const cloth = new FlagCloth(long * scale, high * scale, 13, 7, long * 3);
    const turned = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), yaw);
    const at = corner.at.clone().multiplyScalar(scale).applyQuaternion(turned).add(p.set(x, y, z));
    const material = stiff.material as MeshStandardMaterial;
    // The halyard runs beside the pole on the side to which the wind blows.
    this.hang(cloth, material, [fromU, fromV, toU, toV], at.set(x, at.y, z), Math.hypot(corner.at.x, corner.at.z) * scale);
    stiff.removeFromParent();
  }

  /**
   * Flies the flags of the recreation centre, which are stiff pieces of a larger mesh in the part of the city that comes later. `light`
   * prepares the new cloth for the light outdoors. Call it before the part is put together.
   */
  take(part: Object3D, light: (mesh: Mesh) => void): void {
    part.updateMatrixWorld(true);
    const [long, high] = RECREATION_SIZE;
    const found = RECREATION.map(() => ({ top: -Infinity, paint: new Map<number, [number, number, number]>() }));
    const corners = [new Vector3(), new Vector3(), new Vector3()];
    part.traverse((mesh) => {
      if (!isMesh(mesh) || !materialsOf(mesh)[0].name.startsWith('fabric')) return;
      const { index, attributes: { position, color } } = mesh.geometry;
      if (!index || !color) return;
      for (let i = 0; i < index.count; i += 3) {
        corners.forEach((c, k) => c.fromBufferAttribute(position, index.getX(i + k)).applyMatrix4(mesh.matrixWorld));
        const which = RECREATION.findIndex(([x, z]) => corners.every((c) => c.x > x && c.x < x + long + 0.2 && Math.abs(c.z - z) < 0.6));
        if (which < 0) continue;
        const middle = (corners[0].x + corners[1].x + corners[2].x) / 3 - RECREATION[which][0] - 0.06;
        found[which].top = Math.max(found[which].top, ...corners.map((c) => c.y));
        found[which].paint.set(Math.floor((middle / long) * STRIPES), [color.getX(index.getX(i)), color.getY(index.getX(i)), color.getZ(index.getX(i))]);
        for (const k of [1, 2]) index.setX(i + k, index.getX(i));
      }
    });
    found.forEach(({ top, paint }, n) => {
      if (paint.size < STRIPES) return;
      const texels = new Uint8Array(STRIPES * 4).map((_, i) => (i % 4 === 3 ? 255 : Math.round((paint.get(Math.floor(i / 4))?.[i % 4] ?? 1) * 255)));
      const map = new DataTexture(texels, STRIPES, 1);
      map.needsUpdate = true;
      const [x, z] = RECREATION[n];
      const mesh = this.hang(new FlagCloth(long, high, 13, 7, n * 2.1), new MeshStandardMaterial({ name: 'flag', map, roughness: 0.85 }), [0, 0.5, 1, 0.5], new Vector3(x, top, z), 0.07);
      light(mesh);
    });
  }

  private hang(cloth: FlagCloth, material: MeshStandardMaterial, [fromU, fromV, toU, toV]: number[], at: Vector3, beside: number): Mesh {
    const { columns, rows } = cloth;
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(cloth.points, 3).setUsage(DynamicDrawUsage));
    geometry.setAttribute('normal', new BufferAttribute(new Float32Array(columns * rows * 3), 3).setUsage(DynamicDrawUsage));
    const places: number[] = [];
    const index: number[] = [];
    for (let j = 0; j < rows; j++) {
      for (let i = 0; i < columns; i++) {
        places.push(fromU + ((toU - fromU) * i) / (columns - 1), fromV + ((toV - fromV) * j) / (rows - 1));
        if (i + 1 < columns && j + 1 < rows) {
          const a = j * columns + i;
          index.push(a, a + columns, a + 1, a + 1, a + columns, a + columns + 1);
        }
      }
    }
    geometry.setAttribute('uv', new BufferAttribute(new Float32Array(places), 2));
    geometry.setIndex(index);
    material.side = DoubleSide;
    material.shadowSide = DoubleSide;
    const mesh = new Mesh(geometry, material);
    mesh.name = 'flag';
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    mesh.position.set(at.x + windAim[0] * beside, at.y, at.z + windAim[1] * beside);
    this.root.add(mesh);
    this.flags.push({ cloth, mesh, ball: new Sphere(mesh.position.clone(), Math.hypot(cloth.long, cloth.high)) });
    for (let i = 0; i < 80; i++) cloth.move(0.05, gustAt(at.x, at.z, i * 0.05), windAim);
    geometry.computeVertexNormals();
    return mesh;
  }

  update(dt: number, camera: Camera): void {
    if (this.flags.length === 0) return;
    this.frustum.setFromProjectionMatrix(this.matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const strength = windUniforms.uWindStrength.value;
    for (const { cloth, mesh, ball } of this.flags) {
      const seen = this.frustum.intersectsSphere(ball);
      mesh.visible = seen || camera.position.distanceTo(ball.center) < 40; // Its shadow may still be in the picture.
      if (!seen || dt <= 0 || strength === 0 || camera.position.distanceTo(ball.center) > SIGHT) continue;
      cloth.move(dt, gustAt(mesh.position.x, mesh.position.z, windUniforms.uWindTime.value) * strength, windAim);
      mesh.geometry.getAttribute('position').needsUpdate = true;
      mesh.geometry.computeVertexNormals();
      mesh.geometry.getAttribute('normal').needsUpdate = true;
    }
  }

  dispose(): void {
    for (const { mesh } of this.flags) mesh.geometry.dispose();
  }
}
