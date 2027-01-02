import {
  LinearFilter,
  LinearMipmapLinearFilter,
  type Material,
  type MeshStandardMaterial,
  RepeatWrapping,
  RGBAFormat,
  Vector2,
  RGFormat,
  DataTexture,
  type WebGLProgramParametersWithUniforms,
} from 'three';
import type { QualityLevel } from '../types';
import { WEAR_MAIN, WEAR_PARS, WEAR_RELIEF, wearUniforms } from './ground-wear';
import { WINDOW_REACH } from './windows';
import { WEAR_BRICK, WEAR_EAVE, WEAR_LIFT, WEAR_LIGHTS, WEAR_METAL, WEAR_PARS as WALL_WEAR_PARS, WEAR_TILT, WEAR_WALL } from './wall-wear';

/*
 * A small picture of four noises, made here instead of downloaded, varies the gloss and relief of walls, floors and windows
 * and breaks the repeat of the scans. It hardly touches the tone: clouds of light and dark are what gives a drawn surface
 * away. Colour comes from the scans, dirt from the traced maps; where they are dark, the gloss goes as well.
 * Close to the eye the relief of each scan is read once more at a finer scale, poured ground has a few hairline cracks,
 * and behind dark glazing lie rooms with curtains and blinds, some of them lit at night. Painted walls get what weather does to them:
 * thin runs of dirt where the traced maps are dark, patches painted over, and a tone of its own for each face.
 */

interface Recipe {
  /** Difference in tone over metres and over centimetres. */
  tone: [number, number];
  /** Spread of the roughness. */
  gloss: number;
  /** Slope of the slow waves in the surface. */
  waves: number;
  /** Mixes the scan with a turned copy of itself. Not for tiles, ribs and boards. */
  untile: boolean;
  /** After rain water stands here in puddles. Lawns and tiles only get damp. */
  puddles: boolean;
  /** Strength of the fine relief seen from close by. */
  grain: number;
  /** Width of the hairline cracks in metres. */
  cracks: number;
  /** Share of the scan's own patches, wider than a hand, that is taken out. They look like clouds and show the repeat. */
  calm: number;
}

const make = (tone: [number, number], gloss: number, waves: number, untile = false, puddles = false, grain = 0, cracks = 0, calm = 0): Recipe =>
  ({ tone, gloss, waves, untile, puddles, grain, cracks, calm });
/** Names of shared materials begin with their family in blender/look.py. The first match counts. */
const RECIPES: [RegExp, Recipe][] = [
  [/texasphalt_04/, make([0.04, 0], 0.18, 0.012, true, true, 1.1, 0.0022, 0.85)],
  [/^GLASS_mirror/, make([0.1, 0], 0.05, 0.014)],
  [/^GLASS_/, make([0.45, 0.1], 0.1, 0.022)],
  [/^pane/, make([0.07, 0.03], 0.1, 0.012)],
  [/^(stucco|smooth)/, make([0.03, 0], 0.18, 0.018, true, false, 0.7)],
  [/^(concrete|castcrete|slab|roadconc)/, make([0.05, 0], 0.2, 0.012, true, true, 1.4, 0.0011, 0.75)],
  [/^asphalt/, make([0.06, 0], 0.18, 0.012, true, true, 1.1, 0.0022, 0.8)],
  [/^(pavers|brickpave|crazy)/, make([0.06, 0], 0.18, 0.02, false, true, 0.8)],
  [/^(tile|granite|terrazzo|tilebrick)/, make([0.03, 0], 0.15, 0.008)],
  [/^(seam|corrugated|shutter|rusted)/, make([0.04, 0], 0.18, 0.02)],
  [/^(metal|steel|plastic|plain)/, make([0.03, 0], 0.15, 0.012)],
  [/^fabric/, make([0.03, 0], 0.1, 0.05)],
  [/^(soil|wildgrass|lawn)/, make([0.12, 0.06], 0.1, 0, true)],
  [/^(wood|bitumen|paint)/, make([0.04, 0], 0.18, 0.01)],
];

export const recipeFor = (name: string): Recipe | null => RECIPES.find(([pattern]) => pattern.test(name))?.[1] ?? null;

const SIDE = 256;

/** Four independent cloudy noises that repeat without a seam, each with a mean of 0.5. */
export function noisePixels(side = SIDE): Uint8Array {
  const out = new Uint8Array(side * side * 4);
  let seed = 1975;
  const random = (): number => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  // Cubic weights and a random shift per octave. Plain blending between the points of a grid would show as a weave on the floor.
  const spline = (t: number): number[] => [(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6];
  for (let channel = 0; channel < 4; channel++) {
    const sum = new Float32Array(side * side);
    for (let cells = 5, weight = 1; cells <= side / 6; cells = Math.round(cells * 1.7), weight *= 0.72) {
      const grid = Float32Array.from({ length: cells * cells }, random);
      const shift = [random(), random()];
      const axis = (offset: number): { at: number[]; w: number[] }[] =>
        Array.from({ length: side }, (_, i) => {
          const u = (i * cells) / side + offset;
          const cell = Math.floor(u);
          return { at: [0, 1, 2, 3].map((k) => (cell + k) % cells), w: spline(u - cell) };
        });
      const [columns, rows] = shift.map(axis);
      // Along the rows first, then across them.
      const half = new Float32Array(cells * side);
      for (let y = 0; y < cells; y++) for (let x = 0; x < side; x++) for (let k = 0; k < 4; k++) half[y * side + x] += grid[y * cells + columns[x].at[k]] * columns[x].w[k];
      for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) for (let k = 0; k < 4; k++) sum[y * side + x] += weight * half[rows[y].at[k] * side + x] * rows[y].w[k];
    }
    const mean = sum.reduce((a, b) => a + b, 0) / sum.length;
    const spread = Math.sqrt(sum.reduce((a, b) => a + (b - mean) ** 2, 0) / sum.length);
    for (let i = 0; i < sum.length; i++) out[i * 4 + channel] = Math.min(255, Math.max(0, 127.5 + ((sum[i] - mean) / spread) * 46));
  }
  return out;
}

/** Side of the crack picture in metres, and the distance from a crack at which it ends. */
const CRACK_SPAN = 12;
const CRACK_REACH = 0.08;

/**
 * A few cracks that wander over the ground and branch. Repeats without a seam. The first number is the distance to the nearest crack.
 * The second one is the same with a sign for its side, around 128: it passes through the middle between two points of the picture, so the
 * crack can be drawn far finer than those. Beyond the end of a crack the sign jumps as well, but there the first number is large.
 */
