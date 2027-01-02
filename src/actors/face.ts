import type { Material, Texture, WebGLProgramParametersWithUniforms } from 'three';
import { EYE_COLOUR, EYE_DIRECT, EYE_FRAGMENT_PARS, EYE_NORMAL, EYE_ROUGH, EYE_SKY, EYE_VERTEX_PARS, eyeVertex, LID, widen } from './eyes';
import { HAIR_CALM, HAIR_LIGHT, HAIR_TONE } from './fine-hair';
import { MARK, SKIN_DIRECT, SKIN_PARS, skinUniforms } from './skin';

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
float faceHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
${EYE_VERTEX_PARS}`;
const vertexMain = (mood: string): string => /* glsl */ `#include <begin_vertex>
{
  vec3 mood = ${mood};
  float seed = fract( mood.x ), t = uFaceTime + seed * 97.0;
  float words = smoothstep( -0.25, 0.35, sin( t * 1.1 + seed * 40.0 ) + 0.5 * sin( t * 0.63 ) );
  // Words part the lips by a few millimetres. Wider, the dark inside looks like a hole. The jaw of the clips stays shut, see calmJaw().
  float mouth = 0.85 * mood.y * words * ( 0.10 + 0.55 * abs( sin( t * 7.3 ) * sin( t * 3.1 + 1.0 ) ) + 0.35 * abs( sin( t * 11.9 + seed * 9.0 ) ) );
  // Lips that rest are closed. Words are wide or round in turn, and a round one draws the corners in and the lips forward.
  float speaks = mood.y * words, round = speaks * smoothstep( -0.2, 0.9, sin( t * 5.3 + seed * 17.0 ) * sin( t * 2.3 ) + 0.4 * sin( t * 8.1 ) );
  mouth -= 0.045 * ( 1.0 - smoothstep( 0.0, 0.10, mouth ) );
  // Nobody holds one face: a hint of a smile comes and goes.
  float smile = clamp( 0.10 + 0.45 * faceHash( seed + 3.1 ) + 0.18 * sin( t * 0.31 + seed * 20.0 ) + mood.z * 0.75, 0.0, 1.15 ) * ( 1.0 - 0.60 * speaks );
  float brow = 0.35 * sin( t * 0.43 + seed * 11.0 ) * sin( t * 0.19 ) + 0.5 * mood.y * words * smoothstep( 0.55, 1.0, sin( t * 1.7 ) );
${eyeVertex('mood.y')}
  // Who smiles does it with the eyes as well: the lower lids come up.
  if ( _face_a.x > 0.0 ) lid = max( lid, 0.0 ) + 0.38 * smile * ( 1.0 - clamp( lid, 0.0, 1.0 ) );
  #ifdef USE_MAP
    vec2 lips = vec2( ( vMapUv.x - 0.5 ) / 0.085, ( vMapUv.y - 0.411 ) / 0.040 );
    float near = vMapUv.x > 0.3 && vMapUv.x < 0.7 ? exp( - dot( lips, lips ) ) : 0.0;
    transformed += near * vec3( - position.x * 0.30 * round, 0.0006 * max( mouth, 0.0 ), 0.0024 * round );
  #endif
  transformed += 0.02 * ( vec3( 0.0, _face_a.xy ) * lid + vec3( 0.0, _face_a.zw ) * mouth + _face_b.xyz * smile + vec3( 0.0, _face_b.w * brow, 0.0 ) );
}`;

const FRAGMENT_PARS = /* glsl */ `
uniform sampler2D tFaceWas;
uniform float uFaceWas;
bool faceHairy = false;

float skinCell( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float skinGrain( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( skinCell( i ), skinCell( i + vec2( 1.0, 0.0 ) ), f.x ), mix( skinCell( i + vec2( 0.0, 1.0 ) ), skinCell( i + 1.0 ), f.x ), f.y );
}
${SKIN_PARS}${EYE_FRAGMENT_PARS}`;
const GAZE = `#include <map_fragment>
#ifdef USE_MAP
  // A finer picture takes over softly, see close-faces.ts.
  if ( uFaceWas > 0.0 ) diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * texture2D( tFaceWas, vMapUv ).rgb, uFaceWas );
