import { BackSide, DoubleSide, type Material, type WebGLProgramParametersWithUniforms } from 'three';
import { faceTime } from './face';
import { WIRE_VERTEX, wireTall } from './glasses';
import { MARK, SKIN_AT, SKIN_DIRECT, SKIN_PARS, skinUniforms } from './skin';

/*
 * Cotton and twill for the uniforms. A weave that is only drawn where its threads are larger than a pixel, creases that deepen where
 * shoulders, hips and knees bend, and the fuzz that lights up at the edge of a sleeve. All of it is worked out in the shader.
 */

/** Which materials are worn. Those of a crowd share one picture for skin, cloth and the ID card. */
export const isWorn = (m: Material): boolean => /^(BODY|CLOTH|TRIM)/.test(m.name);

const VERTEX_PARS = /* glsl */ `
uniform float uClothTime;
uniform float uWireTall;
varying float vWire;
varying vec4 vCloth; // where the cloth is on the pattern, in metres, and how sharply the body bends below it
varying vec3 vCut; // the same place without the shift from person to person
`;
const VERTEX = /* glsl */ `#include <begin_vertex>
vCloth = vec4( position, 0.0 );
vCut = position;
#ifdef CROWD_POSES
  vCloth.x += fract( instanceMatrix[ 3 ].x * 1.7 + instanceMatrix[ 3 ].z ) * 9.0;
  vCloth.w = poseBend;
#elif defined( USE_SKINNING )
  vCloth.w = 2.0 * min( skinWeight.x, 1.0 - skinWeight.x ) * length( normalize( boneMatX[ 1 ].xyz ) - normalize( boneMatY[ 1 ].xyz ) );
#endif
#ifdef USE_MAP
  // Hems and skirts are never quite still: air gets below them, in gusts. They only move outwards, so nothing shows through.
  if ( vMapUv.y > 0.4385 && position.y > 0.42 && position.y < 1.12 ) {
    float hang = position.y < 0.86 ? 1.0 - smoothstep( 0.46, 0.86, position.y ) : 0.55 * ( 1.0 - smoothstep( 0.90, 1.12, position.y ) );
    float gust = 0.35 + 0.65 * smoothstep( -0.4, 0.9, sin( uClothTime * 0.7 + vCloth.x * 0.9 ) );
    transformed += objectNormal * hang * gust * 0.0075 * ( 1.0 + sin( uClothTime * 4.3 + position.x * 21.0 + position.y * 9.0 + position.z * 13.0 ) );
  }
#endif
{${WIRE_VERTEX}
}`;

const FRAGMENT_PARS = /* glsl */ `
varying float vWire;
varying vec4 vCloth;
varying vec3 vCut;
${SKIN_PARS}
uniform vec3 uBareTone; // from the skin of the picture to that of the head this body wears
float skinRough = 0.0;
float clothShare = 0.0, clothCrease = 0.0, clothPale = 0.0, clothShine = 0.0;
float clothCell( vec3 p ) { return fract( sin( dot( p, vec3( 127.1, 311.7, 74.7 ) ) ) * 43758.5453 ); }
float clothNoise( vec3 p ) {
  vec3 i = floor( p ), f = fract( p );
  f = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 );
  const vec2 e = vec2( 0.0, 1.0 );
  return mix(
    mix( mix( clothCell( i ), clothCell( i + e.yxx ), f.x ), mix( clothCell( i + e.xyx ), clothCell( i + e.yyx ), f.x ), f.y ),
    mix( mix( clothCell( i + e.xxy ), clothCell( i + e.yxy ), f.x ), mix( clothCell( i + e.xyy ), clothCell( i + 1.0 ), f.x ), f.y ), f.z );
}
`;

/** Where in the picture of a person there is cloth: not on the skin, the hands, the lanyard and the card. */
const SHARE = {
  atlas: 'clothShare = vMapUv.y > 0.4385 || ( vMapUv.x > 0.4385 && vMapUv.x < 0.722 && vMapUv.y > 0.366 ) || ( vMapUv.x > 0.722 && vMapUv.y > 0.018 && vMapUv.y < 0.112 ) ? 1.0 : 0.0;',
  plain: 'clothShare = 1.0;',
};

/** Shoes, bags and socks take one point in the white part of the picture. How far to the right it lies tells how much they shine. */
const WORN = {
  atlas: 'if ( vMapUv.x > 0.945 && vMapUv.y > 0.05 && vMapUv.y < 0.07 ) { clothShine = clamp( ( vMapUv.x - 0.95 ) * 25.0, 0.0, 1.0 ); clothShare = 1.0 - smoothstep( 0.12, 0.3, clothShine ); }',
  plain: '',
};