export function crackPixels(side = 512): Uint8Array {
  const out = new Uint8Array(side * side * 2).fill(255);
  let seed = 77;
  const random = (): number => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const texel = CRACK_SPAN / side;
  const reach = Math.ceil(CRACK_REACH / texel);
  const mark = (ax: number, ay: number, bx: number, by: number): void => {
    const [dx, dy] = [bx - ax, by - ay];
    const [x0, y0] = [Math.floor(ax / texel), Math.floor(ay / texel)];
    for (let y = y0 - reach - 2; y <= y0 + reach + 2; y++) {
      for (let x = x0 - reach - 2; x <= x0 + reach + 2; x++) {
        const [px, py] = [(x + 0.5) * texel - ax, (y + 0.5) * texel - ay];
        const t = Math.min(1, Math.max(0, (px * dx + py * dy) / (dx * dx + dy * dy)));
        const value = Math.min(255, Math.round((Math.hypot(px - dx * t, py - dy * t) / CRACK_REACH) * 255));
        const i = (((y % side) + side) % side) * side + (((x % side) + side) % side);
        if (value >= out[i * 2]) continue;
        out[i * 2] = value;
        out[i * 2 + 1] = Math.round(128 + (dx * py - dy * px < 0 ? -0.5 : 0.5) * value * 0.99);
      }
    }
  };
  const walk = (x: number, y: number, heading: number, length: number, branches: boolean): void => {
    // The crack keeps its general way, and turns sharply at every stone.
    let drift = 0;
    for (let gone = 0; gone < length; ) {
      const step = 0.025 + random() * 0.06;
      drift = drift * 0.9 + (random() - 0.5) * 0.35;
      const way = heading + drift + (random() - 0.5) * 1.5;
      const [nx, ny] = [x + Math.cos(way) * step, y + Math.sin(way) * step];
      mark(x, y, nx, ny);
      [x, y] = [nx, ny];
      gone += step;
      if (branches && random() < 0.02) walk(x, y, heading + (random() < 0.5 ? -1 : 1) * (0.6 + random() * 0.7), 0.3 + random() * 1.1, false);
    }
  };
  for (let i = 0; i < 9; i++) walk(random() * CRACK_SPAN, random() * CRACK_SPAN, random() * Math.PI * 2, 1.5 + random() * 3.5, true);
  return out;
}

