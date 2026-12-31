import { AdditiveBlending, BufferAttribute, BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Euler, InstancedMesh, Matrix4, MeshStandardMaterial, Points, Quaternion, ShaderMaterial, Vector3, Vector4 } from 'three';
import { gustAt, windAim } from './wind';

/* Things that are in the air: now and then a leaf that a gust has torn off, and insects round the lamps at night. */

const LEAVES = 9;
/** Leaves start only from crowns as near as this. */
const REACH = 24;

interface Leaf {
  x: number;
  y: number;
  z: number;
  /** Where it lands. */
  floor: number;
  turn: number;
  own: number;
  /** Seconds in the air, and on the ground. Below 0 it waits for a gust. */
  age: number;
  rest: number;
  size: number;
}

/** Where falling leaves are. Knows nothing about drawing. */
export class FallingLeaves {
  readonly leaves: Leaf[] = Array.from({ length: LEAVES }, () => ({ x: 0, y: 0, z: 0, floor: 0, turn: 0, own: 0, age: -1, rest: 0, size: 1 }));
  private wait = 2;

  constructor(
    private readonly crowns: readonly (readonly [number, number, number])[],
    private readonly ground: (x: number, z: number, y: number) => number | null,
    private readonly random: () => number,
  ) {}

  move(dt: number, eye: { x: number; y: number; z: number }, seconds: number, strength = 1): void {
    this.wait -= dt;
    if (this.wait <= 0) {
      this.wait = 0.5 + this.random();
      this.tear(eye, seconds, strength);
    }
    for (const leaf of this.leaves) {
      if (leaf.age < 0) continue;
      if (leaf.rest > 0) {
        leaf.rest += dt;
        if (leaf.rest > 20) leaf.age = -1;
        continue;
      }
      leaf.age += dt;
      const gust = gustAt(leaf.x, leaf.z, seconds) * strength;
      const t = leaf.age * (2.1 + leaf.own) + leaf.own * 9;
      // It slides from side to side, and falls slowest where it turns back.
      const slide = Math.cos(t) * 0.75;
      const fall = 0.55 + 0.75 * Math.abs(Math.cos(t)) - 0.35 * gust;
      leaf.x += (windAim[0] * gust * 2.2 + Math.cos(leaf.turn) * slide) * dt;
      leaf.z += (windAim[1] * gust * 2.2 + Math.sin(leaf.turn) * slide) * dt;
      leaf.y -= Math.max(fall, 0.15) * Math.min(1, leaf.age * 1.5) * dt;
      if (leaf.y > leaf.floor + 0.012) continue;
      leaf.y = leaf.floor + 0.012;
      leaf.rest = 1e-3;
    }
  }

  /** The stronger the wind in a crown, the likelier it loses a leaf. */
  private tear(eye: { x: number; y: number; z: number }, seconds: number, strength: number): void {
    const free = this.leaves.find((leaf) => leaf.age < 0);
    if (!free || this.crowns.length === 0) return;
    const [x, y, z] = this.crowns[Math.floor(this.random() * this.crowns.length)];
    // Most tries fail, because most trees stand far away. A few more in the same round keep it even.
    const near = Math.hypot(x - eye.x, z - eye.z) < REACH ? [x, y, z] : this.nearby(eye);
    if (!near || this.random() > (gustAt(near[0], near[2], seconds) * strength - 0.35) * 1.1) return;
    const [a, r] = [this.random() * Math.PI * 2, 0.6 + this.random() * 1.6];
    const [px, pz] = [near[0] + Math.cos(a) * r, near[2] + Math.sin(a) * r];
    const floor = this.ground(px, pz, eye.y);
    if (floor === null) return;
    Object.assign(free, { x: px, z: pz, y: Math.max(near[1] - 1 + this.random(), floor + 1.8), floor, turn: this.random() * 6.28, own: this.random(), age: 0, rest: 0, size: 0.05 + this.random() * 0.045 });
  }

  private nearby(eye: { x: number; z: number }): readonly [number, number, number] | null {
    const start = Math.floor(this.random() * this.crowns.length);
    for (let i = 0; i < this.crowns.length; i++) {
      const c = this.crowns[(start + i) % this.crowns.length];
      if (Math.hypot(c[0] - eye.x, c[2] - eye.z) < REACH) return c;
    }
    return null;
  }
}

/** Linear colours: old gold, brown, and leaves that fell while still green. */
const TONES = [new Color(0.36, 0.22, 0.05), new Color(0.22, 0.12, 0.045), new Color(0.13, 0.155, 0.035)];

export class LeafFall {
  readonly mesh: InstancedMesh<BufferGeometry, MeshStandardMaterial>;
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly e = new Euler();
  private readonly p = new Vector3();
  private readonly s = new Vector3();

