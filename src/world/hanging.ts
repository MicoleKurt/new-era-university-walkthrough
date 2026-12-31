import { BufferAttribute, type BufferGeometry, type Material, Matrix4, type Mesh, type MeshStandardMaterial, type Object3D, Vector3 } from 'three';
import { inGroup, isMesh } from './scene-utils';
import { GUST, windUniforms } from './wind';

/* Cables between poles and sheets of cloth, which are part of the large models. They get materials of their own, which move. */

type Hanging = 'cable' | 'cloth';

/** Metres that the middle of a cable swings to the side in a strong gust, for each metre between its ends. */
const SWING = 0.0022;
const MOST_SWING = 0.075;

/**
 * How far and in which direction each point of the cables in a shape swings: nothing at the ends of a strand, most in the middle.
 * `world`: from the numbers in the file to metres.
 */
export function swingOf(geometry: BufferGeometry, world: Matrix4): Float32Array {
  const position = geometry.getAttribute('position');
  const count = position.count;
  const places = new Float32Array(count * 3);
  const p = new Vector3();
  const parent = new Uint32Array(count);
  const first = new Map<string, number>();
  for (let i = 0; i < count; i++) {
    p.fromBufferAttribute(position, i).applyMatrix4(world).toArray(places, i * 3);
    // Points of neighbouring faces that lie on each other belong together.
    const key = `${position.getX(i)},${position.getY(i)},${position.getZ(i)}`;
    const known = first.get(key);
    parent[i] = known ?? i;
    if (known === undefined) first.set(key, i);
  }
  const find = (v: number): number => {
    while (parent[v] !== v) v = parent[v] = parent[parent[v]];
    return v;
  };
  const index = geometry.index;
  const corners = index?.count ?? count;
  const corner = (i: number): number => index?.getX(i) ?? i;
  for (let i = 0; i + 2 < corners; i += 3) {
    const a = find(corner(i));
    parent[find(corner(i + 1))] = a;
    parent[find(corner(i + 2))] = a;
  }
  // The box of each strand tells where it ends, and the signs which corners of the box it joins.
  const boxes = new Map<number, [number, number, number, number]>();
  for (let i = 0; i < count; i++) {
    const [x, z] = [places[i * 3], places[i * 3 + 2]];
    const box = boxes.get(find(i));
    if (!box) boxes.set(find(i), [x, z, x, z]);
    else {
      box[0] = Math.min(box[0], x);
      box[1] = Math.min(box[1], z);
      box[2] = Math.max(box[2], x);
      box[3] = Math.max(box[3], z);
    }
  }
  const lean = new Map<number, number>();
  for (let i = 0; i < count; i++) {
    const k = find(i);
    const [x0, z0, x1, z1] = boxes.get(k) as [number, number, number, number];
    lean.set(k, (lean.get(k) ?? 0) + (places[i * 3] - (x0 + x1) / 2) * (places[i * 3 + 2] - (z0 + z1) / 2));
  }
  const out = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    const k = find(i);
    const [x0, z0, x1, z1] = boxes.get(k) as [number, number, number, number];
    const [dx, dz] = [x1 - x0, (z1 - z0) * ((lean.get(k) ?? 0) < 0 ? -1 : 1)];
    const long = Math.hypot(dx, dz);
    if (long < 2) continue;
    const u = ((places[i * 3] - (x0 + x1) / 2) * dx + (places[i * 3 + 2] - (z0 + z1) / 2) * dz) / (long * long) + 0.5;
    const swing = 4 * Math.max(0, u * (1 - u)) * Math.min(long * SWING, MOST_SWING);
    // Across the strand, to the side to which the wind blows most.
    const way = -dz * 0.932 + dx * 0.363 < 0 ? -1 : 1;
    out[i * 3] = (-dz / long) * swing * way;
    out[i * 3 + 1] = swing * 0.12;
    out[i * 3 + 2] = (dx / long) * swing * way;
  }
  return out;
}

const PLACE = /* glsl */ `
#ifdef USE_BATCHING
  mat4 hangFrom = modelMatrix * batchingMatrix;
#else
  mat4 hangFrom = modelMatrix;
#endif
  vec3 hangAt = ( hangFrom * vec4( position, 1.0 ) ).xyz;
  float hangGust = windGustAt( hangAt.xz );
  float hangUnit = dot( hangFrom[ 0 ].xyz, hangFrom[ 0 ].xyz );`;

const MOVE: Record<Hanging, string> = {
  cable: /* glsl */ `#include <begin_vertex>
{
  ${PLACE}
  float swing = hangGust * ( 0.55 + 0.6 * sin( uWindTime * 2.1 + dot( hangAt, vec3( 0.03, 0.9, 0.03 ) ) ) );
  transformed += ( vec3( aSwing.x, aSwing.y, aSwing.z ) * swing * mat3( hangFrom ) ) / hangUnit;
}`,
  // Stretched cloth has no room for more than a tremble of a centimetre or two, which runs along it with the wind.
  cloth: /* glsl */ `#include <begin_vertex>
{
  ${PLACE}
  float along = dot( hangAt.xz, WIND_AIM );
  float belly = sin( along * 1.9 - uWindTime * 3.4 + hangAt.y ) + 0.5 * sin( along * 4.3 - uWindTime * 7.9 + hangAt.z * 1.7 );
  transformed += ( vec3( 0.5 * WIND_AIM.x, 1.0, 0.5 * WIND_AIM.y ) * belly * 0.014 * hangGust * mat3( hangFrom ) ) / hangUnit;
}`,
};

/** Call this before the light is put on, which makes copies of the materials. MaterialLibrary.prepare then calls dressHanging() for them. */
export function markHanging(root: Object3D): void {
  root.updateMatrixWorld(true);
  const own = new Map<string, Material>();
  root.traverse((o) => {
    if (!isMesh(o) || Array.isArray(o.material)) return;
    const kind = inGroup(o, 'street_wires') ? 'cable' : o.material.name === 'fabric' && !within(o, /_in(_d)?[@_]/) ? 'cloth' : null;
    if (!kind) return;
    const key = `${o.material.uuid}|${kind}`;
    const known = own.get(key) ?? o.material.clone();
    known.userData.hanging = kind;
    own.set(key, known);
    if (kind === 'cable') o.geometry.setAttribute('aSwing', new BufferAttribute(swingOf(o.geometry, o.matrixWorld), 3));
    o.material = known;
  });
}

function within(mesh: Mesh, room: RegExp): boolean {
  for (let o: Object3D | null = mesh; o; o = o.parent) if (room.test(o.name)) return true;
  return false;
}

export function dressHanging(material: MeshStandardMaterial): void {
  const kind = material.userData.hanging as Hanging | undefined;
  if (!kind || material.userData.hangs === true) return;
  material.userData.hangs = true;
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    Object.assign(shader.uniforms, windUniforms);
    shader.vertexShader = `${GUST}${kind === 'cable' ? 'attribute vec3 aSwing;\n' : ''}${shader.vertexShader.replace('#include <begin_vertex>', MOVE[kind])}`;
  };
  material.customProgramCacheKey = () => `${key}|${kind}`;
  material.needsUpdate = true;
}
