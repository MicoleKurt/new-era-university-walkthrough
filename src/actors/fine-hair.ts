import { BufferAttribute, type BufferGeometry, CustomBlending, type Material, type Mesh, type MeshStandardMaterial, type Object3D, OneFactor, type SkinnedMesh, ZeroFactor } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { isMesh, materialsOf } from '../world/scene-utils';

/*
 * Hair for people who stand right in front of the visitor: some seven hundred small cards with strands on each head, which lie over the painted
 * hair. They come in a file of their own when the campus is there, and replace the few large cards that do from further away.
 */

/** Up to where the strands are drawn, in metres. */
export const FINE_RANGE = 6;

export class FineHair {
  private readonly looks = new Map<string, Mesh>();
  readonly material: Material;

  constructor({ scene }: GLTF) {
    scene.updateMatrixWorld(true);
    scene.traverse((o) => {
      const found = /^Hair_([a-z]+\d+)$/.exec(o.name);
      if (found && isMesh(o)) this.looks.set(found[1], unpacked(o, found[1]));
    });
    const [first] = this.looks.values();
    if (!first) throw new Error('There is no hair in this file.');
    this.material = materialsOf(first)[0];
    // Cards turn away along the outline, where the strands would melt into one.
    const { map } = this.material as MeshStandardMaterial;
    if (map) map.anisotropy = 4;
    dressStrands(this.material);
  }

  /** The strands of a look on the skeleton that moves `part` of the same head. */
  on(look: string, part: SkinnedMesh): SkinnedMesh | null {
    const mesh = this.looks.get(look);
    if (!mesh) return null;
    const { bones: names = [] } = mesh.userData as { bones?: string[] };
    const { bones } = part.skeleton;
    const to = names.map((name) => Math.max(0, bones.findIndex((b) => b.name === name)));
    const geometry = shareOf(mesh.geometry);
    const old = geometry.getAttribute('skinIndex');
    const index = new Uint8Array(old.count * 4);
    for (let i = 0; i < old.count; i++) for (let k = 0; k < 4; k++) index[i * 4 + k] = to[old.getComponent(i, k)] ?? 0;
    geometry.setAttribute('skinIndex', new BufferAttribute(index, 4));
    const copy = part.clone(false);
    copy.name = mesh.name;
    copy.geometry = geometry;
    copy.material = this.material;
    // The hair that is painted on the head casts the shadow for both.
    copy.castShadow = false;
    copy.receiveShadow = true;
    copy.frustumCulled = false;
    return copy;
  }

  dispose(): void {
    for (const { geometry } of this.looks.values()) geometry.dispose();
    this.material.dispose();
  }
}

/** Boys with short hair: a sideburn is stubble and painted. The few small cards on it looked like pieces of tape. */
const SHORT = new Set(['m1', 'm2', 'm3', 'm5', 'm6']);

/** Small cards that lie by themselves on bare skin. `rows`: how many pairs of points, `down`: metres below the crown, `ahead`: metres in front of the neck. */
export const isStray = (look: string, rows: number, down: number, ahead: number): boolean =>
  (SHORT.has(look) && rows <= 3 && down > 0.112 && ahead > 0.045) || (look === 'f1' && rows <= 5 && down > 0.235 && ahead > 0.018);

/** Packed places are small whole numbers, which the node brings to size. A skeleton knows nothing of that node. */
function unpacked(mesh: Mesh, look: string): Mesh {
  const at = mesh.geometry.getAttribute('position');
  const places = new Float32Array(at.count * 3);
  for (let i = 0; i < at.count; i++) places.set([at.getX(i), at.getY(i), at.getZ(i)], i * 3);
  mesh.geometry.setAttribute('position', new BufferAttribute(places, 3));
  mesh.geometry.getAttribute('position').applyMatrix4(mesh.matrixWorld);
  const { rows = '' } = mesh.userData as { rows?: string };
  mesh.geometry.setIndex(new BufferAttribute(cards(rows, at.count, strays(look, rows, mesh.geometry.getAttribute('position').array)), 1));
  mesh.geometry.setAttribute('strand', new BufferAttribute(ways(rows, mesh.geometry.getAttribute('position').array), 3, true));
  return mesh;
}