  constructor(readonly fall: FallingLeaves) {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([0, 0, -0.5, -0.21, 0.07, -0.1, 0.21, 0.07, -0.1, 0, 0.0, 0.02, -0.14, 0.06, 0.25, 0.14, 0.06, 0.25, 0, 0.08, 0.5]), 3));
    geometry.setIndex([0, 1, 3, 0, 3, 2, 1, 4, 3, 2, 3, 5, 4, 6, 3, 3, 6, 5]);
    geometry.computeVertexNormals();
    this.mesh = new InstancedMesh(geometry, new MeshStandardMaterial({ name: 'falling_leaf', roughness: 0.8, side: DoubleSide }), LEAVES);
    this.mesh.name = 'falling-leaves';
    this.mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.receiveShadow = true;
    for (let i = 0; i < LEAVES; i++) this.mesh.setColorAt(i, TONES[i % TONES.length]);
  }

  update(dt: number, eye: Vector3, seconds: number, strength: number): void {
    this.fall.move(dt, eye, seconds, strength);
    let any = false;
    this.fall.leaves.forEach((leaf, i) => {
      const { age, own, rest, size, turn } = leaf;
      if (age >= 0) any = true;
      const t = age * (2.1 + own) + own * 9;
      const flat = rest > 0 ? Math.max(0, 1 - rest * 6) : 1;
      this.q.setFromEuler(this.e.set(flat * (0.9 * Math.sin(t) + 0.3), turn + age * (own - 0.5) * 3, flat * 0.7 * Math.sin(t * 0.7 + own * 5)));
      // Nobody sees it come or go: it is small where it leaves the crown, and shrinks away after a while on the ground.
      const shown = age < 0 ? 0 : Math.min(1, age * 4) * Math.min(1, Math.max(0, 20 - rest) / 2);
      this.mesh.setMatrixAt(i, this.m.compose(this.p.set(leaf.x, leaf.y, leaf.z), this.q, this.s.setScalar(size * shown)));
    });
    this.mesh.visible = any;
    if (any) this.mesh.instanceMatrix.needsUpdate = true;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.mesh.dispose();
  }
}

export const INSECT_LAMPS = 3;
const EACH = 11;

/** Moths and flying termites round the nearest lamps. The graphics card moves them. */
export class Insects {
  readonly points: Points<BufferGeometry, ShaderMaterial>;
  private readonly lamps = Array.from({ length: INSECT_LAMPS }, () => new Vector4(0, -1e4, 0, 0));

  constructor(random: () => number) {
    const geometry = new BufferGeometry();
    const count = INSECT_LAMPS * EACH;
    // They all start in one place, which the shader never uses.
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(count * 3), 3));
    geometry.setAttribute('aSeed', new BufferAttribute(Float32Array.from({ length: count * 4 }, random), 4));
    geometry.setAttribute('aLamp', new BufferAttribute(Float32Array.from({ length: count }, (_, i) => Math.floor(i / EACH)), 1));
    const material = new ShaderMaterial({
      name: 'insects',
      transparent: true,
      depthWrite: false,
      blending: AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uLamps: { value: this.lamps }, uPixel: { value: 1000 } },
      vertexShader: /* glsl */ `
attribute vec4 aSeed;
attribute float aLamp;
uniform float uTime, uPixel;
uniform vec4 uLamps[ ${INSECT_LAMPS} ];
varying float vShine;
void main() {
  vec4 lamp = uLamps[ int( aLamp + 0.5 ) ];
  // Uneven loops round the light: a slow one that wanders, and quick dashes on top of it.
  float t = uTime * ( 1.6 + 2.6 * aSeed.x ) * ( aSeed.y > 0.5 ? 1.0 : -1.0 ) + aSeed.z * 6.283;
  float wide = 0.14 + 0.55 * aSeed.w * ( 0.7 + 0.3 * sin( uTime * 0.7 + aSeed.x * 20.0 ) );
  vec3 at = wide * vec3( cos( t ) + 0.35 * sin( t * 2.7 + aSeed.w * 9.0 ), 0.55 * sin( t * 1.31 + aSeed.x * 7.0 ) + 0.25 * sin( t * 3.9 ), sin( t * 1.07 ) + 0.35 * cos( t * 3.1 + aSeed.z * 9.0 ) );
  at.y -= 0.12;
  vec4 seen = viewMatrix * vec4( lamp.xyz + at, 1.0 );
  gl_Position = projectionMatrix * seen;
  float size = ( 0.008 + 0.011 * aSeed.y ) * uPixel * projectionMatrix[ 1 ][ 1 ] / max( - seen.z, 0.1 );
  gl_PointSize = clamp( size * 1.5, 3.8, 11.0 );
  // Wings flash as they beat, and what is smaller than a pixel is fainter instead. A dot is never drawn smaller than four pixels, or the
  // gathering of several frames into one picture would take it for noise.
  vShine = lamp.w * min( size * size * 0.25, 1.0 ) * ( 0.55 + 0.45 * sin( uTime * 41.0 * ( 0.7 + aSeed.x ) ) ) * 0.10 / ( 0.10 + dot( at, at ) );
}`,
      fragmentShader: /* glsl */ `
varying float vShine;
void main() {
  float r = length( gl_PointCoord - 0.5 );
  gl_FragColor = vec4( vec3( 1.0, 0.88, 0.66 ) * vShine * ( 1.0 - smoothstep( 0.22, 0.5, r ) ), 1.0 );
}`,
    });
    this.points = new Points(geometry, material);
    this.points.name = 'insects';
    this.points.frustumCulled = false;
    this.points.visible = false;
  }

  /** `pixels`: height of the picture. `strength`: 0 while there is none. */
  update(seconds: number, night: number, lamps: readonly Vector3[], pixels: number): void {
    let n = 0;
    if (night > 0.3) for (const { x, y, z } of lamps) if (n < INSECT_LAMPS) this.lamps[n++].set(x, y, z, night * 14);
    this.points.visible = n > 0;
    for (; n < INSECT_LAMPS; n++) this.lamps[n].set(0, -1e4, 0, 0);
    this.points.material.uniforms.uTime.value = seconds % 3600;
    this.points.material.uniforms.uPixel.value = pixels / 2;
  }

  dispose(): void {
    this.points.geometry.dispose();
    this.points.material.dispose();
  }
}
