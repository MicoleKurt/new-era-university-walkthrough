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

/** The tongue in the picture. Lower teeth lie to the left of it, upper ones to the right. */
const TONGUE = 'vMapUv.x > 0.0371 + 18.3 * pow2( vMapUv.y - 0.812 ) && vMapUv.x < 0.0984 - 10.0 * pow2( vMapUv.y - 0.812 ) && abs( vMapUv.y - 0.812 ) < 0.033';

const VERTEX_PARS = /* glsl */ `
attribute vec4 _face_a;
attribute vec4 _face_b;
uniform float uFaceTime;
uniform vec3 uFaceMood; // seed, talk, smile
/** Of the inside of the mouth. */
float faceBehind = 0.0;
float faceHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
/** One syllable: how far the lips part, and whether they are round (1) or wide (-1). */
vec2 faceSound( float n ) {
  float a = faceHash( n * 0.731 ), b = faceHash( n * 1.377 + 4.0 );
  return vec2( a < 0.20 ? 0.0 : 0.14 + 0.52 * pow( ( a - 0.20 ) / 0.80, 2.4 ), b > 0.70 ? ( b - 0.55 ) / 0.45 : b < 0.35 ? - ( 0.45 - b ) / 0.45 : 0.0 );
}
${EYE_VERTEX_PARS}`;
const vertexMain = (mood: string): string => /* glsl */ `#include <begin_vertex>
{
  vec3 mood = ${mood};
  float seed = fract( mood.x ), t = uFaceTime + seed * 97.0;
  float words = smoothstep( -0.25, 0.35, sin( t * 1.1 + seed * 40.0 ) + 0.5 * sin( t * 0.63 ) );
  // Words: four or five syllables a second. Most part the lips by a few millimetres, few by more, and some sounds need closed lips. A syllable
  // is wide, plain or round, and the lips are on the way to the next one all the time. The jaw of the clips stays shut, see calmJaw().
  float speaks = mood.y * words, beat = t * 4.4 + 0.35 * sin( t * 1.9 ) + seed * 31.0, syllable = floor( beat ), on = smoothstep( 0.05, 0.60, beat - syllable );
  vec2 was = faceSound( syllable - 1.0 + seed * 7.0 ), is = faceSound( syllable + seed * 7.0 );
  float mouth = speaks * mix( was.x, is.x, on ) * ( 1.0 - 0.30 * sin( 3.14159 * on ) ), shape = speaks * mix( was.y, is.y, on );
  float round = max( shape, 0.0 ), broad = max( - shape, 0.0 );
  // Lips that rest are closed.
  mouth -= 0.045 * ( 1.0 - smoothstep( 0.0, 0.10, mouth ) );
  // Nobody holds one face: a hint of a smile comes and goes.
  float smile = clamp( 0.10 + 0.45 * faceHash( seed + 3.1 ) + 0.18 * sin( t * 0.31 + seed * 20.0 ) + mood.z * 0.75, 0.0, 1.15 ) * ( 1.0 - 0.60 * speaks );
  // TEST
  float brow = 0.35 * sin( t * 0.43 + seed * 11.0 ) * sin( t * 0.19 ) + 0.5 * mood.y * words * smoothstep( 0.55, 1.0, sin( t * 1.7 ) );
${eyeVertex('mood.y')}
  // Who smiles does it with the eyes as well: the lower lids come up.
  if ( _face_a.x > 0.0 ) lid = max( lid, 0.0 ) + 0.38 * smile * ( 1.0 - clamp( lid, 0.0, 1.0 ) );
  #ifdef USE_MAP
    float aside = abs( vMapUv.x - 0.5 ), opens = mouth;
    bool behind = vMapUv.x < 0.205 && vMapUv.y > 0.62;
    vec2 lips = vec2( aside / 0.085, ( vMapUv.y - 0.411 ) / 0.040 );
    float near = aside < 0.2 && ( _face_a.w != 0.0 || _face_b.y != 0.0 || _face_b.z != 0.0 ) ? exp( - dot( lips, lips ) ) : 0.0;
    // Where the inside of the mouth is grown to the lips it goes with them, or daylight would come in beside the teeth.
    float rim = abs( vMapUv.y - 0.812 );
    if ( behind && vMapUv.x > 0.047 && vMapUv.x < 0.0925 && rim > 0.083 && rim < 0.124 && ( rim > 0.105 || vMapUv.x < 0.052 || vMapUv.x > 0.0845 ) ) near = exp( - pow2( position.x * 1.85 / 0.085 ) );
    // The lips part in the middle and hardly at the corners, and the upper one lifts a little. The chin below goes all the way.
    faceBehind = behind ? 1.0 : 0.0;
    float corner = smoothstep( 0.008, 0.0265, abs( position.x ) ) * ( behind ? 1.0 : aside < 0.07 ? smoothstep( 0.395, 0.404, vMapUv.y ) * ( 1.0 - smoothstep( 0.409, 0.432, vMapUv.y ) ) : 0.0 );
    opens *= 1.0 - 0.80 * corner;
    transformed += near * vec3( - position.x * ( 0.30 * round - 0.05 * broad ), 0.0011 * max( mouth, 0.0 ) * ( 1.0 - corner ), 0.0024 * round );
    // Cheeks rise and swell over a smile. Below them the skin is drawn in and down when the jaw drops.
    if ( near > 0.0 ) {
      vec2 high = vec2( ( aside - 0.088 ) / 0.040, ( vMapUv.y - 0.362 ) / 0.032 ), deep = vec2( ( aside - 0.085 ) / 0.035, ( vMapUv.y - 0.425 ) / 0.040 );
      transformed += exp( - dot( high, high ) ) * smile * vec3( 0.0, 0.0016, 0.0022 );
      transformed += exp( - dot( deep, deep ) ) * max( mouth, 0.0 ) * vec3( sign( position.x ) * -0.0030, -0.0022, 0.0 );
    }
    if ( aside < 0.2 && vMapUv.y > 0.325 ) vGaze.xz = vec2( smile, mouth );
    if ( ${TONGUE} ) {
      // The tongue stays up when the jaw goes down. Its rim is grown to the floor of the mouth.
      float free = smoothstep( 0.0005, 0.0045, vMapUv.x - 0.0371 - 18.3 * pow2( vMapUv.y - 0.812 ) ) * ( 1.0 - smoothstep( 0.0155, 0.0195, rim ) ) * ( 1.0 - smoothstep( 0.075, 0.090, vMapUv.x ) );
      transformed.y += free * ( 0.0105 * max( mouth, 0.0 ) + 0.0045 * smoothstep( 0.0, 0.22, mouth ) );
    }
    mouth = opens;
  #endif
  transformed += 0.02 * ( vec3( 0.0, _face_a.xy ) * lid + vec3( 0.0, _face_a.zw ) * ( _face_a.x < 0.0 ? 0.0 : mouth ) + _face_b.xyz * smile + vec3( 0.0, _face_b.w * brow, 0.0 ) );
}`;