/** The numbers of the cards to leave out. */
function strays(look: string, rows: string, at: ArrayLike<number>): Set<number> {
  const out = new Set<number>();
  let crown = -Infinity;
  for (let i = 1; i < at.length; i += 3) crown = Math.max(crown, at[i]);
  let from = 0;
  [...rows].forEach((letter, card) => {
    const n = 2 * parseInt(letter, 36);
    const mean = (axis: number): number => Array.from({ length: n }, (_, i) => at[(from + i) * 3 + axis]).reduce((a, b) => a + b, 0) / n;
    if (isStray(look, n / 2, crown - mean(1), mean(2))) out.add(card);
    from += n;
  });
  return out;
}

/** The triangles of cards whose points lie down one side and up the other. `rows`: how many pairs each card has, in one letter (base 36). */
export function cards(rows: string, points: number, without: ReadonlySet<number> = new Set()): Uint16Array {
  const out: number[] = [];
  let from = 0;
  let card = 0;
  for (const letter of rows) {
    const m = parseInt(letter, 36);
    const end = from + 2 * m - 1;
    if (!without.has(card++)) for (let i = 0; i < m - 1; i++) out.push(from + i, from + i + 1, end - i, end - i, from + i + 1, end - i - 1);
    from += 2 * m;
  }
  if (from !== points) throw new Error('The cards of the hair do not fit its points.');
  return new Uint16Array(out);
}

function shareOf(geometry: BufferGeometry): BufferGeometry {
  const out = new (geometry.constructor as new () => BufferGeometry)();
  out.setIndex(geometry.index);
  for (const [name, attribute] of Object.entries(geometry.attributes)) out.setAttribute(name, attribute);
  return out;
}

/** Where each point's strand is heading: from the row before it to the row after it. */
function ways(rows: string, at: ArrayLike<number>): Int8Array {
  const out = new Int8Array(at.length);
  let from = 0;
  for (const letter of rows) {
    const m = parseInt(letter, 36);
    for (const down of [true, false]) {
      const point = (row: number): number => 3 * (down ? from + row : from + 2 * m - 1 - row);
      for (let row = 0; row < m; row++) {
        const [a, b] = [point(Math.max(0, row - 1)), point(Math.min(m - 1, row + 1))];
        const way = [0, 1, 2].map((k) => at[b + k] - at[a + k]);
        const length = Math.hypot(...way) || 1;
        way.forEach((v, k) => (out[point(row) + k] = Math.round((v / length) * 127)));
      }
    }
    from += 2 * m;
  }
  return out;
}

const STRANDS = /^HAIR_STRANDS/;
export const isStrands = (m: Material): boolean => STRANDS.test(m.name);

/** Black hair is a very dark brown, and the sky gets into it. Painted hair and strands get the same, so that one can lie over the other. */
export const HAIR_TONE = 'diffuseColor.rgb = diffuseColor.rgb * vec3( 1.22, 1.09, 0.98 ) + vec3( 0.0056, 0.0042, 0.0034 );';

/**
 * Hair keeps its own brown in every light: times a red sun it was the colour of wine, below a blue sky it was ink. Then comes the sky as it lies on the crown,
 * one broad soft band that bends with the strands. Without it hair in the shade is a black hole. Needs strandWay and strandLight.
 */