const VERTEX_PARS = /* glsl */ `varying vec3 vDetailPos;
varying vec3 vDetailNormal;
#ifdef DETAIL_WINDOW
  attribute vec4 aWindow;
  attribute vec4 aPane;
  varying vec4 vWindow;
  varying vec4 vPane;
#endif
`;
const VERTEX = /* glsl */ `#include <project_vertex>
{
  vec4 detailPlace = vec4( transformed, 1.0 );
  vec3 detailFacing = objectNormal;
  // Parts are drawn in batches, each with a matrix of its own that also unpacks its positions.
  #ifdef USE_BATCHING
    detailPlace = batchingMatrix * detailPlace;
    detailFacing = mat3( batchingMatrix ) * detailFacing;
  #endif
  #ifdef USE_INSTANCING
    detailPlace = instanceMatrix * detailPlace;
    detailFacing = mat3( instanceMatrix ) * detailFacing;
  #endif
  vDetailPos = ( modelMatrix * detailPlace ).xyz;
  vDetailNormal = mat3( modelMatrix ) * detailFacing;
  #ifdef DETAIL_WINDOW
    vWindow = aWindow * ${WINDOW_REACH.toFixed(1)};
    vPane = aPane * ${WINDOW_REACH.toFixed(1)};
  #endif
}
`;
const FRAGMENT_PARS = /* glsl */ `
varying vec3 vDetailPos;
varying vec3 vDetailNormal;
uniform sampler2D uDetailNoise;
uniform vec3 uDetailTone; // slow tone, fine tone, gloss
uniform float uDetailWaves;
uniform float uDetailWet; // 0 dry, 1 after rain
uniform float uDetailPuddles;
uniform vec2 uDetailRain; // how hard it rains now, and the seconds
/** Slope of the rings that drops leave on standing water: one drop at a time in each square of a hand's width. */
vec2 detailRings( vec2 at ) {
  vec2 slope = vec2( 0.0 );
  for ( int k = 0; k < 2; k ++ ) {
    vec2 q = at * ( k == 0 ? 4.6 : 3.1 ) + float( k ) * 7.3, cell = floor( q );
    float seed = fract( sin( dot( cell, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ), t = uDetailRain.y * 1.25 + seed * 9.0, n = floor( t ), age = t - n;
    vec2 middle = 0.3 + 0.4 * fract( sin( vec2( n + seed * 31.0, n * 1.7 + seed * 57.0 ) ) * 43758.5453 ), d = q - cell - middle;
    float far = length( d ), ring = far - age * 0.62;
    slope += d / max( far, 0.02 ) * sin( ring * 46.0 ) * exp( - ring * ring * 160.0 ) * ( 1.0 - age ) * ( 1.0 - age ) * ( 1.0 - smoothstep( 0.3, 0.5, max( abs( q.x - cell.x - 0.5 ), abs( q.y - cell.y - 0.5 ) ) ) );
  }
  return slope;
}
uniform float uDetailOut; // 1 while the visitor is under the open sky
uniform float uDetailLevel; // 0 off, 1 noises, 2 also the second look at each scan
uniform float uDetailGrain;
uniform float uDetailCalm;
uniform float uDetailCrackWidth;
uniform sampler2D uDetailCracks;
#ifdef DETAIL_WINDOW
  varying vec4 vWindow; // metres to the left, right, lower and upper edge of the window
  varying vec4 vPane; // and of the pane
  float detailCover = 0.0; // how much of a curtain or blind stands in the way
  vec3 detailCloth = vec3( 0.0 );
  vec3 detailRoom = vec3( 0.0 ); // how much of the light outside comes back out of the room
  vec3 detailLit = vec3( 0.0 ); // what its own lamps send out
#endif
float detailHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
${WEAR_PARS}
${WALL_WEAR_PARS}`;
const PLANE = /* glsl */ `
vec3 detailSide = abs( normalize( vDetailNormal ) );
bool detailFloor = detailSide.y > 0.6;
vec2 detailUv = detailFloor ? vDetailPos.xz : ( detailSide.x > detailSide.z ? vDetailPos.zy : vDetailPos.xy );
vec4 detailSlow = vec4( 0.0 );
vec4 detailFine = vec4( 0.0 );
float detailPuddle = 0.0;
vec2 detailGrain = vec2( 0.0 );
float detailPane = 0.0;
// Metres that one pixel covers, and how well things a few millimetres wide can be seen.
float detailPixel = max( length( dFdx( vDetailPos ) ), length( dFdy( vDetailPos ) ) );
float detailNear = 1.0 - smoothstep( 0.002, 0.009, detailPixel );
if ( uDetailLevel > 0.5 ) {
  detailSlow = texture2D( uDetailNoise, detailUv * 0.117 ) - 0.5;
  detailFine = texture2D( uDetailNoise, mat2( 0.86, 0.51, -0.51, 0.86 ) * detailUv * 0.71 + 0.31 ) - 0.5;
}
`;
// The turned copy shows other parts of the scan, so the eye finds no repeat.
const MAP = /* glsl */ `
#ifdef USE_MAP
  vec4 detailTexel = texture2D( map, vMapUv );
  #ifdef DETAIL_POURED
    if ( uDetailLevel > 0.5 ) {
      // Either copy will do, without blending: once both are even, no edge shows between them.
      vec2 detailAt = vMapUv, detailDx = dFdx( vMapUv ), detailDy = dFdy( vMapUv );
      #ifdef DETAIL_UNTILE
        if ( uDetailLevel > 1.5 && detailSlow.b + detailFine.a * 0.35 > 0.0 ) {
          const mat2 detailTwist = mat2( 0.80, -0.53, 0.53, 0.80 ) * 0.81;
          detailAt = detailTwist * vMapUv + 0.37;
          detailTexel = textureGrad( map, detailAt, detailTwist * detailDx, detailTwist * detailDy );
        }
      #endif
      // Each point against its neighbourhood, a few hands wide. What is left is the grain.
      vec2 detailSize = vec2( textureSize( map, 0 ) );
      float detailLod = 0.5 * log2( max( dot( detailDx * detailSize, detailDx * detailSize ), dot( detailDy * detailSize, detailDy * detailSize ) ) );
      vec3 detailLocal = textureLod( map, detailAt, max( 4.5, detailLod ) ).rgb;
      vec3 detailMean = textureLod( map, detailAt, 12.0 ).rgb;
      detailTexel.rgb *= mix( vec3( 1.0 ), detailMean / max( detailLocal, vec3( 0.05 ) ), uDetailCalm );
    }
  #elif defined( DETAIL_UNTILE )
    if ( uDetailLevel > 1.5 ) {
      vec4 detailOther = texture2D( map, mat2( 0.80, -0.53, 0.53, 0.80 ) * vMapUv * 0.81 + 0.37 );
      detailTexel = mix( detailTexel, detailOther, smoothstep( -0.02, 0.02, detailSlow.b + detailFine.a * 0.35 ) );
    }
  #endif
  diffuseColor *= detailTexel;
#endif
`;
const TONE = /* glsl */ `
diffuseColor.rgb *= max( 0.2, 1.0 + detailSlow.r * uDetailTone.x + detailFine.g * uDetailTone.y );
#if defined( DETAIL_GRAIN ) && defined( USE_NORMALMAP_TANGENTSPACE )
  // Slopes for the choice of the level are taken out here, because inside a branch they are undefined.
  const mat2 detailTurn = mat2( 0.80, 0.60, -0.60, 0.80 );
  vec2 detailFiner = detailTurn * vNormalMapUv * 3.3 + 0.19, detailFinerX = dFdx( detailFiner ), detailFinerY = dFdy( detailFiner );
  if ( uDetailLevel > 1.5 && detailNear > 0.0 ) {
    // The relief of the scan, 3.3 times finer and turned. The slopes are turned back.
    vec2 detailTilt = textureGrad( normalMap, detailFiner, detailFinerX, detailFinerY ).xy * 2.0 - 1.0;
    detailGrain = ( detailTilt * detailTurn ) * uDetailGrain * detailNear;
    // Little light gets out of the pores.
    diffuseColor.rgb *= 1.0 - 0.7 * min( length( detailGrain ), 0.45 );
  }
#endif
#ifdef DETAIL_POURED
  vec2 detailPlan = mat2( 0.94, 0.34, -0.34, 0.94 ) * vDetailPos.xz / ${CRACK_SPAN.toFixed(1)}, detailPlanX = dFdx( detailPlan ), detailPlanY = dFdy( detailPlan );
  if ( uDetailLevel > 0.5 && detailFloor && detailPixel < 0.03 ) {
    // Only some stretches of ground have cracked, and there the cracks run thin at both ends.
    float detailOpen = smoothstep( 0.03, 0.12, detailSlow.a );
    if ( detailOpen > 0.0 ) {
      vec2 detailLine = textureGrad( uDetailCracks, detailPlan, detailPlanX, detailPlanY ).rg;
      float detailApart = max( abs( detailLine.g - 0.50196 ) * 2.0, detailLine.r - 0.2 ) * ${CRACK_REACH.toFixed(3)};
      float detailWidth = uDetailCrackWidth * detailOpen * ( 1.0 + detailFine.r * 1.6 );
      float detailCrack = ( 1.0 - smoothstep( detailWidth, detailWidth + max( detailPixel, 0.001 ), detailApart ) ) * min( 1.0, detailWidth * 2.0 / detailPixel );
      // Dust gathers along the edges.
      diffuseColor.rgb *= ( 1.0 - 0.78 * detailCrack ) * ( 1.0 - 0.07 * detailOpen * ( 1.0 - smoothstep( 0.1, 0.45, detailLine.r ) ) );
    }
  }
#endif
`;
// Glazing. Behind dark glass lies a room of its own for each window: walls, floor, ceiling with its tubes, and the outlines of furniture, all found by
// following the view through the pane, so that they move against the frame when one walks past. Curtains and blinds hang a hand's breadth
// behind the glass. Obscured glass shows only whether there is light behind it. The dirt that no cloth reaches stays along the frame.
const BEHIND = /* glsl */ `#include <color_fragment>
#if defined( DETAIL_CLEAR ) || defined( DETAIL_MIRROR )
  detailPane = 7.0;
#elif defined( DETAIL_WINDOW ) && defined( BAKE_FIXED ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor ) {
    detailPane = floor( dot( vColor.rgb, vec3( 65535.0 ) ) + 0.5 );
    vec2 window = vec2( vWindow.x + vWindow.y, vWindow.z + vWindow.w );
    vec3 detailOut = normalize( vDetailNormal ), detailLook = normalize( vDetailPos - cameraPosition );
    float detailInto = - dot( detailLook, detailOut );
    if ( min( window.x, window.y ) > 0.12 && detailInto > 0.0 ) {
      vec3 along = normalize( vec3( - detailOut.z, 0.0, detailOut.x ) );
      // One number for each window: from its middle, its head and the plane it lies in.
      float id = mod( floor( ( dot( vDetailPos, along ) + ( vWindow.y - vWindow.x ) * 0.5 ) * 3.0 + 0.3717 ) + 71.0 * floor( ( vDetailPos.y + vWindow.w ) * 3.0 + 0.3717 ) + 37.0 * floor( dot( vDetailPos, detailOut ) + 0.3717 ), 4093.0 );
      vec3 way = vec3( dot( detailLook, along ), detailLook.y, max( detailInto, 0.06 ) );
      bool lamps = detailHash( id + 4.7 ) < mix( 0.16, 0.34, uLampNight );
      // Glass down to the floor under a canopy whose lamps burn is an entrance, and the hall behind it is lit as well.
      bool lobby = ( window.y > 2.1 || window.y > 1.5 && window.x < 1.1 ) && uLampNight > 0.5 && lampLight( vDetailPos + along * ( vWindow.y - vWindow.x ) * 0.5 + vec3( 0.0, ( vWindow.w - vWindow.z ) * 0.5, 0.0 ), detailOut ).g > 0.06;
      lamps = lamps || lobby;
      vec3 lampTone = detailHash( id + 6.1 ) < 0.6 ? vec3( 0.88, 1.0, 1.06 ) : vec3( 1.12, 0.96, 0.7 );
      float lampLevel = lamps ? 1.0 : 0.0;
      if ( uDetailLevel < 0.5 ) {
        // Weak machines get an even glow where a lamp is on.
        #ifdef DETAIL_PANE
          detailLit = vColor.rgb * lampTone * lampLevel * ( 0.09 + 0.14 * vWindow.z / window.y );
        #else
          detailLit = vec3( 0.17, 0.16, 0.14 ) * lampTone * lampLevel * ( 0.4 + 0.5 * vWindow.z / window.y );
        #endif
      } else {
      #ifdef DETAIL_PANE
        // Figured glass scatters what is behind it: brighter towards the ceiling, darker where furniture stands against it.
        float low = smoothstep( 0.0, 0.7, vWindow.z + detailSlow.g * 0.6 );
        detailLit = vColor.rgb * lampTone * lampLevel * mix( 0.45, 1.0, low ) * 0.5
          // The nearest tube is a soft patch of its own, somewhere in the upper half.
          * ( 0.22 + 0.4 * smoothstep( 0.1, 1.0, vWindow.z / window.y ) + 0.75 * exp( - pow( ( vWindow.w - window.y * 0.18 ) * 2.6, 2.0 ) - pow( ( vWindow.x - window.x * ( 0.25 + 0.5 * detailHash( id + 14.9 ) ) ) * 0.95, 2.0 ) ) );
        diffuseColor.rgb *= mix( 0.84, 1.0, low );
      #else
        float deep = 3.4 + 3.0 * detailHash( id + 1.3 );
        float up = 0.3 + 0.35 * detailHash( id + 2.9 ), down = lobby || window.y > 2.1 ? 0.06 : 0.85;
        vec2 beside = 0.25 + 2.2 * vec2( detailHash( id + 3.3 ), detailHash( id + 7.7 ) );
        vec3 start = vec3( vWindow.x, vWindow.z + down, 0.0 );
        float tx = ( way.x > 0.0 ? vWindow.y + beside.y : vWindow.x + beside.x ) / max( abs( way.x ), 1e-4 );
        float ty = ( way.y > 0.0 ? vWindow.w + up : vWindow.z + down ) / max( abs( way.y ), 1e-4 );
        float t = min( deep / way.z, min( tx, ty ) );
        vec3 paint = mix( vec3( 0.62, 0.57, 0.48 ), vec3( 0.52, 0.58, 0.54 ), detailHash( id + 5.9 ) );
        float tube = 0.0;
        if ( t == ty ) {
          paint = way.y > 0.0 ? vec3( 0.66 ) : vec3( 0.3, 0.26, 0.22 );
          if ( way.y > 0.0 ) {
            vec2 cell = abs( fract( ( start.xz + way.xz * t ) / vec2( 2.4, 1.7 ) + 0.37 ) - 0.5 ) * vec2( 2.4, 1.7 );
            float soft = 0.02 + detailPixel;
            tube = ( 1.0 - smoothstep( 0.58, 0.58 + soft, cell.x ) ) * ( 1.0 - smoothstep( 0.05, 0.05 + soft, cell.y ) );
          }
        }
        // Chairs, tables and cupboards as plain shapes in two rows, the far row first.
        for ( int k = 0; k < 2; k ++ ) {
          float far = k == 0 ? deep - 0.5 : 0.9 + 1.1 * detailHash( id + 8.3 ), tf = far / way.z;
          if ( tf < t ) {
            vec3 at = start + way * tf;
            float place = at.x / ( k == 0 ? 0.95 : 0.7 ), n = floor( place ), edge = abs( place - n - 0.5 );
            float high = ( k == 0 ? 0.8 + 1.1 * detailHash( n + id * 1.7 ) : 0.5 + 0.45 * detailHash( n + id * 2.3 ) ) * step( 0.3, detailHash( n * 3.1 + id ) );
            if ( at.y < high && edge < 0.44 ) {
              t = tf;
              tube = 0.0;
              paint = mix( vec3( 0.17, 0.12, 0.08 ), vec3( 0.2, 0.23, 0.26 ), detailHash( n * 5.3 + id ) ) * ( 0.7 + 0.5 * at.y / high );
            }
          }
        }
        float back = way.z * t;
        detailRoom = paint * ( 0.02 + 0.17 * exp( - back * 0.55 ) );
        // Lamps under the ceiling light the upper walls most, and the corners least.
        vec3 found = start + way * t;
        float aloft = clamp( found.y / ( window.y + up + down ), 0.0, 1.0 ), nook = min( min( found.x + beside.x, window.x + beside.y - found.x ), deep - back );
        detailLit = lampTone * lampLevel * ( paint * ( 0.13 + 0.34 * aloft * aloft ) * ( 0.55 + 0.45 * smoothstep( 0.0, 1.1, nook ) ) + tube * 2.4 );
        // Narrow panes in doors have nothing in front of the room.
        if ( window.x > 0.9 && window.y > 0.7 && ! lobby ) {
          float s = dot( vDetailPos + detailLook * ( 0.12 / way.z ), along ), kind = detailHash( id + 9.1 ), size = detailHash( id + 10.7 );
          vec2 across = vec2( vWindow.x + way.x * 0.12 / way.z, vWindow.w - way.y * 0.12 / way.z );
          vec3 cloth = detailHash( id + 11.3 ) < 0.5 ? mix( vec3( 0.66, 0.6, 0.48 ), vec3( 0.6, 0.6, 0.56 ), size ) : mix( vec3( 0.4, 0.5, 0.56 ), vec3( 0.5, 0.56, 0.44 ), size );
          if ( kind < 0.62 ) {
            // Curtains, drawn to the sides or almost shut.
            vec2 open = kind < 0.42 ? vec2( 0.1 + 0.3 * size, 0.1 + 0.3 * detailHash( id + 12.1 ) ) : vec2( 0.47, 0.5 );
            float fold = s * 52.0 + sin( s * 9.0 + id ) * 2.2;
            float hem = sin( fold * 0.5 ) * 0.02;
            detailCover = max( 1.0 - smoothstep( 0.0, 0.02 + detailPixel, across.x - window.x * open.x + hem ), 1.0 - smoothstep( 0.0, 0.02 + detailPixel, window.x * ( 1.0 - open.y ) - across.x + hem ) );
            detailCloth = cloth * mix( 0.62 + 0.38 * sin( fold ), 0.62, smoothstep( 0.02, 0.07, detailPixel ) );
          } else if ( kind < 0.82 ) {
            // A blind, let down part of the way.
            float drop = window.y * ( 0.2 + 0.8 * size ), slat = fract( across.y / 0.028 );
            detailCover = 1.0 - smoothstep( 0.0, 0.01 + detailPixel, across.y - drop );
            detailCloth = vec3( 0.62, 0.6, 0.55 ) * mix( 0.55 + 0.45 * slat, 0.78, smoothstep( 0.005, 0.014, detailPixel ) );
          }
          detailLit = mix( detailLit, detailCloth * lampTone * lampLevel * ( 0.16 + 0.24 * smoothstep( 0.0, 1.0, vWindow.z / window.y ) ), detailCover );
          detailRoom *= 1.0 - detailCover;
          diffuseColor.rgb += detailCloth * detailCover * 0.27;
        }
      #endif
        // Dust and old putty along the frame, more of it at the bottom.
        float rim = min( min( vPane.x, vPane.y ), min( vPane.z * 0.7, vPane.w ) );
        float film = ( 0.06 + 0.5 * exp( - max( rim, 0.0 ) * 55.0 ) ) * clamp( 0.75 + detailFine.r * 1.6 + detailSlow.g, 0.1, 1.4 );
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.36, 0.33, 0.28 ), film * 0.42 );
      }
    }
  }
#endif
${WEAR_LIGHTS}`;
// Both faces of a pane mirror, and most office glass has a film. One face alone looks like black card.
const PANE = /* glsl */ `#include <lights_physical_fragment>
#ifdef DETAIL_WINDOW
  #ifdef DETAIL_PANE
    material.specularColor = vec3( 0.075 );
  #elif defined( DETAIL_CLEAR )
    // The glazing of the library shows the sky as brightly as a mirror in the photographs. From inside nothing of it is seen.
    material.specularColor = vec3( mix( 0.1, 0.26, uDetailOut ) );
  #else
    material.specularColor = vec3( 0.1 );
  #endif
  material.specularColorBlended = mix( material.specularColor, diffuseColor.rgb, metalnessFactor );
#endif
`;
const GLOSS = /* glsl */ `#include <roughnessmap_fragment>
roughnessFactor += ( detailSlow.g + detailFine.b ) * uDetailTone.z + 0.5 * length( detailGrain );
#ifdef BAKE_SUN_MAP
  #ifdef DETAIL_POURED
    if ( uDetailLevel > 0.5 && detailFloor ) {
      // One point of the traced map is a hand wide, and its grain draws clouds on the road. Stains larger than a metre stay.
      float detailWear = textureLod( lightMap, vLightMapUv, 2.6 ).a * 2.0;
      diffuseColor.rgb *= mix( 1.0, detailWear / max( bakeWear, 0.2 ), 0.88 );
      bakeWear = mix( bakeWear, detailWear, 0.88 );
    }
  #elif defined( DETAIL_PAINTED )
    if ( uDetailLevel > 1.5 ) {
      // On paint the same dirt is a third fainter.
      float detailWear = mix( 1.0, bakeWear, 0.65 );
      diffuseColor.rgb *= detailWear / max( bakeWear, 0.2 );
      bakeWear = detailWear;
    }
  #endif
  roughnessFactor += 0.22 * ( 1.0 - clamp( bakeWear, 0.0, 1.0 ) );
#endif
#ifdef DETAIL_WEATHERED
  if ( uDetailLevel > 0.5 && ! detailFloor && detailSide.y < 0.4 ) {
    float detailSoil = 0.3;
    #ifdef BAKE_SUN_MAP
      detailSoil = clamp( 1.05 - bakeWear, 0.0, 0.7 );
    #endif
    // Every face was painted at another time. The tone follows from the plane it lies in.
    float detailPlaneAt = dot( vDetailPos, normalize( vDetailNormal ) );
    diffuseColor.rgb *= 1.0 + 0.03 * sin( detailPlaneAt * 23.0 ) + 0.010 * sin( detailPlaneAt * 9.0 + vec3( 0.0, 0.8, 1.9 ) );
    // Rain has left thin runs: many where the traced map is dark, a few elsewhere.
    float detailSky = 1.0;
    #ifdef BAKE_FIXED
      detailSky = dot( bakedLight().rgb, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) );
    #endif
    // Only where the sky is in sight, not in corridors, and each run has an end.
    float detailRain = smoothstep( 0.2, 0.42, detailSky + detailSlow.r * 0.3 ) * smoothstep( -0.22, 0.12, texture2D( uDetailNoise, detailUv * vec2( 0.31, 0.19 ) + 0.7 ).b - 0.5 );
    // Nor in rooms, however bright their lamps are.
    float detailAir = wearRoofed( vDetailPos ) ? 0.0 : 1.0;
    #ifdef BAKE_FIXED
      detailAir *= uBakeSky;
    #endif
    if ( wearClean( vDetailPos ) ) {
      detailAir *= 0.06;
      #ifdef BAKE_SUN_MAP
        diffuseColor.rgb *= mix( 1.0, 0.96 / max( bakeWear, 0.3 ), 0.85 );
      #endif
    }
    detailRain *= detailAir;
    detailSoil *= 0.35 + 0.65 * detailAir;
    float detailRunA = texture2D( uDetailNoise, vec2( detailUv.x * 0.83, detailUv.y * 0.022 ) ).r - 0.5;
    float detailRunB = texture2D( uDetailNoise, vec2( detailUv.x * 2.9 + 0.3, detailUv.y * 0.05 + 0.6 ) ).g - 0.5;
    float detailRun = smoothstep( 0.02, 0.32, detailRunA * 0.8 + detailRunB * 0.75 + detailSlow.g * 0.35 );
    float detailGrime = detailRun * detailRain * ( 0.05 + 0.62 * detailSoil ) + detailSoil * 0.35 * max( 0.0, detailFine.r + detailFine.b );
    // A roller has gone over some spots with paint from another tin.
    vec2 detailCell = detailUv / vec2( 3.7, 2.3 ), detailTile = floor( detailCell );
    float detailMend = detailHash( detailTile.x * 7.3 + detailTile.y * 31.7 + floor( detailPlaneAt * 0.5 ) );
    if ( detailMend < 0.24 ) {
      vec2 apart = abs( ( detailCell - detailTile - 0.5 ) * vec2( 3.7, 2.3 ) ) - vec2( 0.3 + detailMend * 2.6, 0.75 - detailMend * 2.0 );
      float inside = 1.0 - smoothstep( -0.03, 0.03, max( apart.x, apart.y ) + ( detailFine.a + detailSlow.a ) * 0.22 );
      diffuseColor.rgb *= 1.0 + inside * ( detailMend < 0.12 ? 0.045 : -0.05 );
      detailGrime *= 1.0 - 0.6 * inside;
      roughnessFactor -= 0.08 * inside;
    }
    diffuseColor.rgb *= 1.0 - detailGrime * vec3( 0.80, 0.90, 1.0 );
    roughnessFactor += 0.15 * detailGrime;
${WEAR_WALL}    #ifdef DETAIL_PAINTED
      if ( uDetailLevel > 1.5 && detailPixel < 0.006 ) {
        // Hairlines in the plaster.
        vec2 plan = detailUv.yx / 7.0 + 0.23;
        float open = smoothstep( 0.05, 0.16, detailSlow.a + detailSlow.r * 0.4 );
        vec2 line = textureLod( uDetailCracks, plan, 0.0 ).rg;
        float apart = max( abs( line.g - 0.50196 ) * 2.0, line.r - 0.2 ) * 0.047;
        diffuseColor.rgb *= 1.0 - 0.28 * open * ( 1.0 - smoothstep( 0.0004, 0.0012 + detailPixel * 0.6, apart ) ) * ( 1.0 - smoothstep( 0.003, 0.006, detailPixel ) );
      }
    #endif
  }
#endif
${WEAR_EAVE}${WEAR_METAL}${WEAR_LIFT}${WEAR_BRICK}
#ifdef DETAIL_WEATHERED
  // The undersides of roofs and floors have dull paint, and walls shine only a little.
  roughnessFactor = max( roughnessFactor, detailFloor ? ( vDetailPos.y > cameraPosition.y ? ( wearRoofed( vDetailPos ) ? 0.97 : 0.66 ) : 0.0 ) : mix( 0.4, 0.62, uLampNight ) ); // or a spot lamp close to the wall draws every dent of the scan
#endif
#ifdef DETAIL_TROD
  if ( uDetailLevel > 0.5 && detailFloor && vDetailPos.y < cameraPosition.y ) {
    // Polished by feet in broad bands, dull and dusty between them, with the scuffs of shoes and chairs.
    vec4 detailWide = texture2D( uDetailNoise, vDetailPos.xz * 0.031 + 0.4 ) - 0.5;
    float detailTrod = smoothstep( -0.14, 0.16, detailWide.r + detailSlow.b * 0.3 );
    roughnessFactor += mix( 0.13, -0.05, detailTrod );
    vec2 detailDrag = mat2( 0.62, 0.78, -0.78, 0.62 ) * vDetailPos.xz;
    float detailScuff = smoothstep( 0.17, 0.32, texture2D( uDetailNoise, detailDrag * vec2( 0.5, 5.0 ) ).a - 0.5 ) * smoothstep( 0.0, 0.2, detailSlow.r + detailFine.g * 0.5 );
    diffuseColor.rgb *= ( 1.0 - 0.10 * detailScuff * detailNear ) * mix( vec3( 0.93, 0.915, 0.89 ), vec3( 1.0 ), detailTrod );
    roughnessFactor += 0.16 * detailScuff;
  }
#endif
${WEAR_MAIN}
#ifdef BAKE_FIXED
  if ( uDetailWet > 0.0 && detailFloor && uBakeSky > 0.5 ) {
    // Rain falls where the traced light knows an open sky. Under a roof the ground stays dry.
    float detailSky = dot( bakedLight().rgb, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) );
    float detailWet = uDetailWet * smoothstep( 0.22, 0.42, detailSky + detailSlow.a * 0.12 );
    vec4 detailLow = texture2D( uDetailNoise, vDetailPos.xz * 0.043 + 0.13 ) - 0.5;
    detailPuddle = detailWet * uDetailPuddles * smoothstep( 0.13, 0.19, detailLow.r + detailSlow.b * 0.35 + detailFine.g * 0.06 );
    // Water fills the pores: the surface turns darker and smoother.
    diffuseColor.rgb *= 1.0 - detailWet * mix( 0.16, 0.38, uDetailPuddles ) - detailPuddle * 0.12;
    roughnessFactor = mix( roughnessFactor, mix( 0.62, 0.36 + detailFine.b * 0.25, uDetailPuddles ), detailWet );
    roughnessFactor = mix( roughnessFactor, 0.03, detailPuddle );
  }
#endif
roughnessFactor = clamp( roughnessFactor, 0.03, 1.0 );`;
const WAVES = /* glsl */ `#include <normal_fragment_maps>
{
  vec2 detailSlope = ( detailSlow.ba + detailFine.ra * 0.35 ) * uDetailWaves * 2.0;
  vec3 detailLean = detailFloor ? vec3( detailSlope.x, 0.0, detailSlope.y ) : ( detailSide.x > detailSide.z ? vec3( 0.0, detailSlope.y, detailSlope.x ) : vec3( detailSlope, 0.0 ) );
  ${WEAR_RELIEF}
  #ifdef DETAIL_WINDOW
    // No two panes hang alike in their frames.
    if ( detailPane > 0.0 ) detailLean += vec3( detailHash( detailPane + 1.7 ) - 0.5, detailHash( detailPane + 5.3 ) - 0.5, detailHash( detailPane + 8.9 ) - 0.5 ) * 0.045;
    // Each one is a little hollow or full, which bends what it mirrors.
    vec2 detailBow = clamp( vec2( vPane.x - vPane.y, vPane.z - vPane.w ), -1.2, 1.2 ) * ( detailHash( detailPane + 13.7 ) - 0.35 ) * 0.03;
    detailLean += vec3( - vDetailNormal.z * detailBow.x, detailBow.y, vDetailNormal.x * detailBow.x );
${WEAR_TILT}
    #ifdef DETAIL_PANE
      // The figure rolled into obscured glass.
      vec2 detailFigure = ( texture2D( uDetailNoise, detailUv * 14.0 ).rg - 0.5 ) * 0.035 * detailNear;
      detailLean += detailSide.x > detailSide.z ? vec3( 0.0, detailFigure.y, detailFigure.x ) : vec3( detailFigure, 0.0 );
    #endif
  #endif
  normal = normalize( normal + ( viewMatrix * vec4( detailLean, 0.0 ) ).xyz );
  #if defined( DETAIL_GRAIN ) && defined( USE_NORMALMAP_TANGENTSPACE )
    normal = normalize( normal + tbn * vec3( detailGrain, 0.0 ) );
  #endif
  normal = normalize( mix( normal, nonPerturbedNormal, detailPuddle ) );
  #ifdef DETAIL_PAINTED
    // Packed relief comes in small squares, which a lamp close to the face shows as blisters. Paint fills most of it, above all under a roof.
    normal = normalize( mix( normal, nonPerturbedNormal, detailFloor && vDetailPos.y > cameraPosition.y ? 0.85 : 0.45 ) );
  #endif
  if ( uDetailRain.x > 0.02 && detailPuddle > 0.02 && length( vViewPosition ) < 16.0 ) {
    vec2 rings = detailRings( vDetailPos.xz ) * detailPuddle * uDetailRain.x * 0.34;
    normal = normalize( normal + ( viewMatrix * vec4( rings.x, 0.0, rings.y, 0.0 ) ).xyz );
  }
}`;
// Level floors tell the mirror pass in render/layers.ts how smooth they are. Everything else writes one.
const MIRROR = /* glsl */ `#include <dithering_fragment>
#ifdef OPAQUE
  if ( normalize( vDetailNormal ).y > 0.97 ) gl_FragColor.a = smoothstep( 0.06, 0.46, roughnessFactor );
#endif`;

