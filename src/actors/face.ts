import type { Material, WebGLProgramParametersWithUniforms } from 'three';

/*
 * Life in a face, for any number of people at no cost for the processor. blender/photo_faces.py found out for every point of a head where
 * the muscles pull it when somebody blinks, opens the mouth, smiles or lifts the brows. The graphics card adds these ways up, each person
 * in a rhythm of their own. Skin lets light in: it comes out again a little further on, red furthest, so shadows end in a warm seam.
 */

/** Seconds since the start, for all faces. */
export const faceTime = { value: 0 };

/** Added to the shade of a person in a crowd: tells the shader what the face does. */
export const TALKS = 2;
export const SMILES = 4;
/** Moves freely: looks around and sways a little. */
export const LOOSE = 8;
/** Lets the arms hang, so they may hang in another way. */
export const HANGS = 16;
/** Somebody on a chair has put the school bag down. */
export const SITS = 32;
/** So many times this: the place in `TONES` of the look whose head somebody has. */
export const HEADS = 64;

/** What one person's face does, 0 to 1 each. `seed` sets the rhythm. */
export interface Mood {
  seed: number;
  talk: number;
  smile: number;
}

const VERTEX_PARS = /* glsl */ `
attribute vec4 _face_a;
attribute vec4 _face_b;
uniform float uFaceTime;
uniform vec3 uFaceMood; // seed, talk, smile
varying vec2 vGaze;
float faceHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
/** One short pulse in each span of time, at another moment every time. */
float faceBlink( float seed, float t ) {
  float span = 2.6 + 2.8 * faceHash( seed + 0.7 ), n = floor( t / span + seed ), at = fract( t / span + seed ) * span - span * 0.7 * faceHash( n + seed * 31.0 );
  // Shuts in a tenth of a second and opens in two.
  float shut = smoothstep( 0.0, 0.07, at ) * ( 1.0 - smoothstep( 0.10, 0.26, at ) );
  at -= 0.34;
  return max( shut, step( faceHash( n * 1.7 + seed ), 0.18 ) * smoothstep( 0.0, 0.07, at ) * ( 1.0 - smoothstep( 0.10, 0.24, at ) ) );
}
`;
const vertexMain = (mood: string): string => /* glsl */ `#include <begin_vertex>
{
  vec3 mood = ${mood};
  float seed = fract( mood.x ), t = uFaceTime + seed * 97.0;
  float words = smoothstep( -0.25, 0.35, sin( t * 1.1 + seed * 40.0 ) + 0.5 * sin( t * 0.63 ) );
  // Words part the lips by a few millimetres. Wider, the dark inside looks like a hole. The jaw of the clips stays shut, see calmJaw().
  float mouth = 0.6 * mood.y * words * ( 0.10 + 0.55 * abs( sin( t * 7.3 ) * sin( t * 3.1 + 1.0 ) ) + 0.35 * abs( sin( t * 11.9 + seed * 9.0 ) ) );
  // Nobody holds one face: a hint of a smile comes and goes.
  float smile = clamp( 0.10 + 0.45 * faceHash( seed + 3.1 ) + 0.18 * sin( t * 0.31 + seed * 20.0 ) + mood.z * 0.75, 0.0, 1.15 ) * ( 1.0 - 0.45 * mouth );
  float brow = 0.35 * sin( t * 0.43 + seed * 11.0 ) * sin( t * 0.19 ) + 0.5 * mood.y * words * smoothstep( 0.55, 1.0, sin( t * 1.7 ) );
  float n = floor( t * 0.55 + seed );
  vGaze = ( vec2( faceHash( n + seed ), faceHash( n + seed + 5.0 ) ) - 0.5 ) * vec2( 0.0115, 0.0055 ) * step( 0.35, faceHash( n * 3.0 + seed ) );
  // The lid follows the eye downwards.
  float lid = clamp( faceBlink( seed, t ) + max( vGaze.y, 0.0 ) * 30.0, 0.0, 1.0 );
  transformed += 0.02 * ( vec3( 0.0, _face_a.xy ) * lid + vec3( 0.0, _face_a.zw ) * mouth + _face_b.xyz * smile + vec3( 0.0, _face_b.w * brow, 0.0 ) );
}`;