/**
 * Arms and legs have one even colour in the picture. Real ones are a little redder at the elbow and the knuckles, darker outside where the sun gets
 * at them, and blotched all over.
 */
const BARE = {
  atlas: `if ( vMapUv.y < 0.4385 && vMapUv.y > 0.058 && vMapUv.x < 0.4385 || vMapUv.x > 0.4385 && vMapUv.x < 0.722 && vMapUv.y < 0.28 ) {
    skinShare = 1.0;
    diffuseColor.rgb *= uBareTone;
    float tan = clamp( ( length( vCloth.xz ) - 0.17 ) * 3.0, -0.1, 0.15 );
    // Arms hang with their sides to the light and come out darker and more orange than the face above them, so they start paler.
    diffuseColor.rgb *= ( 1.0 - 0.3 * tan ) * vec3( 1.05, 1.10, 1.16 ) * ( vec3( 1.0 ) + vec3( 0.04, -0.03, -0.04 ) * vCloth.w );
    vec2 at = ${SKIN_AT('vCloth')};
    diffuseColor.rgb = skinPaint( diffuseColor.rgb, at, dFdx( at ), dFdy( at ), vec4( 0.0, 0.5, 0.6, 0.5 ), skinRough );
    // The insides of the hands are photographed in a cold light.
    float grey = max( 0.0, 0.62 * diffuseColor.r - diffuseColor.b ), cold = 1.0 - smoothstep( 0.0, 0.10, grey );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 1.06, 0.93, 0.80 ), cold * step( vMapUv.x, 0.4385 ) );
  }`,
  plain: '',
};

/** Close by the picture of the clothes is coarser than the screen, and trimmings and letters get stairs. Their edges are drawn anew, smooth and sharp. */
const PRINT = /* glsl */ `#include <map_fragment>
#ifdef USE_MAP
{
  vec2 dot1 = 1.0 / vec2( textureSize( map, 0 ) ), step1 = max( abs( dFdx( vMapUv ) ), abs( dFdy( vMapUv ) ) ) / dot1;
  float coarse = 1.0 - smoothstep( 0.45, 0.85, max( step1.x, step1.y ) );
  if ( coarse > 0.0 && vMapUv.y > 0.4385 ) {
    const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
    vec3 mean = vec3( 0.0 ), low = vec3( 1.0 ), high = vec3( 0.0 );
    float dark = 9.0, light = -1.0;
    for ( int i = 0; i < 8; i ++ ) {
      float a = 0.7854 * float( i );
      vec3 c = textureLod( map, vMapUv + dot1 * vec2( cos( a ), sin( a ) ) * ( ( i & 1 ) == 0 ? 1.35 : 1.0 ), 0.0 ).rgb;
      float l = dot( c, LUMA );
      mean += c * 0.125;
      if ( l < dark ) { dark = l; low = c; }
      if ( l > light ) { light = l; high = c; }
    }
    float edge = smoothstep( 0.10, 0.25, light - dark ), share = ( dot( mean, LUMA ) - dark ) / max( light - dark, 1e-3 );
    diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * mix( low, high, smoothstep( 0.28, 0.72, share ) ), coarse * edge );
  }
}
#endif`;

const colour = (share: string, worn: string, skin: string): string => /* glsl */ `#include <color_fragment>
{
  ${share}
  ${worn}
  ${skin}
  clothPale = clothShare * smoothstep( 0.30, 0.62, dot( diffuseColor.rgb, vec3( 0.3333 ) ) );
  // Washed cotton is far from white in the sun, and the skin below warms it a little. The shadows of folds that are painted into the picture
  // lie there in any light, which looks like marble, so they are lifted.
  float clothLight = dot( diffuseColor.rgb, vec3( 0.3333 ) );
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.655, 0.640, 0.624 ) * clamp( pow( max( clothLight, 0.05 ) / 0.70, -0.25 ), 0.96, 1.14 ), clothPale );
  // A wire thinner than a pixel is drawn a pixel wide and lets the skin behind it show.
  if ( vWire > 0.0 ) diffuseColor.rgb = mix( vec3( 0.30, 0.19, 0.13 ), diffuseColor.rgb, clamp( 0.15 + 1.1 * vWire, 0.0, 1.0 ) );
}`;

