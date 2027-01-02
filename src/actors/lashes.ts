import { BufferAttribute, BufferGeometry, DoubleSide, type InterleavedBufferAttribute, type Matrix4, Mesh, type Object3D, ShaderMaterial, type SkinnedMesh, Vector3, Vector4 } from 'three';
import { EYE_VERTEX_PARS, lidOf, widen } from './eyes';
import { faceTime, type Mood } from './face';

/*
 * Real lashes for the few heads somebody stands right in front of. The picture of a head has lashes painted on the lids, which is enough from two
 * metres on. From the side and close by it is the hairs standing out from the lid that are missed. They grow from where the lids
 * of this very head end, and go along with every blink. One short fine ribbon each, never thinner than a pixel: it gets fainter instead.
 */

/** Nearer than this they are shown. */
export const LASH_RANGE = 1.9;
const UPPER = 62;
const LOWER = 38;
/** Radius of a hair, in metres. */
const THICK = 0.000055;

type Attribute = BufferAttribute | InterleavedBufferAttribute;

interface Root {
  at: Vector3;
  /** How the place moves when the lid shuts, up and forward, as in _face_a. */
  way: [number, number];
  out: Vector3;
}

/** Cuts the skin along upright lines through an eye and finds where the lids end. */
function rootsOf(geometry: BufferGeometry, side: number): { upper: (Root | null)[]; lower: (Root | null)[]; radius: number; centre: Vector3 } | null {
  const { position, uv, _face_a: way } = geometry.attributes as Record<string, Attribute>;
  const index = geometry.index;
  if (!position || !uv || !way || !index) return null;
  const ball = new Uint8Array(position.count);
  const low = new Vector3(Infinity, Infinity, Infinity);
  const high = new Vector3(-Infinity, -Infinity, -Infinity);
  const p = new Vector3();
  for (let i = 0; i < position.count; i++) {
    p.fromBufferAttribute(position, i);
    if (p.x * side < 0.01 || p.z < 0.08 || Math.hypot(uv.getX(i) - 0.2647, uv.getY(i) - 0.9307) > 0.0605) continue;
    ball[i] = 1;
    low.min(p);
    high.max(p);
  }
  const radius = (high.y - low.y) / 2;
  if (!(radius > 0.01 && radius < 0.022)) return null;
  const centre = new Vector3((low.x + high.x) / 2, (low.y + high.y) / 2, high.z - radius);
  const near: number[] = [];
  for (let t = 0; t < index.count; t += 3) {
    const corners = [index.getX(t), index.getX(t + 1), index.getX(t + 2)];
    if (corners.every((i) => !ball[i] && p.fromBufferAttribute(position, i).distanceTo(centre) < radius * 1.7 && p.z > centre.z + radius * 0.15)) near.push(...corners);
  }
  const open = lidOf(geometry);
  const find = (x: number, upper: boolean): Root | null => {
    let best: Root | null = null;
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
        if ((upper && out.y > open - 0.42 * x * x + 0.10) || up < 0.01 || far < 1.0 || far > 1.3 || cost >= least) continue;
        least = cost;
        best = { at, way: [mix(way.getX(i), way.getX(j)), mix(way.getY(i), way.getY(j))], out: out.normalize() };
      }
    }
    return best;
  };
  const row = (count: number, upper: boolean): (Root | null)[] => Array.from({ length: count }, (_, n) => find((-0.66 + (1.40 * (n + 0.5)) / count) * side, upper));
  return { upper: row(UPPER, true), lower: row(LOWER, false), radius, centre };
}

const shapes = new WeakMap<BufferGeometry, BufferGeometry | null>();

/** All lashes of one head, in the place the head has while nobody moves. Once for each head, shared by all who have it. */
function shapeOf(head: BufferGeometry, long: number): BufferGeometry | null {
  const known = shapes.get(head);
  if (known !== undefined) return known;
  const at: number[] = [];
  const tip: number[] = [];
  const move: number[] = [];
  const eye: number[] = [];
  const index: number[] = [];
  let random = 7;
  const next = (): number => (random = (random * 16807) % 2147483647) / 2147483647;
  for (const side of [1, -1]) {
    const roots = rootsOf(head, side);
    if (!roots) continue;
    for (const [row, upper] of [[roots.upper, true], [roots.lower, false]] as const)
      row.forEach((root, n) => {
        if (!root) return;
        const share = (n + 0.5) / row.length; // from the nose outwards
        // Shorter next to the nose, longest two thirds of the way out. They fan out to the sides and lean in small groups.
        const length = long * (upper ? 0.34 + 0.66 * Math.sin(Math.min(1, share * 1.05 + 0.05) * 2.3) : 0.30) * (0.75 + 0.4 * next());
        const lean = (share - 0.42) * 0.95 * side + 0.16 * Math.sin(n * 1.9) + (next() - 0.5) * 0.22;
        const way = new Vector3(root.out.x * 0.35 + lean, upper ? -0.20 : -0.55, upper ? 1 : 0.72).normalize();
        const bow = new Vector3(0, upper ? 0.42 : -0.30, upper ? 0.05 : 0.10);
        const first = at.length / 3;
        const shift = (next() - 0.5) * 0.0007;
        for (let s = 0; s <= 3; s++) {
          const k = s / 3;
          const point = (q: number): Vector3 => root.at.clone().addScaledVector(way, length * q - 0.0003).addScaledVector(bow, length * q * q);
          const here = point(k);
          here.x += shift;
          const ahead = point(k + 0.1).sub(point(k));
          for (const edge of s === 3 ? [0] : [-1, 1]) {
            at.push(here.x, here.y, here.z);
            tip.push(ahead.x, ahead.y, ahead.z, edge * (1 - k * 0.8));
            move.push(root.way[0], root.way[1], upper ? length * q2(k) : 0, upper ? 1 : 0.42);
            eye.push(roots.centre.x, roots.centre.y, roots.centre.z, side);
          }
        }
        index.push(first, first + 1, first + 2, first + 1, first + 3, first + 2, first + 2, first + 3, first + 4, first + 3, first + 5, first + 4, first + 4, first + 5, first + 6);
      });
  }
  let shape: BufferGeometry | null = null;
  if (index.length) {
    shape = new BufferGeometry();
    shape.setAttribute('position', new BufferAttribute(new Float32Array(at), 3));
    shape.setAttribute('aAhead', new BufferAttribute(new Float32Array(tip), 4));
    shape.setAttribute('aMove', new BufferAttribute(new Float32Array(move), 4));
    shape.setAttribute('aEye', new BufferAttribute(new Float32Array(eye), 4));
    shape.setIndex(index);
  }
  shapes.set(head, shape);
  return shape;
}
/** The tips of the lashes go further than their roots when a lid shuts: it turns. */
const q2 = (k: number): number => k * (0.6 + 0.4 * k);