export const HAIR_CALM = /* glsl */ `
{
  const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
  reflectedLight.directDiffuse = mix( reflectedLight.directDiffuse, dot( reflectedLight.directDiffuse, LUMA ) * vec3( 1.30, 0.96, 0.74 ), 0.80 );
#if NUM_DIR_LIGHTS > 0
  // Below lamps black hair stays black. Only its shine is warm.
  reflectedLight.directDiffuse *= mix( 0.50, 1.0, smoothstep( 0.3, 1.2, directionalLights[ 0 ].color.r ) );
#endif
  // Locks lie at different heights, so some get less light than their neighbours.
  reflectedLight.directDiffuse *= 0.55 + 0.60 * smoothstep( 0.20, 1.0, strandLight );
  reflectedLight.directSpecular = mix( reflectedLight.directSpecular, dot( reflectedLight.directSpecular, LUMA ) * vec3( 1.14, 0.98, 0.84 ), 0.65 ) * 0.8;
#if NUM_DIR_LIGHTS > 0
  reflectedLight.directSpecular *= mix( 0.65, 1.0, smoothstep( 0.3, 1.2, directionalLights[ 0 ].color.r ) );
#endif
  vec3 up = viewMatrix[ 1 ].xyz;
  // As on skin: the camera opens up in the shade, see skin.ts.
  reflectedLight.indirectDiffuse *= 1.2 + 1.2 * skinCover;
  float open = dot( reflectedLight.indirectDiffuse, LUMA ) / max( dot( diffuseColor.rgb, LUMA ), 0.002 );
  float across = dot( normalize( strandWay + normal * 0.12 ), normalize( up + 0.9 * normalize( vViewPosition ) ) );
  float band = pow( max( 0.0, 1.0 - across * across ), 5.0 ) * saturate( 0.45 + 0.55 * dot( normal, up ) );
  reflectedLight.indirectDiffuse = mix( reflectedLight.indirectDiffuse, dot( reflectedLight.indirectDiffuse, LUMA ) * vec3( 1.18, 0.98, 0.84 ), 0.75 );
  reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, dot( reflectedLight.indirectSpecular, LUMA ) * vec3( 1.05, 1.0, 0.94 ), 0.8 );
  reflectedLight.indirectSpecular += open * ( 0.35 + 0.65 * smoothstep( 0.25, 1.05, strandLight ) ) * ( 0.0022 + 0.021 * band ) * vec3( 1.03, 1.0, 0.97 );
}`;

/** The light on hair, for strands and for the painted hair between them: where they differed, every gap between two cards was a black chip. */
export const HAIR_LIGHT = /* glsl */ `
vec3 strandWay = vec3( 0.0, - 1.0, 0.0 );
float strandLight = 0.5;
vec3 strandShine( const in vec3 halfway, const in vec3 tint, const in vec3 normal ) {
  // Two rings: what the outside of a hair mirrors, and further towards the tips what has been through it.
  float a = dot( normalize( strandWay - normal * 0.10 ), halfway ), b = dot( normalize( strandWay + normal * 0.16 ), halfway );
  // Broad and soft: washed hair has one band of light that all strands share, not a spark on each lock.
  float streak = smoothstep( 0.25, 1.05, strandLight );
  return ( 0.34 + 0.66 * streak ) * ( vec3( 0.019, 0.0178, 0.0165 ) * pow( max( 0.0, 1.0 - a * a ), 20.0 ) + min( tint, vec3( 0.021, 0.0165, 0.0135 ) ) * 1.35 * pow( max( 0.0, 1.0 - b * b ), 9.0 ) );
}
void RE_Direct_Strands( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  float facing = dot( geometryNormal, directLight.direction ), along = dot( strandWay, directLight.direction );
  float round = sqrt( max( 0.0, 1.0 - along * along ) ), lit = saturate( ( facing + 0.30 ) / 1.30 );
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert( material.diffuseColor ) * mix( saturate( facing ), round * lit, 0.6 );
  // The sun behind thin ends comes through them, brown.
  reflectedLight.directDiffuse += directLight.color * material.diffuseColor * vec3( 1.15, 1.0, 0.85 ) * 0.4 * pow( saturate( - dot( geometryViewDir, directLight.direction ) ), 3.0 ) * round;
  reflectedLight.directSpecular += directLight.color * lit * round * strandShine( normalize( directLight.direction + geometryViewDir ), material.diffuseColor, geometryNormal );
}
`;
const PARS = `#include <lights_physical_pars_fragment>${HAIR_LIGHT}
#undef RE_Direct
#define RE_Direct RE_Direct_Strands`;

const VERTEX_PARS = /* glsl */ `
attribute vec3 strand;
varying vec3 vStrand;
`;
/** Along each strand, from root to tip, turned by the bones as the normal is. */
const WAY = /* glsl */ `#include <defaultnormal_vertex>
{
  vec3 way = strand;
#ifdef CROWD_POSES
  way = mat3( pose ) * ( mannerSpin * way );
#elif defined( USE_SKINNING )
  way = ( skinMatrix * vec4( way, 0.0 ) ).xyz;
#endif
#ifdef USE_INSTANCING
  way = mat3( instanceMatrix ) * way;
#endif
  vStrand = mat3( modelViewMatrix ) * way;
}`;
const NORMAL = /* glsl */ `#include <normal_fragment_begin>
#ifdef DOUBLE_SIDED
  normal *= faceDirection; // Both sides of a card belong to the outside of the head.
#endif
strandWay = normalize( vStrand + vec3( 0.0, - 1e-4, 0.0 ) );`;

