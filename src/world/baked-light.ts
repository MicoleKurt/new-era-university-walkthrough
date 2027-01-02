import {
  BufferAttribute,
  Color,
  type InterleavedBufferAttribute,
  type Material,
  type Mesh,
  type MeshStandardMaterial,
  ShaderChunk,
  type SkinnedMesh,
  type Texture,
  Vector3,
  Vector4,
  type WebGLProgramParametersWithUniforms,
} from 'three';
import { imageTexture } from '../core/images';
import { dropsCopies, freePicture, smallMemory } from '../core/memory';
import { replacePicture } from '../core/pictures';
import type { CampusData, Interior, LightFiles } from '../types';
import { LAMP_GLSL, lampUniforms } from './lamp-light';
import { ROOM_FRAGMENT, ROOM_VERTEX, roomUniforms } from './room-light';
import { inGroup, isStandard, materialsOf } from './scene-utils';

/*
 * Light that Blender traced in advance: how much light from the sky and from sunlit surroundings reaches each spot, and
 * whether the sun does. Large surfaces read it from maps, small parts from their vertices, and movable things from the
 * map of the ground they stand on. The sun itself stays a real-time light, so everything casts shadows; the baked sun
 * takes over where the shadow map ends. The maps' alpha channel holds the wear of each surface: dirt, rain streaks, stains.
 */

export const lightUniforms = {
  uBakeTint: { value: new Color(1, 1, 1) },
  /** 1 while the baked sun direction is the real one. */
  uBakeSun: { value: 1 },
  uBakeScale: { value: 1 },
  uBakeGround: { value: null as Texture | null },
  uBakeBounds: { value: new Vector4(0, 0, 1, 1) },
  /** Light of an open sky on level ground, to turn baked light into a share. */
  uBakeOpen: { value: new Color(1, 1, 1) },
  /** 1 reads the light maps with a smoother filter. */
  uBakeFine: { value: 1 },
  /** 1 where surfaces reflect the sky, 0 in rooms, where they reflect the light of the room. */
  uBakeSky: { value: 1 },
  /** How much more light than the sky alone the city gives at night. The maps have it in uBakeTint. */
  uBakeCity: { value: 1 },
};

type Mode = 'map' | 'vertex' | 'ground';