// A pane mirrors what stands across the yard, also under a canopy, where little light falls on it: trees and houses up to a ragged line,
// the sky above and the sunlit ground below. Added at the end of the lights, because the traced light rewrites the part before.
const YARD = /* glsl */ `
#if ( defined( DETAIL_WINDOW ) || defined( DETAIL_MIRROR ) ) && defined( BAKE_FIXED ) && defined( RE_IndirectSpecular ) && defined( USE_ENVMAP )
  #ifdef DETAIL_CLEAR
    float detailOpenAir = max( uBakeSky, uDetailOut );
  #else
    float detailOpenAir = uBakeSky;
  #endif
  if ( detailPane > 0.0 && detailOpenAir > 0.5 ) {
    vec3 detailMirror = inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix );
    float detailRise = detailMirror.y / max( length( detailMirror.xz ), 0.05 );
    vec3 detailAcross = vDetailPos + detailMirror * 25.0;
    vec4 detailTrees = textureLod( uDetailNoise, vec2( detailAcross.x + detailAcross.z, detailAcross.x - detailAcross.z ) * 0.011, 0.0 ) - 0.5;
    float detailSkyline = smoothstep( 0.0, 0.05, detailRise - 0.13 - detailTrees.r * 0.4 - detailTrees.g * 0.12 );
    #ifdef DETAIL_PANE
      detailSkyline = smoothstep( -0.25, 0.3, detailRise - 0.13 - detailTrees.r * 0.4 );
    #endif
    radiance = max( radiance, iblRadiance * 0.8 ) * mix( vec3( 0.36, 0.39, 0.32 ) * ( 1.0 + detailTrees.b * 1.4 ), vec3( 1.0 ), max( detailSkyline, 1.0 - smoothstep( -0.12, -0.02, detailRise ) ) );
  }
#endif
#include <lights_fragment_end>
#ifdef GROUND_SOFT
  // Blades stand up. In the shade they take in the light of the walls and the low sky from all sides, more than a flat floor does.
  reflectedLight.indirectDiffuse *= 1.45;
#endif
#if defined( DETAIL_WINDOW ) && defined( BAKE_FIXED )
  reflectedLight.indirectDiffuse += detailRoom * ( bakeLight.rgb * bakeTint + lampsHere( geometryNormal ) * 0.3 ) + detailLit * mix( 0.14, 0.36, uLampNight );
#endif`;
// Clear glass lets the room behind it through, but what it mirrors is as bright as on any other pane.
const CLEAR = /* glsl */ `#ifdef DETAIL_CLEAR
  outgoingLight += ( reflectedLight.directSpecular + reflectedLight.indirectSpecular ) * ( 1.0 / max( diffuseColor.a, 0.05 ) - 1.0 );
#endif
#include <opaque_fragment>`;

