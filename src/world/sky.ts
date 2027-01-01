import { BackSide, Color, DataTexture, LinearFilter, Mesh, RepeatWrapping, RGBAFormat, ShaderMaterial, SphereGeometry, Texture, Vector3, Vector4 } from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { imageTexture } from '../core/images';
import { dropsCopies, freePicture, smallMemory } from '../core/memory';
import type { TimeOfDay } from '../types';

/** What blender/skies.py measured in each scanned sky. */
export interface SkyInfo {
  azimuthInPicture: number;
  elevation: number;
  sun: [number, number, number];
  sky: [number, number, number];
  /** Radiance just above the horizon. */
  haze: [number, number, number];
  /** Radiance = -ln(1 - code^2.2) / k. */
  k: number;
}
export interface SkyFiles {
  info: SkyInfo;
  picture: Texture;
  light: Texture;
  /** Its pictures are not here yet. */
  blank: boolean;
}
export type SkySet = Record<TimeOfDay, SkyFiles>;

export const TIMES: readonly TimeOfDay[] = ['morning', 'golden', 'night'];
/** Share of the picture's full height that the file holds, from the zenith down. */
const COVER = 0.56;

export const SKY_INFO = 'sky/sky.json';
export const skyFiles = (time: TimeOfDay): string[] => [`sky/${time}.webp`, `sky/${time}.hdr`];

type Bytes = (name: string) => ArrayBuffer;

/**
 * `file` returns the downloaded bytes of SKY_INFO, and of the skyFiles() of `times`. The other skies stay blank until fillSky().
 * `small`: the pictures come in the size for phones.
 */
export async function readSkies(times: readonly TimeOfDay[], file: Bytes, small = false): Promise<SkySet> {
  const info = JSON.parse(new TextDecoder().decode(file(SKY_INFO))) as Record<TimeOfDay, SkyInfo>;
  const skies = Object.fromEntries(TIMES.map((time) => [time, { info: info[time], picture: new Texture(), light: new Texture(), blank: true }])) as SkySet;
  await Promise.all(times.map((time) => fillSky(skies, time, file, small)));
  return skies;
}

export async function fillSky(skies: SkySet, time: TimeOfDay, file: Bytes, small = false): Promise<void> {
  const [image, glow] = skyFiles(time);
  const halve = smallMemory() && !small ? 1 : 0; // Phones have little graphics memory.
  const picture = await imageTexture(file(image), `${time}.webp`, { wrap: true, halve });
  if (dropsCopies()) freePicture(picture);
  const raw = new HDRLoader().parse(file(glow));
  const light = new DataTexture(raw.data, raw.width, raw.height, RGBAFormat, raw.type);
  light.wrapS = RepeatWrapping;
  light.minFilter = light.magFilter = LinearFilter;
  light.needsUpdate = true;
  Object.assign(skies[time], { picture, light, blank: false });
}

const VERTEX = /* glsl */ `
varying vec3 vDirection;
void main() {
  vDirection = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
  gl_Position.z = gl_Position.w; // Behind everything, however far that is.
}`;

