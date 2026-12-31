import { type Material, type Matrix4, Vector2, Vector4, type WebGLProgramParametersWithUniforms } from 'three';

/*
 * One wind for everything outdoors. Puffs of it run across the campus at the speed of a light breeze, so a gust reaches one tree after
 * the other, then the grass below, then the flags. The graphics card and the code here work it out from the same numbers.
 */

/** Where the wind blows to, as [x, z]. Rain falls the same way. */
const AIM = [0.932, 0.363] as const;
/** The middle of the wind's strength. It runs from nearly nothing to about 1.1. */
const MEAN = 0.4;
/** Waves of strength: height, how often along and across the wind in radians for each metre, and how fast in radians a second. */
const WAVES = {
  spell: { high: 0.32, along: 0.085, speed: 0.42 },
  puff: { high: 0.24, along: 0.21, speed: 1.0 },
  ripple: { high: 0.09, along: 0.55, across: 0.3, speed: 2.4 },
} as const;
const LEAST = 0.05;
const LONG = 6.283185307179586;
/** Seconds after which the clock of the shaders starts again. They count in single precision, and a day is too long for that. */
export const ROUND = 7200;

/** Shared by everything that moves in the wind, so one write per frame moves all of it. */
export const windUniforms = {
  uWindTime: { value: 0 },
  uWindStrength: { value: 1 },
  /** Where a plant stands within its packed box, and the two sizes of a packed unit that the models use. Zero where nothing is packed. */
  uWindRoot: { value: new Vector4() },
  uWindUnits: { value: new Vector2() },
};

/** `strength`: 0 for people who ask for less motion. */
export function setWind(seconds: number, strength: number): void {
  windUniforms.uWindTime.value = seconds % ROUND;
  windUniforms.uWindStrength.value = strength;
}

/** How strong the wind is at a place, 0 to about 1.1. */
export function gustAt(x: number, z: number, seconds: number): number {
  const t = seconds % ROUND;
  const u = x * AIM[0] + z * AIM[1];
  const v = z * AIM[0] - x * AIM[1];
  const { spell, puff, ripple } = WAVES;
  const g =
    MEAN +
    spell.high * Math.sin(u * spell.along - t * spell.speed + 1.4 * Math.sin(v * 0.06 + t * 0.05)) +
    puff.high * Math.sin(u * puff.along - t * puff.speed + 1.7 * Math.sin(v * 0.045 - t * 0.08)) +
    ripple.high * Math.sin(u * ripple.along - t * ripple.speed + v * ripple.across);
  return Math.max(g, LEAST);
}

export const windAim: readonly [number, number] = AIM;

const f = (n: number): string => (Number.isInteger(n) ? `${n}.0` : String(n));

/** The same for shaders. */
export const GUST = /* glsl */ `
uniform float uWindTime;
uniform float uWindStrength;
const vec2 WIND_AIM = vec2( ${f(AIM[0])}, ${f(AIM[1])} );
float windGustAt( vec2 p ) {
  float u = dot( p, WIND_AIM ), v = p.y * WIND_AIM.x - p.x * WIND_AIM.y, t = uWindTime;
  vec3 w = sin( vec3(
    u * ${f(WAVES.spell.along)} - t * ${f(WAVES.spell.speed)} + 1.4 * sin( v * 0.06 + t * 0.05 ),
    u * ${f(WAVES.puff.along)} - t * ${f(WAVES.puff.speed)} + 1.7 * sin( v * 0.045 - t * 0.08 ),
    u * ${f(WAVES.ripple.along)} - t * ${f(WAVES.ripple.speed)} + v * ${f(WAVES.ripple.across)} ) );
  return max( ${f(MEAN)} + dot( w, vec3( ${f(WAVES.spell.high)}, ${f(WAVES.puff.high)}, ${f(WAVES.ripple.high)} ) ), ${f(LEAST)} ) * uWindStrength;
}
`;

const PLANT_HEAD = /* glsl */ `${GUST}
uniform vec4 uWindRoot;
uniform vec2 uWindUnits;
`;

/*
 * A plant bends the way it is built. The stem hardly moves near the ground. The crown leans away from a gust and swings back in a time
 * of its own. Every bough nods about its foot on the stem, the longer the more, and each at another moment. Twigs at its end tremble
 * faster. Everything follows from the place alone, so leaves, boughs and stem stay together.
 */