const VERTEX_PARS: Record<Mode, string> = {
  map: '',
  vertex: 'attribute vec4 aLight;\nvarying vec4 vLight;\n',
  ground: `varying vec3 vGround;\nuniform vec4 uBakeBounds;\n${ROOM_VERTEX}`,
};
const VERTEX_MAIN: Record<Mode, string> = {
  map: '',
  vertex: 'vLight = aLight;\n',
  ground: /* glsl */ `{
    vec4 lightAnchor = vec4( transformed, 1.0 );
    #ifdef USE_INSTANCING
      lightAnchor = instanceMatrix * lightAnchor;
    #endif
    lightAnchor = modelMatrix * lightAnchor;
    vGround = vec3( ( lightAnchor.xz - uBakeBounds.xy ) / ( uBakeBounds.zw - uBakeBounds.xy ), 1.0 );
    // A colour above white stands for the lamps of the room that the thing is in, see props.ts.
    #ifdef USE_INSTANCING_COLOR
      vGround.z = max( instanceColor.r, 1.0 );
    #endif
    roomAir( lightAnchor.xyz );
  }\n`,
};
const FRAGMENT_PARS: Record<Mode, string> = {
  map: /* glsl */ `
    #define BAKE_FIXED
    #define BAKE_SUN_MAP
    uniform sampler2D uBakeSunMap;
    vec4 bakeTexel;
    vec4 bakedLight() { return vec4( bakeSeen( bakeTexel.rgb * bakeTexel.rgb * uBakeScale ), texture2D( uBakeSunMap, vLightMapUv ).r ); }`,
  vertex: /* glsl */ `
    #define BAKE_FIXED
    varying vec4 vLight;
    vec4 bakedLight() { return vec4( bakeSeen( vLight.rgb * vLight.rgb * uBakeScale ), vLight.a ); }`,
  ground: /* glsl */ `
    #define BAKE_MOVING
    varying vec3 vGround;
    ${ROOM_FRAGMENT}
    #define vGroundUv vGround.xy
    uniform sampler2D uBakeGround;
    uniform float uBakePerson;
    vec4 bakedLight() {
      vec3 c = bakeHue( textureLod( uBakeGround, vGroundUv, 4.0 ).rgb );
      // The map is black where a building stands. On its floors half the light of the open sky is a fair guess.
      vec3 light = mix( uBakeOpen * 0.5, c * c * uBakeScale, smoothstep( 0.04, 0.12, max( c.r, c.g ) ) );
      return vec4( mix( uBakeOpen, light, step( 0.0, vGroundUv.x ) * step( vGroundUv.x, 1.0 ) * step( 0.0, vGroundUv.y ) * step( vGroundUv.y, 1.0 ) ), 1.0 - max( vRoomShare, 0.0 ) );
    }`,
};
const COMMON = /* glsl */ `
#define BAKE_DIM 0.28
uniform vec3 uBakeTint;
uniform vec3 uBakeOpen;
uniform float uBakeSun;
uniform float uBakeScale;
uniform float uBakeSky;
uniform float uBakeCity;
uniform float uBakeFine;
${LAMP_GLSL}
// Deep under a roof the traced light falls to one or two hundredths of the open sky, and a screen shows that as black, while eyes
// get used to it, and a phone in a gallery opens up for it. So there is a quarter of the open sky more there, fading out where there is light enough.
// This also keeps the coarse steps of a dark map from showing as clouds on a wall.
vec3 bakeSeen( vec3 light ) {
  float share = dot( light, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ), dim = BAKE_DIM * ( 1.0 - 0.4 * uLampNight );
  #ifdef BAKE_WAY
    // From the road eyes are used to the daylight, and the way in behind the porch of the Main Building is dark to them, as in every photograph.
    // Whoever walks in sees it open up.
    float outside = smoothstep( 20.0, 26.0, cameraPosition.z );
    // At night the same holds for whoever stands in the corridors, whose eyes are open three times as wide as in the lobby.
    light *= mix( mix( 1.0, 0.42, uLampNight * ( 1.0 - uLampNear ) ), mix( 0.16, 0.32, uLampNight ), outside );
    dim *= mix( 1.0, 0.12, outside );
  #endif
  return light + uBakeOpen * dim * exp( - 6.5 * share );
}
// Eight bits for each colour are too few for the faint tints of light, and packing makes them coarser. So the maps keep every colour three
// times as far from grey as it is, see show() in blender/fit_light.py.
vec3 bakeHue( vec3 stored ) { float grey = dot( stored, vec3( 0.33333 ) ); return grey + ( stored - grey ) * 0.33333; }
/**
 * A light map from close by. Its points are a hand wide and would show as squares, so they are read with a rounder filter. Packing leaves a
 * trace of false colour, which a look at the neighbourhood takes out without taking the tint that a sunlit wall throws on its surroundings.
 */
vec4 bakeRead( sampler2D map, vec2 uv ) {
  vec2 size = vec2( textureSize( map, 0 ) ), dx = dFdx( uv ) * size, dy = dFdy( uv ) * size;
  float level = 0.5 * log2( max( max( dot( dx, dx ), dot( dy, dy ) ), 1e-8 ) );
  vec4 texel = texture2D( map, uv );
  if ( uBakeFine < 0.5 || level > 2.0 ) return vec4( bakeHue( texel.rgb ), texel.a );
  if ( level < 0.0 ) {
    vec2 at = uv * size - 0.5, f = fract( at ), i = at - f + 0.5;
    vec2 g0 = ( 1.0 - f ) * ( 1.0 - f ) * ( 1.0 - f ) / 6.0, g1 = ( 4.0 - 6.0 * f * f + 3.0 * f * f * f ) / 6.0;
    vec2 g3 = f * f * f / 6.0, low = g0 + g1, high = 1.0 - low;
    vec2 a = ( i - 1.0 + g1 / low ) / size, b = ( i + 1.0 + g3 / high ) / size;
    vec4 smoothed = low.y * ( low.x * textureLod( map, a, 0.0 ) + high.x * textureLod( map, vec2( b.x, a.y ), 0.0 ) )
      + high.y * ( low.x * textureLod( map, vec2( a.x, b.y ), 0.0 ) + high.x * textureLod( map, b, 0.0 ) );
    texel = mix( texel, smoothed, min( 1.0, - level ) );
  }
  texel.rgb = bakeHue( texel.rgb );
  const vec3 eye = vec3( 0.3, 0.55, 0.15 );
  vec4 nearby = textureLod( map, uv, 2.8 );
  nearby.rgb = bakeHue( nearby.rgb );
  vec3 wide = nearby.rgb;
  // The wear comes in a few steps only, which show as squares. Around each patch the map is clean, and that must not brighten its edge.
  texel.a = min( mix( texel.a, nearby.a, 0.6 * ( 1.0 - max( level, 0.0 ) * 0.5 ) ), max( texel.a, 0.53 ) );
  float bright = dot( texel.rgb, eye ), around = max( dot( wide, eye ), 0.01 );
  // Next to the edge of a patch the wide look meets other walls, and there it counts for less.
  float same = 1.0 - smoothstep( 0.25, 0.6, abs( bright - around ) / max( bright, around ) );
  texel.rgb = mix( texel.rgb, wide / around * bright, 0.4 * same );
  return texel;
}
vec3 lampsAt() { return cameraPosition - vViewPosition * mat3( viewMatrix ); }
/** The light of the lamps on the point that is being drawn. */
vec3 lampsHere( vec3 normal ) { return lampLight( lampsAt(), inverseTransformDirection( normal, viewMatrix ) ); }
/** How far a place lies outside an open court, given by its middle and half its width and depth, and how much a surface there looks into it. */
void bakeCourt( vec4 court, vec3 at, vec3 normal, inout float far, inout float facing ) {
  vec2 off = at.xz - court.xy, past = abs( off ) - court.zw;
  float d = max( past.x, past.y );
  vec2 away = sign( off ) * normal.xz;
  if ( d < far ) { far = d; facing = past.x > past.y ? - away.x : - away.y; }
  // At the corners of a court a wall of the corridor belongs to both of its sides.
  if ( ( past.x > - 0.05 && away.x > 0.5 || past.y > - 0.05 && away.y > 0.5 ) && d < 1.0 && d > - 0.05 ) facing = - 1.0;
}
/**
 * 0 in the three courts and on what looks out into them: parapets, edges of the slabs, outer sides of the posts, the lift shaft and the walls
 * of the canteen. 1 in the galleries, in the recess of the lift and on everything that looks away from the courts.
 */
float bakeRoofed( vec3 at, vec3 normal ) {
  // The recess of the lift, the side of the post next to it, and floor and ceiling up to the corner of the canteen.
  if ( at.x > -14.06 && at.x < -11.94 && at.z > -13.7 || at.x > -14.4 && ( at.x < 10.3 && at.z > -10.15 && abs( normal.y ) > 0.5 || at.x < -9.6 && at.z > -10.1 && normal.x > 0.5 ) ) return 1.0;
  float far = 1000.0, facing = 0.0;
  bakeCourt( vec4( -32.05, -21.65, 22.45, 11.55 ), at, normal, far, facing );
  bakeCourt( vec4( 17.075, -20.2, 7.025, 10.1 ), at, normal, far, facing );
  bakeCourt( vec4( 48.65, -20.2, 6.85, 10.1 ), at, normal, far, facing );
  if ( facing < - 0.5 ) return step( - 0.05, far );
  return mix( smoothstep( 0.05, 0.3, far ), smoothstep( 0.40, 0.48, far ), smoothstep( 0.3, 0.7, facing ) );
}
/**
 * 1 under the roofs of the Main Building, 0 outside. What reaches its corridors has met cream walls and sunlit concrete first, and a camera in there
 * sets its white by that light: in the pictures of the corridors ceilings are cream and the floor is a green grey, never blue.
 */
float bakeHall( vec3 at, vec3 light, vec3 normal ) {
  #ifdef BAKE_WAY
    return 1.0;
  #endif
  if ( abs( at.x ) > 69.0 || at.z < -36.8 || at.y < -1.7 || at.y > 12.95 || at.z > ( abs( at.x ) < 9.74 ? 1.8 : at.y < 2.4 && abs( at.x ) > 58.2 ? -3.6 : -6.8 ) ) return 0.0;
  return bakeRoofed( at, normal ) * ( 1.0 - smoothstep( 0.16, 0.50, dot( light, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) ) );
}
/** The colour of that light by day, and under the tubes at night. Ceilings (over = 1) have cream paint themselves and turned yellow in it. */
vec3 bakeCream( float over ) {
  #ifdef BAKE_WAY
    over = 0.0; // the ceiling of the lobby is white
  #endif
  return mix( mix( vec3( 1.14, 0.98, 0.81 ), vec3( 1.05, 0.99, 0.95 ), smoothstep( 0.6, 0.9, over ) ), vec3( 1.07, 0.99, 0.91 ), uLampNight );
}
float bakeGrey( vec3 light ) { return dot( light, vec3( 0.3, 0.55, 0.15 ) ); }
/** uBakeSky and uBakeTint for this point. */
float bakeSky;
vec3 bakeTint;
#ifdef BAKE_ROOMS
  uniform vec3 uBakeRooms[ BAKE_ROOMS * 2 ];
  uniform vec3 uBakeTintOut;
#endif
void findRoom() {
  bakeSky = uBakeSky;
  bakeTint = uBakeTint;
  #if defined( BAKE_CLOTH ) && ! defined( BAKE_ROOMS )
    // From below tent cloth was traced with the sun of the morning shining through it. The night has nothing like that.
    bakeTint *= 1.0 - 0.65 * uLampNight;
  #endif
  #ifdef BAKE_ROOMS
    // Stalls and tables in the yard were traced together with the shops, but they get dark in the evening.
    vec3 at = lampsAt();
    bool inside = false;
    for ( int i = 0; i < BAKE_ROOMS; i ++ ) inside = inside || all( greaterThan( at, uBakeRooms[ i * 2 ] ) ) && all( lessThan( at, uBakeRooms[ i * 2 + 1 ] ) );
    if ( ! inside ) {
      bakeTint = uBakeTintOut;
      #ifdef BAKE_CLOTH
        bakeTint *= 1.0 - 0.65 * uLampNight;
      #endif
      bakeSky = uLampNight;
    }
  #endif
}
`;