const NORMAL = /* glsl */ `vec3 clothFlat = normal;
#include <normal_fragment_maps>
normal = normalize( mix( normal, clothFlat, 0.14 * clothPale ) );
skinSoft = normalize( mix( clothFlat, normal, 0.4 ) );
vec3 skinRelief = skinBend( normal, - vViewPosition ); // outside of the branch, as it reads the neighbours
if ( skinShare > 0.0 ) normal = skinRelief;
if ( clothShare > 0.0 ) {
  vec3 acrossX = dFdx( vViewPosition ), acrossY = dFdy( vViewPosition );
  float grain = max( length( acrossX ), length( acrossY ) );
  float creaseShare = 1.0 - smoothstep( 0.004, 0.011, grain );
  if ( creaseShare > 0.0 ) {
    float bend = clamp( vCloth.w * 2.2, 0.0, 1.0 );
    vec3 p = vCloth.xyz;
    // Cloth hangs in long soft waves, and is pushed together into short ones across a limb where it bends.
    float wave = clothNoise( p * vec3( 13.0, 4.5, 13.0 ) + p.yzx * 2.0 );
    // One side of such a fold is steep. It runs out after a while: a line that closed on itself would look like a stain.
    float lies = clothNoise( vec3( p.x * 5.0, p.y * 27.0 - p.x * 8.0, p.z * 5.0 ) + wave * 0.9 );
    float ridge = smoothstep( 0.30, 0.78, lies ) * smoothstep( 0.25, 0.60, clothNoise( p * 6.0 + 11.0 ) );
    // A shirt that is too wide falls in slanted folds a hand apart.
    float drape = clothNoise( vec3( p.x * 9.0 + p.y * 5.0, p.y * 3.2 - p.x * 4.0, p.z * 8.0 ) + 3.0 );
    // Where a sleeve is sewn on, the weight of the cloth pulls folds out of the armpit, across the chest and down the side.
    vec2 pit = vec2( abs( vCut.x ) - 0.158, vCut.y - 1.275 );
    float reach = length( pit ), fan = atan( pit.y, - pit.x ) * 3.4 + 2.2 * clothNoise( p * vec3( 7.0, 5.0, 7.0 ) + 21.0 );
    float pulls = pow( 0.5 + 0.5 * sin( fan * 2.6 ), 2.0 ) * smoothstep( 0.02, 0.07, reach ) * ( 1.0 - smoothstep( 0.10, 0.21, reach ) ) * smoothstep( 0.2, 0.55, clothNoise( p * 9.0 + 5.0 ) ) * clothPale;
    // Washed cotton lies flat over most of the back and the chest. Too many waves look like satin.
    float height = creaseShare * ( 0.0048 * wave + 0.0125 * drape * drape + 0.0042 * pulls + ridge * ( 0.0011 + 0.0066 * bend ) );
    clothCrease = creaseShare * ( 1.0 - smoothstep( 0.12, 0.46, lies ) ) * ( 0.10 + 0.42 * bend ) * mix( 0.4, 1.0, clothPale );
    vec3 r1 = cross( acrossY, normal ), r2 = cross( normal, acrossX );
    float det = dot( acrossX, r1 );
    // Heavy cloth keeps its shape. This may not go into the height, or the edge of a print would count as a fold.
    vec3 slope = mix( 0.45, 1.4, clothPale ) * sign( det ) * ( dFdx( height ) * r1 + dFdy( height ) * r2 );
    normal = normalize( abs( det ) * normal + slope );
  }
#ifdef USE_MAP
  vec2 thread = vMapUv * 2300.0;
  float threads = max( length( dFdx( thread ) ), length( dFdy( thread ) ) ), weave = ( 1.0 - smoothstep( 0.20, 0.46, threads ) ) * step( 1e-3, threads );
  // Yarn is spun unevenly. This shows from further away than the weave.
  float slub = ( 1.0 - smoothstep( 2.5, 6.0, threads ) ) * step( 1e-3, threads );
  if ( slub > 0.0 ) diffuseColor.rgb *= 1.0 + slub * 0.036 * ( clothNoise( vec3( thread.x * 0.022, thread.y * 0.42, 0.0 ) ) + clothNoise( vec3( thread.x * 0.42, thread.y * 0.022, 7.0 ) ) - 1.0 );
  if ( weave > 0.0 ) {
    vec2 turn = thread * 6.2832;
    float over = 0.5 + 0.5 * sin( turn.x * 0.5 ) * sin( turn.y * 0.5 );
    vec3 along = normalize( cross( normal, vec3( 0.02, 1.0, 0.0 ) ) );
    normal = normalize( normal + weave * 0.20 * ( along * cos( turn.x ) * over + cross( normal, along ) * cos( turn.y ) * ( 1.0 - over ) ) );
    diffuseColor.rgb *= 1.0 - weave * 0.11 * ( 1.0 - 0.5 * abs( sin( turn.x * 0.5 ) ) - 0.5 * abs( sin( turn.y * 0.5 ) ) );
  }
#endif
}`;