const PLANT = /* glsl */ `
#include <begin_vertex>
#ifdef USE_INSTANCING
  mat4 leafPlant = modelMatrix * instanceMatrix;
#else
  mat4 leafPlant = modelMatrix;
#endif
vec3 leafPlace = ( leafPlant * vec4( position, 1.0 ) ).xyz;
float leafUnit = length( leafPlant[ 0 ].xyz );
// The packed box of all plants begins a little below the ground.
float leafHeight = max( position.y * leafUnit - 0.4, 0.0 );
{
  // The packed unit without the size of this copy. Its two values lie far enough apart to tell them from each other.
  float windUnit = leafUnit > sqrt( uWindUnits.x * uWindUnits.y ) ? uWindUnits.y : uWindUnits.x;
  vec2 windRoot = ( leafPlant * vec4( windUnit > 0.0 ? uWindRoot.xyz / windUnit : vec3( 0.0 ), 1.0 ) ).xz;
  float windOwn = fract( sin( dot( floor( windRoot * 4.0 + 0.5 ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
  vec2 windOut = leafPlace.xz - windRoot;
  float windLimb = length( windOut );
  // The windward side of a crown feels a gust first.
  float windGust = windGustAt( leafPlace.xz );
  float windTurn = windOwn * ${f(LONG)};
  float windLean = 0.055 * pow( min( leafHeight, 16.0 ) * 0.1, 1.5 ) * windGust;
  // It blows harder higher up, where fronds and thin boughs also stand free.
  float windFree = 0.85 + 1.25 * smoothstep( 2.5, 11.0, leafHeight );
  float windBough = min( 0.032 * windLimb, 0.14 ) * windFree * windGust * smoothstep( 0.2, 1.4, leafHeight );
  float windTwig = min( 0.012 * min( leafHeight, 1.6 ) , 0.016 ) * smoothstep( 0.1, 0.9, windLimb + 0.12 * leafHeight ) * windGust;
  vec4 windWave = sin( vec4(
    uWindTime * ( 1.5 + 0.7 * windOwn ) + windTurn,
    uWindTime * ( 2.7 + 0.8 * windOwn ) + dot( leafPlace, vec3( 0.95, 0.55, 1.05 ) ) + windTurn,
    uWindTime * 4.4 + dot( leafPlace, vec3( -1.5, 1.1, 1.3 ) ),
    uWindTime * 10.3 + dot( leafPlace, vec3( 4.3, 3.1, -3.9 ) ) ) );
  float windNod = 0.7 * windWave.y + 0.4 * windWave.z;
  vec3 windPush = vec3( WIND_AIM * ( windLean * ( 1.0 + 0.9 * windWave.x ) + windBough * ( 0.35 + 0.55 * windNod ) ), 0.0 ).xzy;
  windPush.xz += vec2( - WIND_AIM.y, WIND_AIM.x ) * ( 0.45 * windLean * windWave.x + 0.4 * windBough * windWave.z );
  windPush.y += windBough * windNod;
  windPush += windTwig * vec3( windWave.w, 0.8 * windWave.z, - windWave.w );
  // From the world back into the packed units of the plant.
  transformed += ( windPush * mat3( leafPlant ) ) / ( leafUnit * leafUnit );
}
`;

/** Bends a plant, or its shadow. Leaves `leafPlant`, `leafPlace`, `leafUnit` and `leafHeight` for what follows. */
export function bendPlant(shader: WebGLProgramParametersWithUniforms): void {
  Object.assign(shader.uniforms, windUniforms);
  shader.vertexShader = PLANT_HEAD + shader.vertexShader.replace('#include <begin_vertex>', PLANT);
}

/** Stems, boughs and leaf stalks move with the leaves on them. */
export const isStem = (m: Material): boolean => /^(BARK_|PALM_trunk|PLANT_stalk)/.test(m.name);

export function dressStem(material: Material): void {
  if (material.userData.windy === true) return;
  material.userData.windy = true;
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    bendPlant(shader);
  };
  material.customProgramCacheKey = () => `${key}|stem`;
  material.needsUpdate = true;
}

/** Tells the shader where the plants stand in their packed box. `local`: from packed units to metres. Call it for each of their shapes. */
export function learnPacking(local: Matrix4): void {
  const e = local.elements;
  const unit = Math.hypot(e[0], e[1], e[2]);
  if (unit > 0.02) return; // Not packed.
  windUniforms.uWindRoot.value.set(-e[12], -e[13], -e[14], 0);
  const { value } = windUniforms.uWindUnits;
  if (value.x === 0) value.set(unit, unit);
  else value.set(Math.min(value.x, unit), Math.max(value.y, unit));
}

/**
 * The leaves in one picture do not move as a sheet: each trembles by a trifle on its own, and shows more or less of its shiny side.
 * `leafShiver` is a shift within the picture, `leafGlint` a factor for the light.
 */
export const SHIVER_VERTEX = 'varying vec3 vLeafWind;\n';
export const SHIVER_PLACE = 'vLeafWind = vec3( leafPlace.x + leafPlace.z, leafPlace.y, windGustAt( leafPlace.xz ) );\n';
export const SHIVER_FRAGMENT = /* glsl */ `
varying vec3 vLeafWind;
uniform float uWindTime;
vec2 leafShiver( vec2 uv ) {
  vec2 cell = uv * 34.0 + vLeafWind.xy * 0.7;
  return vLeafWind.z * 0.0016 * sin( uWindTime * vec2( 9.1, 7.7 ) + cell.yx * vec2( 1.0, 1.3 ) + 2.0 * sin( cell ) );
}
float leafGlint( vec2 uv ) {
  return 1.0 + 0.16 * vLeafWind.z * sin( uWindTime * 6.3 + dot( vLeafWind.xy, vec2( 5.3, 6.1 ) ) + 2.2 * sin( uv.x * 41.0 + uv.y * 37.0 ) );
}
`;
