import { AddEquation, BufferAttribute, BufferGeometry, CustomBlending, FrontSide, type Matrix4, Mesh, MeshStandardMaterial, type Object3D, OneFactor, OneMinusSrcAlphaFactor, type SkinnedMesh, Vector3, Vector4, ZeroFactor } from 'three';

/*
 * Glasses. The wire belongs to the body of a person and is found by its place in the picture. Two thin lenses are put into its rings here: they
 * hardly darken the eye behind them, and mirror the sky and the lamps as glass does. Further away the wire is drawn a pixel wide and fainter.
 */

/** Height of the picture in pixels. */
export const wireTall = { value: 900 };
/** Radius of the wire in metres. */
const THICK = 0.00068;
/** The place of the wire in the picture of a person. It is the blackest thing there. */
const WIRE = [0.762, 0.064, 0.006] as const;

/** For the vertex shader of a body: widens the wire, and says in `vWire` how much of its drawn width is real. 0 means that this is no wire. */
export const WIRE_VERTEX = /* glsl */ `
  vWire = 0.0;
  #if defined( USE_MAP ) && defined( USE_COLOR )
  vec3 wireInk = color.rgb;
  if ( abs( vMapUv.x - ${WIRE[0]} ) < ${WIRE[2]} && abs( vMapUv.y - ${WIRE[1]} ) < ${WIRE[2]} && position.y > 1.42 && wireInk.b < 0.0045 && wireInk.r < 0.03 ) {
    vec4 wireAt = vec4( position, 1.0 );
    #ifdef USE_SKINNING
      wireAt = skinMatrix * wireAt; // has both bind matrices in it, see skinnormal_vertex
    #endif
    #ifdef USE_INSTANCING
      wireAt = instanceMatrix * wireAt;
    #endif
    float wireFar = max( - ( modelViewMatrix * wireAt ).z, 0.3 );
    float wireWide = max( ${THICK}, 0.72 * 2.0 * wireFar / ( projectionMatrix[ 1 ][ 1 ] * uWireTall ) );
    transformed += normal * ( wireWide - ${THICK} );
    vWire = ${THICK} / wireWide;
  }
  #endif`;

const SIDES = 28;
const RINGS = 4;
/** Lenses are cut from a ball of this radius. */
const BALL = 0.115;

const shapes = new WeakMap<BufferGeometry, BufferGeometry | null>();

/** The two rings of wire: each a part of its own, wide and high but flat. */
function ringsOf(geometry: BufferGeometry): Vector3[][] {
  const { position, uv, color } = geometry.attributes;
  const index = geometry.index;
  if (!position || !uv || !color || !index) return [];
  const own = new Map<number, number>();
  for (let i = 0; i < position.count; i++)
    if (Math.abs(uv.getX(i) - WIRE[0]) < WIRE[2] && Math.abs(uv.getY(i) - WIRE[1]) < WIRE[2] && position.getY(i) > 1.42 && color.getZ(i) < 0.0045 && color.getX(i) < 0.03) own.set(i, i);
  if (!own.size) return [];
  const top = (i: number): number => {
    let at = i;
    while (own.get(at) !== at) at = own.get(at) as number;
    own.set(i, at);
    return at;
  };
  for (let t = 0; t < index.count; t += 3) {
    const a = index.getX(t);
    if (!own.has(a)) continue;
    for (const k of [1, 2]) if (own.has(index.getX(t + k))) own.set(top(index.getX(t + k)), top(a));
  }
  const parts = new Map<number, Vector3[]>();
  for (const i of own.keys()) {
    const root = top(i);
    if (!parts.has(root)) parts.set(root, []);
    parts.get(root)?.push(new Vector3().fromBufferAttribute(position, i));
  }
  return [...parts.values()].filter((part) => {
    const size = (axis: 'x' | 'y' | 'z'): number => Math.max(...part.map((p) => p[axis])) - Math.min(...part.map((p) => p[axis]));
    return part.length > 60 && size('x') > 0.03 && size('y') > 0.025 && size('z') < 0.03;
  });
}