const FRAGMENT = /* glsl */ `
#include <common>
uniform sampler2D uA;
uniform sampler2D uB;
uniform float uMix;
uniform vec2 uK;
uniform vec2 uTurn;
uniform vec2 uGain;
uniform vec3 uHaze;
uniform float uHazeTop;
uniform float uVeil;
uniform float uDim;
uniform vec3 uMoon;
uniform vec3 uSunDirection;
uniform vec3 uSunGlow;
uniform vec4 uStorm; // colour of rain clouds, and how much of the sky they cover
varying vec3 vDirection;

float veilCell( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float veilNoise( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( veilCell( i ), veilCell( i + vec2( 1.0, 0.0 ) ), f.x ), mix( veilCell( i + vec2( 0.0, 1.0 ) ), veilCell( i + 1.0 ), f.x ), f.y );
}
/** Low ragged clouds below an even grey layer. */
vec3 veil( vec3 d ) {
  vec2 at = d.xz / ( max( d.y, 0.0 ) + 0.16 );
  float n = 0.0, size = 0.5;
  for ( int i = 0; i < 5; i ++ ) { n += veilNoise( at ) * size; at = mat2( 1.6, 1.2, -1.2, 1.6 ) * at + 3.1; size *= 0.5; }
  return uStorm.rgb * mix( 0.72, 1.28, smoothstep( 0.25, 0.75, n ) ) * mix( 1.12, 0.92, smoothstep( 0.0, 0.7, d.y ) );
}

vec3 radiance( sampler2D map, vec3 d, float turn, float k ) {
  // North is -Z. The picture's left edge stands at the angle 'turn', and it runs clockwise.
  float azimuth = atan( d.x, - d.z );
  vec2 uv = vec2( ( azimuth - turn ) * RECIPROCAL_PI2, 0.5 - asin( clamp( d.y, -1.0, 1.0 ) ) * RECIPROCAL_PI );
  #ifdef PICTURE
    // Explicit derivatives, because the wrap at the picture's edge would pick the smallest mip there.
    vec2 dx = dFdx( uv ), dy = dFdy( uv );
    dx.x -= floor( dx.x + 0.5 ); dy.x -= floor( dy.x + 0.5 );
    uv.y = min( uv.y / COVER, 0.996 ); dx.y /= COVER; dy.y /= COVER;
    vec3 c = pow( textureGrad( map, uv, dx, dy ).rgb, vec3( 2.2 ) );
    return - log( 1.0 - min( c, vec3( 0.995 ) ) ) / k;
  #else
    return texture2D( map, uv ).rgb;
  #endif
}

void main() {
  vec3 d = normalize( vDirection );
  vec3 color = radiance( uA, d, uTurn.x, uK.x ) * uGain.x;
  if ( uMix > 0.0 ) color = mix( color, radiance( uB, d, uTurn.y, uK.y ) * uGain.y, uMix );
  #ifdef PICTURE
    if ( uDim > 0.0 ) {
      // The scan's moon is a wide burnt-out spot. It is pressed down to the sky around it, and a moon of the right size with a soft glow takes its place.
      color /= 1.0 + uDim * 32.0 * dot( color, vec3( 0.2126, 0.7152, 0.0722 ) );
      float off = acos( clamp( dot( d, uMoon ), -1.0, 1.0 ) );
      color += uDim * vec3( 1.0, 0.94, 0.84 ) * ( 0.8 * ( 1.0 - smoothstep( 0.0046, 0.0058, off ) ) + 0.05 * exp( - off / 0.03 ) + 0.012 * exp( - off / 0.12 ) );
    }
    float toSun = dot( d, uSunDirection );
    color += uSunGlow * ( smoothstep( 0.99996, 0.999985, toSun ) * 40.0 + pow( max( toSun, 0.0 ), 900.0 ) * 0.9 + pow( max( toSun, 0.0 ), 90.0 ) * 0.16 );
    if ( uStorm.w > 0.0 ) color = mix( color, veil( d ), uStorm.w );
    // Humid air pales the blue up to the zenith, and closes at the horizon.
    color = mix( uHaze, color, smoothstep( -0.012, uHazeTop, d.y ) * ( 1.0 - uVeil ) );
  #else
    if ( uStorm.w > 0.0 ) color = mix( color, veil( d ), uStorm.w );
  #endif
  gl_FragColor = vec4( color, 1.0 );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** A dome that shows a scanned sky, or feeds it to the image-based light. Fades between two skies. */
export class SkyDome {
  readonly mesh: Mesh<SphereGeometry, ShaderMaterial>;

  constructor(
    private readonly skies: SkySet,
    private readonly kind: 'picture' | 'light',
    radius: number,
  ) {
    const material = new ShaderMaterial({
      name: 'sky',
      side: BackSide,
      depthWrite: false,
      fog: false,
      toneMapped: kind === 'picture',
      defines: { COVER: COVER.toFixed(2), ...(kind === 'picture' ? { PICTURE: '' } : {}) },
      uniforms: {
        uA: { value: null }, uB: { value: null }, uMix: { value: 0 }, uK: { value: [1, 1] }, uTurn: { value: [0, 0] }, uGain: { value: [1, 1] },
        uHaze: { value: new Color() }, uHazeTop: { value: 0.24 }, uVeil: { value: 0 }, uDim: { value: 0 }, uMoon: { value: new Vector3(0, 1, 0) }, uSunDirection: { value: new Vector3(0, 1, 0) }, uSunGlow: { value: new Color(0) }, uStorm: { value: new Vector4(0, 0, 0, 0) },
      },
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
    });
    this.mesh = new Mesh(new SphereGeometry(radius, 48, 24), material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 10; // Last, so that only the sky that is really seen gets worked out.
    this.mesh.name = 'sky';
  }

  /** `turn`: compass angle at the picture's left edge, in radians. */
  set(a: TimeOfDay, b: TimeOfDay, mix: number, turn: Record<TimeOfDay, number>, gain: Record<TimeOfDay, number>): void {
    const u = this.mesh.material.uniforms;
    u.uA.value = this.skies[a][this.kind];
    u.uB.value = this.skies[b][this.kind];
    u.uMix.value = mix;
    u.uK.value = [this.skies[a].info.k, this.skies[b].info.k];
    u.uTurn.value = [turn[a], turn[b]];
    u.uGain.value = [gain[a], gain[b]];
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}

export function disposeSkies(skies: SkySet): void {
  for (const { picture, light } of Object.values(skies)) {
    picture.dispose();
    light.dispose();
  }
}