/** Floors with a picture or paint of their own, which the recipes above do not know. */
const POLISHED = /^(hunters_floor|court_floor|ri_court|floorwood|stagewood|maple|marble|tiles|travertine)$/;

/** Lets such a floor tell the mirror pass how smooth it is. */
export function polish(material: Material & MeshStandardMaterial): void {
  if (!POLISHED.test(material.name) || material.userData.polished === true) return;
  material.userData.polished = true;
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
    before.call(material, shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <dithering_fragment>',
      '#include <dithering_fragment>\n#ifdef OPAQUE\nif ( inverseTransformDirection( normal, viewMatrix ).y > 0.97 ) gl_FragColor.a = smoothstep( 0.06, 0.46, roughnessFactor );\n#endif',
    );
  };
  material.customProgramCacheKey = () => `${key}|polished`;
}

/** What lies on the ground wears in its own way. Only the model of the ground has lanes and kerbs, but there is turf in the courtyard as well. */
function groundFlags({ name, userData }: Material): [string, boolean][] {
  const ground = userData.group === 'ground';
  const earth = /^soil/.test(name) && !/texasphalt/.test(name);
  return [
    ['GROUND_HARD', ground && /texasphalt|^(asphalt|concrete|castcrete|slab|roadconc|pavers|brickpave|crazy)/.test(name)],
    ['GROUND_ROAD', ground && /^(tex)?(asphalt|concrete)/.test(name) && /asphalt|floor_02/.test(name)],
    ['GROUND_SOFT', /^(lawn|wildgrass)/.test(name) || (ground && earth)],
    ['GROUND_EARTH', ground && earth],
    ['GROUND_PAINT', ground && /^paint/.test(name)],
  ];
}