/** The inside of the mouth touches the cheeks from behind and came through them in single dark points. It counts as 25 millimetres further away. */
const BEHIND = /* glsl */ `#include <project_vertex>
if ( faceBehind > 0.5 ) {
  vec4 further = projectionMatrix * ( mvPosition - vec4( 0.0, 0.0, 0.025, 0.0 ) );
  gl_Position.z = further.z / further.w * gl_Position.w;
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
  if ( hairy < 0.68 ) roughnessFactor = 0.47;
  else {
    strandLight = clamp( 0.40 + 4.0 * dot( diffuseColor.rgb, vec3( 0.3333 ) ), 0.4, 0.62 ) * ( 1.0 - 0.8 * smoothstep( 0.022, 0.044, diffuseColor.g ) );
    // Along the hair line the paint is half skin and keeps more of its tone.
    diffuseColor.rgb *= mix( mix( 0.84, 0.48, smoothstep( 0.012, 0.030, diffuseColor.g ) ), 0.60, smoothstep( 0.030, 0.045, diffuseColor.g ) );
    ${HAIR_TONE}
    faceHairy = true;
  }
  // Hair that is part of the shape of a head ends in single hairs along its outline, not like a helmet.
  float turned = abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ), near = 1.0 - smoothstep( 3.5, 5.5, vViewPosition.z );
  // Gaps smaller than a pixel would only be loose dots.
  near *= 1.0 - smoothstep( 0.35, 0.9, 620.0 * headPixel );
  if ( faceHairy && near * ( 1.0 - smoothstep( 0.02, 0.20, turned ) ) > 0.15 + 0.85 * skinGrain( vMapUv * vec2( 620.0, 70.0 ) ) ) discard;
}
// Behind the lips: teeth, dark to the sides, a tongue, and flesh that gets darker further in. Without light of their own an open mouth is a black slot.
if ( roughnessFactor >= 0.895 ) {
  float deep = abs( vMapUv.y - 0.812 );
  if ( ${TONGUE} ) diffuseColor.rgb = vec3( 0.235, 0.064, 0.058 ) * ( 1.0 - 0.80 * smoothstep( 0.040, 0.060, vMapUv.x ) ) * ( 1.0 - 0.72 * smoothstep( 0.006, 0.020, deep ) );
  else diffuseColor.rgb = mix( vec3( 0.150, 0.030, 0.026 ), min( diffuseColor.rgb * 2.0, vec3( 0.50, 0.44, 0.36 ) ) * ( 1.0 - 0.75 * smoothstep( 0.015, 0.060, deep ) ), smoothstep( 0.02, 0.11, diffuseColor.g ) );
}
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
    vec3 flesh = vec3( 1.0 ) + vec3( 0.040, -0.085, -0.070 ) * ( 0.85 * cheek + 0.55 * nose + 0.4 * chin + 0.9 * ear ) + vec3( 0.006, 0.003, -0.020 ) * forehead
      + vec3( -0.030, -0.018, 0.010 ) * jaw + vec3( -0.075, -0.095, -0.050 ) * below;
    vec3 paint = diffuseColor.rgb * flesh;
    skinFlush = flesh;
    // Where no light gets in, in an ear or a nostril, what comes out went through flesh: dark red, never grey.
    float hollow = ( 1.0 - smoothstep( 0.02, 0.14, diffuseColor.g ) ) * max( ear, ( 1.0 - smoothstep( 0.030, 0.045, c.x ) ) * smoothstep( 0.335, 0.345, c.y ) * ( 1.0 - smoothstep( 0.365, 0.38, c.y ) ) );
    paint = mix( paint, max( paint, vec3( 0.085, 0.026, 0.016 ) ), hollow );
    roughnessFactor += 0.05 * ( 1.0 - skinOil ) - 0.04 * skinOil - 0.10 * lipShare;
    diffuseColor.rgb = mix( skinPaint( paint, at, dx, dy, vec4( skinOil, cheek + nose, 0.55 + 0.75 * nose + 0.55 * cheek + 0.2 * forehead, forehead ), roughnessFactor ), diffuseColor.rgb, browHair * ( 1.0 - hollow ) );
    roughnessFactor = clamp( roughnessFactor, 0.28, 0.69 );
    // A smile makes cheeks round and draws a soft fold from the wings of the nose to beside the mouth. Nobody of this age has it at rest.
    if ( c.y > 0.335 && c.x < 0.17 ) {
      vec2 high = vec2( ( c.x - 0.088 ) / 0.038, ( c.y - 0.368 ) / 0.030 );
      float fold = ( c.x - 0.045 - 0.33 * ( c.y - 0.350 ) ) / 0.0085;
      float smiles = clamp( vGaze.x, 0.0, 1.1 ) * smoothstep( 0.335, 0.350, c.y );
      diffuseColor.rgb *= 1.0 + smiles * ( vec3( 0.10, 0.06, 0.05 ) * exp( - dot( high, high ) ) - vec3( 0.20, 0.27, 0.28 ) * smoothstep( 0.35, 1.0, smiles ) * exp( - fold * fold ) * ( 1.0 - smoothstep( 0.392, 0.425, c.y ) ) );
    }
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
    // No light gets to a closed lid or the edge of an open one from behind the head, whatever the coarse shadow says.
    if ( eyeShut + eyeRim > 0.0 ) onSkin.color *= mix( 1.0, smoothstep( -0.05, 0.25, dot( directLight.direction, eyeFrame[ 2 ] ) ), max( eyeRim, smoothstep( 0.0, 0.2, eyeShut ) ) );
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
    shader.vertexShader = VERTEX_PARS + shader.vertexShader.replace('#include <begin_vertex>', vertexMain(from)).replace('#include <project_vertex>', BEHIND);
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