// Dirt is brown, so what darkens a surface also warms it.
const WEAR = /* glsl */ `#include <color_fragment>
bakeTexel = bakeRead( lightMap, vLightMapUv );
float bakeWear = bakeTexel.a * 2.0;
diffuseColor.rgb *= bakeWear * mix( vec3( 1.0, 0.93, 0.82 ), vec3( 1.0 ), smoothstep( 0.35, 0.95, bakeWear ) );`;

const SHADOW_CALL = 'vDirectionalShadowCoord[ i ] ) : 1.0;';
const POINT_LIGHT = 'getPointLightInfo( pointLight, geometryPosition, directLight );';
const SPOTS = '#if ( NUM_SPOT_LIGHTS > 0 ) && defined( RE_Direct )';
const LIGHTS_BEGIN = ShaderChunk.lights_fragment_begin
  // Under the open sky the real-time lamps only make the highlights. What they light is in the field of all lamps, see lamp-light.ts.
  .replace(SPOTS, `reflectedLight.directDiffuse *= uLampNear;
#ifdef BAKE_MOVING
  // Where the light of the room is known the real-time lamps only make the highlights as well.
  reflectedLight.directDiffuse *= 1.0 - max( vRoomShare, 0.0 );
#endif
${SPOTS}`)
  .replace('vec3 geometryPosition = - vViewPosition;', 'vec4 bakeLight = bakedLight();\nfindRoom();\nvec3 geometryPosition = - vViewPosition;')
  .replace(
    SHADOW_CALL,
    `${SHADOW_CALL}
      {
        // Past the edge of the shadow map the baked sun decides.
        vec2 bakeEdge = abs( vDirectionalShadowCoord[ i ].xy / vDirectionalShadowCoord[ i ].w * 2.0 - 1.0 );
        directLight.color *= mix( 1.0, bakeLight.a, uBakeSun * smoothstep( 0.86, 0.99, max( bakeEdge.x, bakeEdge.y ) ) );
        #ifdef BAKE_SUN_MAP
          // Real-time shadows leak at the foot of a wall. Where the traced map knows no sun at all, there is none.
          // In rooms it takes more than the trace that creeps in along the joint of wall and ceiling.
          directLight.color *= mix( 1.0, smoothstep( mix( 0.12, 0.004, bakeSky ), mix( 0.35, 0.05, bakeSky ), bakeLight.a ), uBakeSun );
        #elif defined( BAKE_FIXED )
          // Small parts know it only at their corners, which is enough in rooms: without this the sun draws a saw-tooth line under the ceiling.
          directLight.color *= mix( 1.0, smoothstep( 0.004, 0.05, bakeLight.a ), uBakeSun * ( 1.0 - bakeSky ) );
        #endif
      }`,
  )
  // Lamps that are off, or too far away, cost nothing.
  .replaceAll('RE_Direct( directLight,', 'if ( directLight.visible ) RE_Direct( directLight,')
  // The lamps of a room are in its traced light already. Its real-time lamps are there for the people.
  .replace(POINT_LIGHT, `directLight.visible = false;\ndirectLight.color = vec3( 0.0 );\nif ( any( greaterThan( pointLight.color, vec3( 0.0 ) ) ) ) ${POINT_LIGHT}\n#ifdef BAKE_FIXED\ndirectLight.color *= bakeSky;\n#endif`);