const VERTEX = /* glsl */ `
attribute vec4 aAhead;
attribute vec4 aMove;
attribute vec4 aEye;
uniform float uFaceTime;
uniform vec3 uFaceMood;
uniform float uTall;
varying float vShare;
float faceHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
${EYE_VERTEX_PARS}
void main() {
  float seed = fract( uFaceMood.x ), t = uFaceTime + seed * 97.0;
  mat3 turn = mat3( normalize( modelMatrix[ 0 ].xyz ), normalize( modelMatrix[ 1 ].xyz ), normalize( modelMatrix[ 2 ].xyz ) );
  vec3 ways = eyeLook( turn, ( modelMatrix * vec4( aEye.xyz, 1.0 ) ).xyz, aEye.w, seed, t, uFaceMood.y );
  float lid = eyeLid( ways.y, ways.z );
  vec3 at = position;
  at.yz += 0.02 * aMove.xy * lid;
  at.y -= aMove.z * 0.75 * max( lid, 0.0 );
  vec4 here = modelViewMatrix * vec4( at, 1.0 );
  vec3 ahead = normalize( mat3( modelViewMatrix ) * aAhead.xyz );
  vec3 across = cross( ahead, normalize( - here.xyz ) );
  float slant = length( across );
  // Half a pixel at this distance. A finer hair is drawn that wide, and as much fainter.
  float pixel = 0.55 * 2.0 * - here.z / ( projectionMatrix[ 1 ][ 1 ] * uTall );
  float wide = max( ${THICK}, pixel );
  vShare = aMove.w * min( 1.0, 1.35 * ${THICK} / wide ) * ( 1.0 - smoothstep( ${(LASH_RANGE * 0.6).toFixed(2)}, ${LASH_RANGE.toFixed(2)}, - here.z ) );
  here.xyz += across / max( slant, 0.05 ) * aAhead.w * wide;
  vGaze = vec4( 0.0 );
  vEyeX = vec4( 0.0 );
  vEyeY = vec3( 0.0 );
  gl_Position = projectionMatrix * here;
}`;
const FRAGMENT = /* glsl */ `
varying float vShare;
void main() { gl_FragColor = vec4( 0.0035, 0.0028, 0.0024, vShare ); }`;

/** Height of the picture in pixels, for all lashes. */
const lashTall = { value: 900 };
const view = new Vector4();

/**
 * Gives somebody lashes that stand out.. Null where the head has no measured lids.
 */
export function growLashes(root: Object3D, mood: Mood, long = 0.0070): Mesh | null {
  let skin: SkinnedMesh | null = null;
  root.traverse((o) => {
    const mesh = o as SkinnedMesh;
    if (!skin && mesh.isSkinnedMesh && '_face_a' in mesh.geometry.attributes && !Array.isArray(mesh.material) && /^skin/i.test(mesh.material.name)) skin = mesh;
  });
  const found = skin as SkinnedMesh | null;
  const at = found ? found.skeleton.bones.findIndex((bone) => bone.name === 'head') : -1;
  const shape = found && at >= 0 ? shapeOf(found.geometry, long) : null;
  if (!found || !shape) return null;
  const material = new ShaderMaterial({
    name: 'lashes', vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, side: DoubleSide,
    uniforms: { uFaceTime: faceTime, uFaceMood: { get value(): number[] { return [mood.seed, mood.talk, mood.smile]; } }, uTall: lashTall, uEyeWiden: { value: widen(lidOf(found.geometry)) } },
  });
  const mesh = new Mesh(shape, material);
  mesh.name = 'lashes';
  mesh.matrixAutoUpdate = false;
  // The same way from the shape of the skin to the bone that the skin itself takes.
  mesh.matrix.copy(found.skeleton.boneInverses[at] as Matrix4).multiply(found.bindMatrix);
  mesh.frustumCulled = false;
  mesh.castShadow = mesh.receiveShadow = false;
  mesh.onBeforeRender = (renderer) => void (lashTall.value = renderer.getCurrentViewport(view).w);
  found.skeleton.bones[at].add(mesh);
  return mesh;
}