function shapeOf(body: BufferGeometry): BufferGeometry | null {
  const known = shapes.get(body);
  if (known !== undefined) return known;
  const at: number[] = [];
  const normal: number[] = [];
  const index: number[] = [];
  for (const ring of ringsOf(body)) {
    const middle = ring.reduce((a, p) => a.add(p), new Vector3()).divideScalar(ring.length);
    const bins = Array.from({ length: SIDES }, () => ({ sum: new Vector3(), count: 0 }));
    for (const p of ring) {
      const bin = bins[Math.floor(((Math.atan2(p.y - middle.y, p.x - middle.x) / Math.PI + 1) / 2) * SIDES) % SIDES];
      bin.sum.add(p);
      bin.count++;
    }
    const rim = bins.filter((b) => b.count).map((b) => b.sum.divideScalar(b.count));
    const n = rim.length;
    if (n < 12) continue;
    // Which way the lens looks.
    const out = new Vector3();
    rim.forEach((p, i) => out.add(p.clone().sub(middle).cross(rim[(i + 1) % n].clone().sub(middle))));
    out.normalize();
    if (out.z < 0) out.negate();
    const wide = Math.max(...rim.map((p) => p.distanceTo(middle)));
    const first = at.length / 3;
    for (let r = 0; r <= RINGS; r++) {
      const share = r / RINGS;
      for (const p of r ? rim : [middle]) {
        const here = middle.clone().lerp(p, share);
        const flat = here.clone().sub(middle);
        here.addScaledVector(out, (wide * wide * (1 - share * share)) / (2 * BALL));
        at.push(...here.toArray());
        normal.push(...flat.addScaledVector(out, BALL).normalize().toArray());
      }
    }
    for (let r = 0; r < RINGS; r++)
      for (let i = 0; i < n; i++) {
        const [a, b] = [first + 1 + (r - 1) * n + i, first + 1 + (r - 1) * n + ((i + 1) % n)];
        if (r) index.push(a, a + n, b, b, a + n, b + n);
        else index.push(first, first + 1 + i, first + 1 + ((i + 1) % n));
      }
  }
  let shape: BufferGeometry | null = null;
  if (index.length) {
    shape = new BufferGeometry();
    shape.setAttribute('position', new BufferAttribute(new Float32Array(at), 3));
    shape.setAttribute('normal', new BufferAttribute(new Float32Array(normal), 3));
    shape.setIndex(index);
  }
  shapes.set(body, shape);
  return shape;
}

let glass: MeshStandardMaterial | null = null;
/** Nothing of its own but what it mirrors, and a trace of grey. The fourth channel of the picture stays as it was: it says what is skin. */
function glassOf(): MeshStandardMaterial {
  return (glass ??= new MeshStandardMaterial({
    name: 'LENS', color: 0x000000, roughness: 0.07, metalness: 0, transparent: true, opacity: 0.07, depthWrite: false, fog: false, side: FrontSide,
    blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor,
  }));
}

const view = new Vector4();
/** Puts lenses into the glasses of somebody who wears some. Null for all others. */
export function fitLenses(root: Object3D): Mesh | null {
  let body: SkinnedMesh | null = null;
  root.traverse((o) => {
    const mesh = o as SkinnedMesh;
    if (!body && mesh.isSkinnedMesh && !Array.isArray(mesh.material) && /^BODY/.test(mesh.material.name)) body = mesh;
  });
  const found = body as SkinnedMesh | null;
  const at = found ? found.skeleton.bones.findIndex((bone) => bone.name === 'head') : -1;
  const shape = found && at >= 0 ? shapeOf(found.geometry) : null;
  if (!found || !shape) return null;
  const mesh = new Mesh(shape, glassOf());
  mesh.name = 'lenses';
  mesh.matrixAutoUpdate = false;
  // As for the lashes: the same way from the shape to the bone that the body itself takes.
  mesh.matrix.copy(found.skeleton.boneInverses[at] as Matrix4).multiply(found.bindMatrix);
  mesh.frustumCulled = false;
  mesh.castShadow = mesh.receiveShadow = false;
  mesh.onBeforeRender = (renderer) => void (wireTall.value = renderer.getCurrentViewport(view).w);
  found.skeleton.bones[at].add(mesh);
  return mesh;
}