const FRAGMENT_PARS = /* glsl */ `
varying vec2 vGaze;
float skinCell( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float skinGrain( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( skinCell( i ), skinCell( i + vec2( 1.0, 0.0 ) ), f.x ), mix( skinCell( i + vec2( 0.0, 1.0 ) ), skinCell( i + 1.0 ), f.x ), f.y );
}
`;
/** The iris wanders over the ball: both eyes read the same round part of the picture. */
const GAZE = /* glsl */ `#include <map_fragment>
#ifdef USE_MAP
  float eyeBall = 1.0 - smoothstep( 0.036, 0.044, length( vMapUv - vec2( 0.2647, 0.9307 ) ) );
  if ( eyeBall > 0.0 ) diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * texture2D( map, vMapUv - vGaze * eyeBall ).rgb * vec3( 0.80, 0.76, 0.74 ), eyeBall ); // The lids shade the ball, so its white is never white.
#endif`;
/**
 * Blood shows through living skin in patches a finger wide, more in some than in others, and a cheek is never one colour. Lips have fine lines from top to
 * bottom and are a little moist.
 */
const TONE = /* glsl */ `#include <roughnessmap_fragment>
float lipShare = 0.0;
#ifdef USE_MAP
{
  float flesh = step( 0.24, roughnessFactor ) * step( roughnessFactor, 0.62 );
  float red = ( diffuseColor.r - diffuseColor.g ) / max( diffuseColor.r, 0.02 );
  float patches = skinGrain( vMapUv * 26.0 ) + 0.6 * skinGrain( vMapUv * 61.0 ) - 0.8;
  float spots = skinGrain( vMapUv * 170.0 ) - 0.5;
  diffuseColor.rgb *= 1.0 + flesh * ( vec3( 0.035, -0.055, -0.050 ) * patches - 0.045 * spots );
  lipShare = flesh * smoothstep( 0.49, 0.58, red ) * step( 0.36, vMapUv.y ) * step( vMapUv.y, 0.46 ) * ( 1.0 - smoothstep( 0.06, 0.09, abs( vMapUv.x - 0.5 ) ) );
  float lines = skinGrain( vec2( vMapUv.x * 620.0, vMapUv.y * 34.0 ) );
  diffuseColor.rgb *= 1.0 - 0.16 * lipShare * smoothstep( 0.45, 0.9, lines ) * ( 1.0 - smoothstep( 0.4, 1.0, fwidth( vMapUv.x * 620.0 ) ) );
  roughnessFactor = mix( roughnessFactor, 0.40 + 0.16 * lines, lipShare * 0.7 );
}
#endif`;
/** Pores and fine lines, only as long as they are larger than a pixel. */
const PORES = /* glsl */ `#include <normal_fragment_maps>
#ifdef USE_MAP
{
  vec2 grainAt = vMapUv * 380.0;
  float grainShare = ( 1.0 - smoothstep( 0.35, 0.9, max( length( dFdx( grainAt ) ), length( dFdy( grainAt ) ) ) ) ) * step( 0.24, roughnessFactor ) * step( roughnessFactor, 0.62 );
  if ( grainShare > 0.0 ) {
    float g = skinGrain( grainAt ) + 0.5 * skinGrain( grainAt * 2.3 );
    vec2 slope = vec2( skinGrain( grainAt + vec2( 0.35, 0.0 ) ) + 0.5 * skinGrain( ( grainAt + vec2( 0.35, 0.0 ) ) * 2.3 ), skinGrain( grainAt + vec2( 0.0, 0.35 ) ) + 0.5 * skinGrain( ( grainAt + vec2( 0.0, 0.35 ) ) * 2.3 ) ) - g;
    vec3 across = normalize( cross( normal, vec3( 0.0, 1.0, 0.02 ) ) );
    normal = normalize( normal + ( across * slope.x + cross( normal, across ) * slope.y ) * 0.14 * grainShare );
    roughnessFactor = clamp( roughnessFactor + ( g - 0.75 ) * 0.12 * grainShare, 0.05, 1.0 );
  }
}
#endif`;
/** The painted hair shines as little as the strands on it, and the inside of the mouth gets hardly any light. The picture of roughness tells both. */
const DARK = /* glsl */ `#include <aomap_fragment>
{
  // Brows and lashes are matt as well: on something that dark any shine looks grey.
  float faceHair = max( smoothstep( 0.52, 0.80, roughnessFactor ), step( 0.24, roughnessFactor ) * ( 1.0 - smoothstep( 0.015, 0.075, diffuseColor.g ) ) ), faceMouth = step( 0.895, roughnessFactor );
  reflectedLight.directSpecular *= mix( 1.0, 0.22, faceHair ) * ( 1.0 - faceMouth );
  // Pores swallow most of what a smooth cheek would mirror.
  reflectedLight.indirectSpecular *= 0.62;
  reflectedLight.indirectSpecular *= mix( 1.0, 0.35, faceHair ) * ( 1.0 - faceMouth );
  reflectedLight.directDiffuse *= 1.0 - 0.45 * faceMouth;
  reflectedLight.indirectDiffuse *= 1.0 - 0.25 * faceMouth;
}`;
const SKIN_LIGHT = /* glsl */ `#include <lights_physical_pars_fragment>
void RE_Direct_Skin( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  ReflectedLight own = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
  RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own );
  if ( material.roughness > 0.24 && material.roughness < 0.7 ) {
    float facing = dot( geometryNormal, directLight.direction );
    const vec3 spread = vec3( 0.36, 0.14, 0.07 );
    own.directDiffuse = directLight.color * saturate( ( facing + spread ) / ( ( 1.0 + spread ) * ( 1.0 + spread * 0.5 ) ) ) * BRDF_Lambert( material.diffuseColor ) * 0.97;
    // A thin film of oil shines sharper than the skin below it.
    PhysicalMaterial film = material;
    film.roughness = material.roughness * 0.58;
    own.directSpecular = own.directSpecular * 0.42 + 0.065 * saturate( facing ) * directLight.color * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, film );
  }
  reflectedLight.directDiffuse += own.directDiffuse;
  reflectedLight.directSpecular += own.directSpecular;
}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin`;