#endif
${EYE_COLOUR}`;
/** The picture a face had until now, and how much of it is still seen. */
export interface Fade {
  map: { value: Texture | null };
  share: { value: number };
}
const fades = new WeakMap<Material, Fade>();
export function fadeOf(material: Material): Fade {
  const fade = fades.get(material) ?? { map: { value: null }, share: { value: 0 } };
  fades.set(material, fade);
  return fade;
}
/** A head picture is 0.6 metres wide on the skin. */
const METRES = 0.606;
/**
 * Where on a face this point is. All heads are laid out alike: the nose ends at (0.50, 0.345), the lips lie at 0.41, the ears at 0.243 and 0.757. Forehead,
 * nose and chin are oily, cheeks, nose and ears are full of blood, pores are largest on and beside the nose, and a forehead has lines across.
 */
const TONE = /* glsl */ `#include <roughnessmap_fragment>
#ifdef USE_MAP
float headPixel = max( length( dFdx( vMapUv ) ), length( dFdy( vMapUv ) ) );
if ( roughnessFactor > 0.62 && roughnessFactor < 0.895 && ( vMapUv.y < 0.60 || vMapUv.x > 0.62 ) ) {
  // The picture of roughness knows one border. Skin that shows between hairs along it is skin.
  float hairy = 1.0 - smoothstep( 0.030, 0.075, diffuseColor.g );
  if ( hairy < 0.5 ) roughnessFactor = 0.47;
  else {
    strandLight = clamp( 0.40 + 4.0 * dot( diffuseColor.rgb, vec3( 0.3333 ) ), 0.4, 0.62 );
    diffuseColor.rgb *= mix( 0.84, 0.48, smoothstep( 0.012, 0.045, diffuseColor.g ) );
    ${HAIR_TONE}
    faceHairy = true;
  }
  // Hair that is part of the shape of a head ends in single hairs along its outline, not like a helmet.
  float turned = abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ), near = 1.0 - smoothstep( 3.5, 5.5, vViewPosition.z );
  // Gaps smaller than a pixel would only be loose dots.
  near *= 1.0 - smoothstep( 0.35, 0.9, 620.0 * headPixel );
  if ( faceHairy && near * ( 1.0 - smoothstep( 0.02, 0.20, turned ) ) > 0.15 + 0.85 * skinGrain( vMapUv * vec2( 620.0, 70.0 ) ) ) discard;
}
// Teeth and tongue are lit by what the lips let in. Without that an open mouth is a black slot.
if ( roughnessFactor >= 0.895 ) diffuseColor.rgb *= 1.0 + 1.4 * smoothstep( 0.02, 0.16, diffuseColor.g );
{
  float browHair = 1.0 - smoothstep( 0.018, 0.085, diffuseColor.g );
  skinShare = step( 0.24, roughnessFactor ) * step( roughnessFactor, 0.62 );
  vec2 at = vMapUv * ${METRES}, dx = dFdx( at ), dy = dFdy( at ), c = vec2( abs( vMapUv.x - 0.5 ), vMapUv.y );
  // The throat of the boys has a place of its own at the lower right.
  if ( skinShare > 0.0 && ( c.y < 0.72 || vMapUv.x > 0.59 && c.y > 0.79 ) ) {
    float red = ( diffuseColor.r - diffuseColor.g ) / max( diffuseColor.r, 0.02 );
    lipShare = smoothstep( 0.42, 0.54, red ) * step( 0.37, c.y ) * step( c.y, 0.45 ) * ( 1.0 - smoothstep( 0.055, 0.075, c.x ) );
    float nose = ( 1.0 - smoothstep( 0.014, 0.040, c.x ) ) * smoothstep( 0.24, 0.30, c.y ) * ( 1.0 - smoothstep( 0.355, 0.375, c.y ) );
    float cheek = exp( - dot( ( c - vec2( 0.105, 0.355 ) ) * vec2( 15.0, 17.0 ), ( c - vec2( 0.105, 0.355 ) ) * vec2( 15.0, 17.0 ) ) );
    float forehead = ( 1.0 - smoothstep( 0.05, 0.15, c.x ) ) * ( 1.0 - smoothstep( 0.20, 0.25, c.y ) );
    float chin = ( 1.0 - smoothstep( 0.02, 0.06, c.x ) ) * smoothstep( 0.435, 0.455, c.y ) * ( 1.0 - smoothstep( 0.475, 0.51, c.y ) );
    float ear = ( 1.0 - smoothstep( 0.022, 0.045, abs( c.x - 0.257 ) ) ) * smoothstep( 0.28, 0.31, c.y ) * ( 1.0 - smoothstep( 0.41, 0.43, c.y ) );
    float wing = smoothstep( 0.014, 0.026, c.x ) * ( 1.0 - smoothstep( 0.040, 0.050, c.x ) ) * smoothstep( 0.325, 0.34, c.y ) * ( 1.0 - smoothstep( 0.36, 0.37, c.y ) );
    skinOil = clamp( 0.58 * nose + 0.42 * forehead + 0.38 * chin + 0.12 * cheek, 0.0, 1.0 ) * ( 1.0 - browHair );
    skinThin = max( ear, 0.35 * wing );
    // Blood shows where skin is thin or out in the sun: cheeks, nose, ears, chin. A forehead is yellower, and jaw and eye sockets are cooler.
    float jaw = smoothstep( 0.40, 0.46, c.y ) * ( 1.0 - smoothstep( 0.50, 0.55, c.y ) ) * smoothstep( 0.045, 0.085, c.x ) * ( 1.0 - smoothstep( 0.19, 0.23, c.x ) );
    vec2 socket = ( c - vec2( 0.066, 0.300 ) ) * vec2( 20.0, 32.0 );
    float below = exp( - dot( socket, socket ) );
    vec3 flesh = vec3( 1.0 ) + vec3( 0.040, -0.085, -0.070 ) * ( cheek + 1.1 * nose + 0.5 * chin + 0.9 * ear ) + vec3( 0.010, 0.004, -0.045 ) * forehead
      + vec3( -0.030, -0.018, 0.010 ) * jaw + vec3( -0.075, -0.095, -0.050 ) * below;
    vec3 paint = diffuseColor.rgb * flesh;
    skinFlush = flesh;
    // Where no light gets in, in an ear or a nostril, what comes out went through flesh: dark red, never grey.
    float hollow = ( 1.0 - smoothstep( 0.02, 0.14, diffuseColor.g ) ) * max( ear, ( 1.0 - smoothstep( 0.030, 0.045, c.x ) ) * smoothstep( 0.335, 0.345, c.y ) * ( 1.0 - smoothstep( 0.365, 0.38, c.y ) ) );
    paint = mix( paint, max( paint, vec3( 0.085, 0.026, 0.016 ) ), hollow );
    roughnessFactor += 0.05 * ( 1.0 - skinOil ) - 0.04 * skinOil - 0.10 * lipShare;
    diffuseColor.rgb = mix( skinPaint( paint, at, dx, dy, vec4( skinOil, cheek + nose, 0.55 + 0.75 * nose + 0.55 * cheek + 0.2 * forehead, forehead ), roughnessFactor ), diffuseColor.rgb, browHair * ( 1.0 - hollow ) );
    roughnessFactor = clamp( roughnessFactor, 0.28, 0.69 );
  }
}
#endif${EYE_ROUGH}`;
const PORES = /* glsl */ `vec3 skinPlain = normal;
#include <normal_fragment_maps>
skinSoft = normalize( mix( skinPlain, normal, 0.5 ) );
normal = skinBend( normal, - vViewPosition );${EYE_NORMAL}`;
/** The painted hair shines as little as the strands on it, and the inside of the mouth gets hardly any light. The picture of roughness tells both. */
const DARK = /* glsl */ `#include <aomap_fragment>
{
  // Brows and lashes are matt as well: on something that dark any shine looks grey.
  float faceHair = max( smoothstep( 0.70, 0.82, roughnessFactor ), step( 0.24, roughnessFactor ) * ( 1.0 - smoothstep( 0.015, 0.075, diffuseColor.g ) ) ), faceMouth = step( 0.895, roughnessFactor );
  if ( faceHairy ) faceHair = 0.0;
  reflectedLight.directSpecular *= mix( 1.0, 0.22, faceHair ) * ( 1.0 - faceMouth );
  // Pores swallow most of what a smooth cheek would mirror.
  reflectedLight.indirectSpecular *= mix( 0.62, 0.42 + 0.20 * skinOil + 0.15 * lipShare, skinShare ) * ( 1.0 - skinPit );
  if ( faceHairy ) {
    vec3 down = - viewMatrix[ 1 ].xyz;
    strandWay = normalize( down - normal * dot( down, normal ) * 0.97 + vec3( 1e-3 ) );${HAIR_CALM}
  }
  if ( faceHairy ) reflectedLight.indirectSpecular *= 0.85; // strands: 0.30 + 0.45 of their light, at a rougher surface
  reflectedLight.indirectSpecular *= mix( 1.0, 0.35, faceHair ) * ( 1.0 - faceMouth );
  reflectedLight.directDiffuse *= 1.0 - 0.30 * faceMouth;
  reflectedLight.indirectDiffuse *= 1.0 - 0.25 * faceMouth;
  if ( skinShare > 0.0 ) reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb );
}${EYE_SKY}`;
const SKIN_LIGHT = /* glsl */ `#include <lights_physical_pars_fragment>
${SKIN_DIRECT}${HAIR_LIGHT}
void RE_Direct_Skin( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {${EYE_DIRECT}
  if ( skinShare > 0.0 ) {
    vec3 shine = reflectedLight.directSpecular;
    IncidentLight onSkin = directLight;
    // No light gets to a closed lid from behind the head, whatever the coarse shadow says.
    if ( eyeShut > 0.0 ) onSkin.color *= mix( 1.0, smoothstep( -0.05, 0.25, dot( directLight.direction, eyeFrame[ 2 ] ) ), smoothstep( 0.0, 0.2, eyeShut ) );
    skinDirect( onSkin, geometryNormal, geometryViewDir, material, reflectedLight );
    // The moist edge of the lid faces up, and a coarse shadow lets the sun through from behind the head.
    reflectedLight.directSpecular = mix( reflectedLight.directSpecular, mix( shine, reflectedLight.directSpecular, 0.6 * smoothstep( 0.05, 0.35, dot( directLight.direction, eyeFrame[ 2 ] ) ) ), eyeMoist );
  }
  else if ( faceHairy ) {
    vec3 down = - viewMatrix[ 1 ].xyz;
    strandWay = normalize( down - geometryNormal * dot( down, geometryNormal ) * 0.97 + vec3( 1e-3 ) );
    RE_Direct_Strands( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  } else RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin`;