/** Fine hairs catch the light at the edge, and little light gets down into a crease. */
const FUZZ = /* glsl */ `#include <aomap_fragment>
if ( clothShare > 0.0 ) {
  float edge = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 3.0 );
  float deep = 1.0 - ( 0.34 + 0.16 * clothPale ) * clothCrease;
  reflectedLight.indirectDiffuse *= deep * ( 1.0 + 0.45 * edge );
  // White cloth lights its own inside: behind a neck it is grey, not black.
  // It may not be lighter than the collar itself either: along the edge that left a dotted white line.
  if ( ! gl_FrontFacing ) reflectedLight.indirectDiffuse *= 1.0 - 0.18 * clothPale;
  // A camera that is set for faces takes some of the blue of the sky out of white cloth as well.
  reflectedLight.indirectDiffuse = mix( reflectedLight.indirectDiffuse, dot( reflectedLight.indirectDiffuse, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.02, 1.0, 0.97 ), mix( 0.60, 0.75, skinCover ) * clothPale ) * ( 1.0 + 0.15 * clothPale * skinCover );
  reflectedLight.directDiffuse *= ( 0.5 + 0.5 * deep ) * ( 1.0 + 0.25 * edge );
  reflectedLight.directSpecular *= 0.55;
  reflectedLight.indirectSpecular *= 0.6;
}
if ( skinShare > 0.0 ) {
  reflectedLight.indirectSpecular *= 0.50;
  reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb );
}`;

/** White cotton lets some light through, so its shadow side begins later and softer, and the sun does not burn it out. */
const LIGHT = /* glsl */ `#include <lights_physical_pars_fragment>
${SKIN_DIRECT}
void RE_Direct_Cloth( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  if ( skinShare > 0.0 ) {
    skinDirect( directLight, geometryNormal, geometryViewDir, material, reflectedLight ); // as on the face, see skin.ts
    return;
  }
  RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  float facing = dot( geometryNormal, directLight.direction );
  // Lamps burn nothing out, also strong ones: white stays white in a room.
  float held = 0.92;
#if NUM_DIR_LIGHTS > 0
  if ( dot( directLight.direction, directionalLights[ 0 ].direction ) > 0.99999 ) held = mix( 0.92, 0.465, smoothstep( 0.4, 1.8, max( directLight.color.r, directLight.color.g ) ) );
#endif
  reflectedLight.directDiffuse += clothPale * ( saturate( ( facing + 0.18 ) / 1.18 ) * held - saturate( facing ) ) * directLight.color * BRDF_Lambert( material.diffuseColor );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Cloth`;

/** Makes a material of clothes look woven. Copies of it need this again. */
export function dressCloth(material: Material): void {
  const share = material.name.startsWith('BODY') ? 'atlas' : 'plain';
  // One can look into a sleeve or a collar. Shadows are cast as before.
  material.side = DoubleSide;
  material.shadowSide = BackSide;
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
    before.call(material, shader, renderer);
    Object.assign(shader.uniforms, skinUniforms());
    shader.uniforms.uClothTime = faceTime;
    shader.uniforms.uWireTall = wireTall;
    shader.uniforms.uBareTone = { value: (material.userData as { tone?: number[] }).tone ?? [1, 1, 1] };
    shader.vertexShader = VERTEX_PARS + shader.vertexShader.replace('#include <begin_vertex>', VERTEX);
    shader.fragmentShader = (FRAGMENT_PARS + shader.fragmentShader)
      .replace('#include <map_fragment>', share === 'atlas' ? PRINT : '#include <map_fragment>')
      .replace('#include <color_fragment>', colour(SHARE[share], WORN[share], BARE[share]))
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = skinShare > 0.0 ? 0.56 + skinRough : mix( roughnessFactor, 0.30, clothShine );')
      .replace('#include <normal_fragment_maps>', NORMAL)
      .replace('#include <opaque_fragment>', MARK('skinShare > 0.0'))
      .replace('#include <aomap_fragment>', FUZZ)
      .replace('#include <lights_physical_pars_fragment>', LIGHT);
  };
  material.customProgramCacheKey = () => `${key}|cloth-${share}`;
  material.needsUpdate = true;
}