const IRRADIANCE = 'irradiance += getIBLIrradiance( geometryNormal );';
// The clear coat of a car mirrors as much sky as the place sees, like all other surfaces. Else cars beside a wall look half blue.
const COAT = 'clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );';
const coatIn = (share: string): string => `clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * clamp( ${share}, 0.0, 1.0 );`;
const LIGHTS_MAPS: Record<'fixed' | 'moving', string> = {
  // Traced light replaces the sky's even glow. Reflections fade in the same places.
  fixed: ShaderChunk.lights_fragment_maps
    .replace('irradiance += lightMapIrradiance;', '')
    .replace(IRRADIANCE, /* glsl */ `vec3 bakeFound = bakeLight.rgb * bakeTint * PI;
    if ( bakeSky * uLampNight > 0.0 ) bakeFound += lampsHere( geometryNormal ) * bakeSky;
    vec3 bakeFace = inverseTransformDirection( geometryNormal, viewMatrix );
    float bakeIn = bakeHall( lampsAt(), bakeLight.rgb, bakeFace ), bakeOver = - bakeFace.y;
    if ( bakeIn > 0.0 ) {
      // Eyes open up a little more in there.
      bakeFound += bakeIn * bakeSky * 0.05 * bakeGrey( uBakeOpen * bakeTint ) * PI;
      // The fittings keep the light of the tubes off the ceiling. It gets what floor and walls send back.
      if ( bakeSky * uLampNight > 0.0 && bakeOver > 0.6 ) bakeFound += bakeIn * ( 0.5 * lampLight( lampsAt() - vec3( 0.0, 1.5, 0.0 ), vec3( 0.0, 1.0, 0.0 ) ) - 0.6 * lampsHere( geometryNormal ) );
      // The bright lobby is drawn with a third of the exposure of the night. Seen from there the corridors beside it would be black, which no eye would see so.
      bakeFound *= 1.0 + 1.9 * bakeIn * uLampNight * uLampNear * smoothstep( 5.5, 11.0, abs( lampsAt().x ) ) * bakeSky;
      reflectedLight.directSpecular *= 1.0 - 0.6 * bakeIn * uLampNight; // cold smears of the tubes on the paint
      bakeFound = mix( bakeFound, bakeGrey( bakeFound ) * bakeCream( bakeOver ), 0.93 * bakeIn );
    }
    irradiance += bakeFound;`)
    .replace('radiance += iblRadiance;', 'radiance += mix( bakeLight.rgb * 0.2, iblRadiance * clamp( dot( bakeLight.rgb, vec3( 0.6 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) + 0.12, 0.0, 1.0 ), bakeSky );\nradiance = mix( radiance, bakeGrey( radiance ) * bakeCream( bakeOver ) * 0.7, bakeIn );')
    .replace(COAT, coatIn('dot( bakeLight.rgb, vec3( 0.6 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) + 0.12')),
  // Things that move or stand in a crowd keep the direction of the sky's light and take only its strength from the ground.
  moving: ShaderChunk.lights_fragment_maps.replace(
    IRRADIANCE,
    /* glsl */ `
    vec3 bakeShare = bakeLight.rgb / uBakeOpen;
    // Under a roof the floor sees little sky, but a person still sees all of it that is near the horizon. For a roof that leaves
    // the share g on the floor, this is what remains for something upright.
    float bakeFloor = clamp( dot( bakeShare, vec3( 0.3333 ) ), 0.001, 1.0 );
    float bakeUpright = 0.6366 * ( asin( sqrt( bakeFloor ) ) + sqrt( bakeFloor * ( 1.0 - bakeFloor ) ) );
    float bakeSide = 1.0 - max( inverseTransformDirection( geometryNormal, viewMatrix ).y, 0.0 );
    bakeShare *= mix( 1.0, bakeUpright / bakeFloor, uBakePerson * bakeSide );
    vec3 bakeWay = inverseTransformDirection( geometryNormal, viewMatrix );
    #ifdef SKIN_COVER
      // By day. At night the lamps do this.
      skinCover = max( abs( vRoomShare ), ( 1.0 - smoothstep( 0.25, 0.75, bakeFloor ) ) ) * ( vRoomShare > 0.0 ? 1.0 : 1.0 - uLampNight );
    #endif
    vec3 bakeOut = getIBLIrradiance( geometryNormal ) * clamp( bakeShare * 0.92 + 0.10, vec3( 0.0 ), vec3( 1.35 ) ) * vGround.z * uBakeCity;
    vec3 bakeRoom = vRoomShare == 0.0 ? bakeOut : roomLight( bakeWay ) * PI;
    // Under a roof in the open more light comes in low between the pillars than the points in the air know.
    if ( vRoomShare < 0.0 ) bakeRoom = max( bakeRoom, bakeOut * 0.85 );
    vec3 bakeHere = mix( bakeOut, bakeRoom, abs( vRoomShare ) );
    #ifdef SKIN_COVER
      // Below a roof light comes from both open sides. A nose that points along the roof would be a dark patch in the middle of a face; in truth the cheeks light it.
      if ( skinCover > 0.02 ) {
        vec3 bakeAside = vec3( viewMatrix[ 0 ].x, viewMatrix[ 1 ].x, viewMatrix[ 2 ].x );
        vec3 bakeSides = vRoomShare == 0.0 ? 0.5 * ( getIBLIrradiance( vec3( 1.0, 0.0, 0.0 ) ) + getIBLIrradiance( vec3( -1.0, 0.0, 0.0 ) ) ) * clamp( bakeShare * 0.92 + 0.10, vec3( 0.0 ), vec3( 1.35 ) ) * vGround.z * uBakeCity : 0.5 * ( roomLight( bakeAside ) + roomLight( - bakeAside ) ) * PI;
        bakeHere = mix( bakeHere, max( bakeHere, 0.94 * bakeSides ), 0.75 * skinCover );
      }
    #endif
    irradiance += bakeHere;
    // Rooms have their lamps in that light already.
    float bakeOutside = 1.0 - max( vRoomShare, 0.0 );
    // Goods in a shop keep the light of its lamps while the visitor is in there. People have the real-time lamps then.
    float bakeLamps = ( vGround.z > 1.001 ? 1.3 : 1.0 - uLampNear ) * bakeOutside;
    if ( uLampNight * bakeLamps > 0.0 ) irradiance += lampsHere( geometryNormal ) * bakeLamps;
    // What the lamps throw on the floor and on others comes back from below and from the sides. Faces live on it.
    if ( uLampNight * uBakePerson * bakeOutside > 0.0 ) irradiance += lampLight( lampsAt(), vec3( 0.0, 1.0, 0.0 ) ) * ( 0.42 + 0.30 * bakeSide ) * mix( 0.35, 1.0, uLampNear ) * uBakePerson * bakeOutside * vec3( 1.0, 0.95, 0.88 );`,
)
    // Under a roof there is no sky to mirror, or dark cars turn pale there.
    .replace('radiance += iblRadiance;', /* glsl */ `vec3 bakeMirror = iblRadiance * clamp( bakeFloor * 1.2 + 0.1, 0.0, 1.0 );
    if ( vRoomShare > 0.0 ) bakeMirror = mix( bakeMirror, roomLight( inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix ) ) * 0.8, vRoomShare );
    radiance += bakeMirror;`)
    .replace(COAT, coatIn('( bakeFloor * 1.2 + 0.1 ) * bakeOutside')),
};