/**
 * Brings a photographed head to life. `mood`: one person's own, or null in a crowd, where the shade of each copy in `aPose` and its place
 * say the same. Materials without the ways of a face are left alone.
 */
export function dressFace(material: Material, mood: Mood | null): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  const skin = /^skin/i.test(material.name);
  const uniform = { get value(): number[] { return mood ? [mood.seed, mood.talk, mood.smile] : [0, 0, 0]; } };
  material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
    before.call(material, shader, renderer);
    shader.uniforms.uFaceTime = faceTime;
    shader.uniforms.uFaceMood = uniform;
    const from = mood ? 'uFaceMood' : `vec3( faceHash( instanceMatrix[ 3 ].x * 1.7 + instanceMatrix[ 3 ].z ), mod( floor( aPose.w / ${TALKS}.0 ), 2.0 ), mod( floor( aPose.w / ${SMILES}.0 ), 2.0 ) )`;
    shader.vertexShader = VERTEX_PARS + shader.vertexShader.replace('#include <begin_vertex>', vertexMain(from));
    if (!skin) return;
    shader.fragmentShader = (FRAGMENT_PARS + shader.fragmentShader)
      .replace('#include <map_fragment>', GAZE)
      .replace('#include <roughnessmap_fragment>', TONE)
      .replace('#include <normal_fragment_maps>', PORES)
      .replace('#include <aomap_fragment>', DARK)
      .replace('#include <lights_physical_pars_fragment>', SKIN_LIGHT);
  };
  material.customProgramCacheKey = () => `${key}|face-${mood ? 'one' : 'many'}-${skin}`;
  material.needsUpdate = true;
}

export const hasFace = (geometry: { attributes: object }): boolean => '_face_a' in geometry.attributes;