/**
 * Brings a photographed head to life. `mood`: one person's own, or null in a crowd, where the shade of each copy in `aPose` and its place
 * say the same. Materials without the ways of a face are left alone.
 */
export function dressFace(material: Material, mood: Mood | null, lid = LID): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  const skin = /^skin/i.test(material.name);
  const uniform = { get value(): number[] { return mood ? [mood.seed, mood.talk, mood.smile] : [0, 0, 0]; } };
  material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
    before.call(material, shader, renderer);
    shader.uniforms.uFaceTime = faceTime;
    shader.uniforms.uFaceMood = uniform;
    shader.uniforms.uEyeLid = { value: lid };
    shader.uniforms.uEyeWiden = { value: widen(lid) };
    const from = mood ? 'uFaceMood' : `vec3( faceHash( instanceMatrix[ 3 ].x * 1.7 + instanceMatrix[ 3 ].z ), mod( floor( aPose.w / ${TALKS}.0 ), 2.0 ), mod( floor( aPose.w / ${SMILES}.0 ), 2.0 ) )`;
    shader.vertexShader = VERTEX_PARS + shader.vertexShader.replace('#include <begin_vertex>', vertexMain(from));
    if (!skin) return;
    Object.assign(shader.uniforms, skinUniforms(), { tFaceWas: fadeOf(material).map, uFaceWas: fadeOf(material).share });
    shader.fragmentShader = (FRAGMENT_PARS + shader.fragmentShader)
      .replace('#include <map_fragment>', GAZE)
      .replace('#include <roughnessmap_fragment>', TONE)
      .replace('#include <normal_fragment_maps>', PORES)
      .replace('#include <opaque_fragment>', MARK('skinShare > 0.0'))
      .replace('#include <aomap_fragment>', DARK)
      .replace('#include <lights_physical_pars_fragment>', SKIN_LIGHT);
  };
  material.customProgramCacheKey = () => `${key}|face-${mood ? 'one' : 'many'}-${skin}`;
  material.needsUpdate = true;
}

export const hasFace = (geometry: { attributes: object }): boolean => '_face_a' in geometry.attributes;