const EDGE = /* glsl */ `
float blurred = 0.0;
{
  // Further away the picture mixes strands with the gaps between them. They get thicker there, or the hair would thin out.
  vec2 size = vec2( textureSize( map, 0 ) );
  vec2 dx = dFdx( vMapUv * size ), dy = dFdy( vMapUv * size );
  float level = max( 0.0, 0.5 * log2( max( dot( dx, dx ), dot( dy, dy ) ) ) );
  // From here on a strand is thinner than a pixel. It covers a part of it then, and is no black dot.
  blurred = smoothstep( 0.2, 1.8, level );
  diffuseColor.a *= 1.0 + 0.16 * min( level, 4.0 );
}
// Roots are never seen side by side in a row: on the skin before the hair line they were dark crumbs.
diffuseColor.a *= smoothstep( 0.0, 0.16, vMapUv.y );
#ifdef ALPHA_TO_COVERAGE
  diffuseColor.a = mix( clamp( ( diffuseColor.a - 0.36 ) / max( fwidth( diffuseColor.a ), 0.0001 ) + 0.5, 0.0, 1.0 ), smoothstep( 0.26, 0.98, diffuseColor.a ), blurred );
  if ( diffuseColor.a < 0.125 ) discard;
#else
  #include <alphatest_fragment>
#endif`;

/** The alpha of a material tells how many samples of a pixel it covers, and never gets into the picture itself. */
export function coverSamples(material: Material): void {
  material.alphaToCoverage = true;
  material.blending = CustomBlending;
  material.blendSrc = OneFactor;
  material.blendDst = ZeroFactor;
  material.blendSrcAlpha = ZeroFactor;
  material.blendDstAlpha = OneFactor;
}

/** Hair in single strands. Copies of the material need this again. */
export function dressStrands(material: Material): void {
  coverSamples(material);
  material.onBeforeCompile = (shader) => {
    // The colour comes as a square root.
    shader.vertexShader = VERTEX_PARS + shader.vertexShader.replace('#include <defaultnormal_vertex>', WAY).replace('#include <color_vertex>', '#include <color_vertex>\n#ifdef USE_COLOR\nvColor.rgb *= vColor.rgb;\n#endif');
    shader.fragmentShader = `#define SKIN_COVER\nfloat skinCover = 0.0;\nvarying vec3 vStrand;\n${shader.fragmentShader}`
      .replace('#include <lights_physical_pars_fragment>', PARS)
      .replace('#include <map_fragment>', '#include <map_fragment>\nstrandLight = texture2D( map, vMapUv ).r * 1.6;')
      .replace('#include <color_fragment>', `#include <color_fragment>\n${HAIR_TONE}`)
      .replace('#include <alphatest_fragment>', EDGE)
      .replace('#include <normal_fragment_begin>', NORMAL)
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectSpecular *= 0.24 + 0.36 * strandLight;' + HAIR_CALM);
  };
  material.customProgramCacheKey = () => 'strands';
}

/** Puts the strands on somebody who walks about. They share the bones of the hair they replace. */
export function strandsFor(root: Object3D, fine: FineHair): { fine: SkinnedMesh; plain: Mesh[] } | null {
  let skin: SkinnedMesh | null = null;
  const plain: Mesh[] = [];
  root.traverse((o) => {
    if (!isMesh(o)) return;
    const { name } = materialsOf(o)[0];
    if (/^SKIN_[fm]\d+$/.test(name)) skin = o as SkinnedMesh;
    else if (/^HAIR_[fm]\d+$/.test(name)) plain.push(o);
  });
  if (!skin) return null;
  const head = skin as SkinnedMesh;
  const made = fine.on(materialsOf(head)[0].name.slice('SKIN_'.length), head);
  if (!made) return null;
  head.parent?.add(made);
  return { fine: made, plain };
}