const LEVEL: Record<QualityLevel, number> = { low: 0, medium: 1, high: 2 };

function picture(t: DataTexture): DataTexture {
  t.wrapS = t.wrapT = RepeatWrapping;
  t.minFilter = LinearMipmapLinearFilter;
  t.magFilter = LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

export class SurfaceDetail {
  /** Marks on the walls use it as well. */
  readonly noise: DataTexture;
  private readonly cracks: DataTexture;
  private readonly level = { value: LEVEL.high };
  private readonly wet = { value: 0 };
  private readonly out = { value: 1 };
  private readonly rain = { value: new Vector2() };
  /** Phones skip the second look at each scan. */
  private readonly simple = typeof window !== 'undefined' && window.matchMedia?.('(pointer: coarse)').matches === true;

  /** ?detail=0 shows the bare scans, to compare. */
  readonly off = typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('detail') === '0';

  constructor() {
    this.noise = picture(new DataTexture(noisePixels(), SIDE, SIDE, RGBAFormat));
    this.cracks = picture(new DataTexture(crackPixels(), 512, 512, RGFormat));
  }

  /** Weak machines draw the bare scans. Takes effect at once, without new shaders. */
  setQuality(quality: QualityLevel): void {
    this.level.value = LEVEL[quality];
  }

  /** Whether the visitor stands outside: then shop windows mirror the yard. */
  setOutside(outside: boolean): void {
    this.out.value = outside ? 1 : 0;
  }

  setWet(share: number, rain = 0, seconds = 0): void {
    this.rain.value.set(rain, seconds % 1000);
    this.wet.value = share;
  }

  /** Adds detail to a material from surfaces.glb. Others stay as they are. */
  apply(material: Material & MeshStandardMaterial): void {
    const recipe = recipeFor(material.name);
    if (this.off || !recipe || material.userData.detail === true) return;
    material.userData.detail = true;
    const untile = recipe.untile && !this.simple;
    const clear = material.name.startsWith('GLASS_') && material.transparent;
    const flags = [
      ['UNTILE', untile],
      ['GRAIN', recipe.grain > 0 && !this.simple],
      ['POURED', recipe.cracks > 0],
      ['PAINTED', /^(stucco|smooth)/.test(material.name)],
      // Three kinds of panes: dark ones with a room behind, obscured ones, and clear ones before rooms that are really there.
      ['WINDOW', /^(GLASS_glass|pane)/.test(material.name) || clear],
      ['PANE', /^pane/.test(material.name)],
      ['CLEAR', clear],
      // Glazing that lets nothing through. Under a deep roof it still mirrors the bright sky across the yard.
      ['MIRROR', material.name === 'GLASS_mirror'],
      ['WEATHERED', /^(stucco|smooth|castcrete|concrete|slab)/.test(material.name)],
      ['EAVE', material.name.startsWith('castcrete')],
      ['METAL', /^(metal|steel)/.test(material.name)],
      ['BRICK', material.name.startsWith('tilebrick')],
      ['TROD', /^(tile|granite|terrazzo|smooth)/.test(material.name)],
      ...groundFlags(material),
    ].filter(([, on]) => on).map(([name]) => `#define ${String(name).startsWith('GROUND') ? '' : 'DETAIL_'}${name}\n`).join('');
    const before = material.onBeforeCompile;
    const key = material.customProgramCacheKey();
    const uniforms = {
      uDetailNoise: { value: this.noise },
      uDetailTone: { value: [...recipe.tone, recipe.gloss] },
      uDetailWaves: { value: recipe.waves },
      uDetailLevel: this.level,
      uDetailWet: this.wet,
      uDetailOut: this.out,
      uDetailRain: this.rain,
      uDetailPuddles: { value: recipe.puddles ? 1 : 0 },
      uDetailGrain: { value: recipe.grain },
      uDetailCalm: { value: recipe.calm },
      uDetailCrackWidth: { value: recipe.cracks },
      uDetailCracks: { value: this.cracks },
      ...wearUniforms,
    };
    material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
      before.call(material, shader, renderer);
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = flags + VERTEX_PARS + shader.vertexShader.replace('#include <project_vertex>', VERTEX);
      shader.fragmentShader = (flags + FRAGMENT_PARS + shader.fragmentShader)
        .replace('#include <map_fragment>', PLANE + MAP + TONE)
        .replace('#include <color_fragment>', BEHIND)
        .replace('#include <lights_physical_fragment>', PANE)
        .replace('#include <lights_fragment_end>', YARD)
        .replace('#include <opaque_fragment>', CLEAR)
        .replace('#include <roughnessmap_fragment>', GLOSS)
        .replace('#include <normal_fragment_maps>', WAVES)
        .replace('#include <dithering_fragment>', MIRROR);
    };
    material.customProgramCacheKey = () => `${key}|detail-${flags}`;
    material.needsUpdate = true;
  }

  dispose(): void {
    this.noise.dispose();
    this.cracks.dispose();
  }
}