function patch(material: Material, mode: Mode, extra: Record<string, { value: unknown }>): void {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
    before.call(material, shader, renderer);
    Object.assign(shader.uniforms, lightUniforms, lampUniforms, mode === 'ground' ? roomUniforms : {}, extra);
    shader.vertexShader = VERTEX_PARS[mode] + shader.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>\n${VERTEX_MAIN[mode]}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>\n${COMMON}${FRAGMENT_PARS[mode]}`)
      .replace('#include <lights_fragment_begin>', LIGHTS_BEGIN)
      .replace('#include <lights_fragment_maps>', LIGHTS_MAPS[mode === 'ground' ? 'moving' : 'fixed'])
      // A glint of the sun in one sample of a pixel would turn into a white dot.
      .replace('#include <opaque_fragment>', 'outgoingLight = min( outgoingLight, vec3( 14.0 ) );\n#include <opaque_fragment>');
    if (mode === 'map') shader.fragmentShader = shader.fragmentShader.replace('#include <color_fragment>', WEAR);
    // Lamps brighten the light, not the paint: paint whiter than white makes coloured specks.
    if (mode === 'ground') shader.fragmentShader = shader.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb /= vGround.z;');
  };
  material.customProgramCacheKey = () => `${key}|light-${mode}`;
  material.needsUpdate = true;
}

const names = (map: string): string[] => [`light/${map}.webp`, `light/${map}_sun.webp`];

/** Files of the maps that are needed from the start. `late`: groups that come later as well. */
export const lightFiles = (data: Pick<CampusData, 'light' | 'later'>, late: string[] = []): string[] => {
  const later = new Set([...late, ...data.later.flatMap((part) => part.maps)]);
  const files = Object.entries(data.light?.maps ?? {}).filter(([group]) => !later.has(group)).map(([, map]) => map);
  return [...new Set(files)].flatMap(names);
};

/** Two texture coordinates of an ordinary file as one attribute, as fine as in packed files and in the light maps. */
function joinLight(a: Points, b: Points): BufferAttribute {
  const out = new Uint8Array(a.count * 4);
  for (let i = 0; i < a.count; i++) [a.getX(i), a.getY(i), b.getX(i), b.getY(i)].forEach((v, k) => (out[i * 4 + k] = Math.round(Math.min(1, Math.max(0, v)) * 255)));
  return new BufferAttribute(out, 4, true);
}
type Points = BufferAttribute | InterleavedBufferAttribute;

export class BakedLight {
  private readonly cache = new Map<string, MeshStandardMaterial>();
  private readonly textures = new Map<string, Texture>();
  private readonly standing = new WeakSet<Material>();
  /** Longest names first, because ground_wall is not part of ground. */
  private readonly groups: string[] = [];

  /** `rooms`: those that a visitor can enter. */
  constructor(private readonly files: LightFiles | null, private readonly rooms: Interior[] = []) {
    if (!files) return;
    this.groups = [...Object.keys(files.maps), ...files.indoor].sort((a, b) => b.length - a.length);
    lightUniforms.uBakeScale.value = files.scale;
    lightUniforms.uBakeBounds.value.set(...files.bounds);
  }

  /** Decodes the maps of these groups. `file` returns the downloaded bytes of a file named by lightFiles() or mapFiles(). */
  async add(groups: string[], file: (name: string) => ArrayBuffer): Promise<void> {
    // Phones have little graphics memory, and their screens hide the difference.
    const halve = smallMemory() ? 1 : 0;
    for (const group of groups) {
      for (const [i, name] of this.mapFiles([group]).entries()) {
        if (this.textures.has(name)) continue; // Several groups can share a map.
        const t = await imageTexture(file(name), name, { grey: i === 1, halve });
        t.channel = 1;
        t.anisotropy = 4;
        if (dropsCopies()) freePicture(t);
        this.textures.set(name, t);
      }
      if (group === 'ground') lightUniforms.uBakeGround.value = this.textures.get(this.mapFiles(['ground'])[0]) ?? null;
    }
  }

  /** Puts in a map at its full size where one of half the size was. */
  async refine(name: string, buffer: ArrayBuffer, pause: () => Promise<unknown>): Promise<void> {
    const old = this.textures.get(name);
    if (!old) return;
    const full = await imageTexture(buffer, name);
    await pause();
    replacePicture([old], full.image);
  }

  /** The maps of these groups that are here. */
  pictures(groups: string[]): Texture[] {
    return this.mapFiles(groups).flatMap((name) => this.textures.get(name) ?? []);
  }

  mapFiles(groups: string[]): string[] {
    return [...new Set(groups.map((group) => this.files?.maps[group] ?? ''))].filter((map) => map !== '').flatMap(names);
  }

  /** Meshes are named group_material. Small parts carry their light in two texture coordinates, large ones read the group's map. */
  light(mesh: Mesh): void {
    if (!this.files) return;
    const { geometry } = mesh;
    const group = this.groups.find((g) => inGroup(mesh, g));
    const [a, b] = [geometry.getAttribute('uv1'), geometry.getAttribute('uv2')];
    // Packed files hold the light of small parts in one attribute.
    const packed = geometry.getAttribute('_light');
    const mode: Mode | null = packed || (a && b) ? 'vertex' : a && group && this.files.maps[group] ? 'map' : null;
    if (!mode) return;
    if (mode === 'vertex') {
      geometry.setAttribute('aLight', packed ?? joinLight(a, b));
      for (const name of ['uv1', 'uv2', '_light']) geometry.deleteAttribute(name);
    }
    const swap = (m: Material): Material => (isStandard(m) ? this.variant(m, mode, group ?? '') : m);
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(swap) : swap(mesh.material);
  }

  /** For trees, cars, people and other things that stand on the ground. */
  stand(mesh: Mesh, person = (mesh as Partial<SkinnedMesh>).isSkinnedMesh === true): void {
    if (!lightUniforms.uBakeGround.value) return;
    for (const m of materialsOf(mesh)) {
      if (!isStandard(m) || this.standing.has(m)) continue;
      this.standing.add(m);
      patch(m, 'ground', { uBakePerson: { value: person ? 1 : 0 } });
    }
  }

  dispose(): void {
    this.textures.forEach((t) => t.dispose());
    this.cache.forEach((m) => m.dispose());
    lightUniforms.uBakeGround.value = null;
  }

  private variant(source: MeshStandardMaterial, mode: Mode, group: string): MeshStandardMaterial {
    const indoor = this.files?.indoor.includes(group) ?? false;
    // Parts with light in their vertices can share a material across groups, which saves draw calls.
    const key = `${source.uuid}|${mode}|${mode === 'map' || group === 'ground' ? group : indoor && group.startsWith('unlad_in') ? 'yard' : group.startsWith('entrance_in') ? 'way' : indoor}`;
    const known = this.cache.get(key);
    if (known) return known;
    const m = source.clone();
    m.name = source.name;
    m.userData = { ...m.userData, group };
    const extra: Record<string, { value: unknown }> = {};
    // Rooms keep their lamps on at every time of day.
    const walls = 0.4;
    const rooms = indoor && group.startsWith('unlad_in') ? this.rooms.filter(({ name }) => /unlad|cafe/i.test(name)) : [];
    if (rooms.length > 0) {
      extra.uBakeRooms = { value: rooms.flatMap(({ min, max }) => [new Vector3(...min).subScalar(walls), new Vector3(...max).addScalar(walls)]) };
      extra.uBakeTintOut = lightUniforms.uBakeTint;
      m.defines = { ...m.defines, BAKE_ROOMS: rooms.length };
    }
    if (source.name === 'fabric' && mode === 'vertex' && (!indoor || rooms.length > 0)) m.defines = { ...m.defines, BAKE_CLOTH: 1 };
    if (group.startsWith('entrance_in')) m.defines = { ...m.defines, BAKE_WAY: 1 };
    if (indoor) Object.assign(extra, { uBakeTint: { value: new Color(1, 1, 1) }, uBakeSky: { value: 0 } });
    if (mode === 'map' && this.files) {
      const [light, sun] = this.mapFiles([group]);
      m.lightMap = this.textures.get(light) ?? null;
      extra.uBakeSunMap = { value: this.textures.get(sun) ?? null };
    }
    patch(m, mode, extra);
    this.cache.set(key, m);
    return m;
  }
}
