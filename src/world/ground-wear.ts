import { DataTexture, RGBAFormat, type Texture, Vector4 } from 'three';
import { imageTexture } from '../core/images';
import { smallMemory } from '../core/memory';

/*
 * What use has done to the ground. blender/ground_wear.py draws a plan of the campus: red is rubber and oil from traffic, green the
 * nearness of an edge (1 at the edge, 0 from 1.6 m on), blue how much the trees drop. The noises of surface-detail.ts give it ragged
 * outlines. Lanes get dark, sand and moss gather at kerbs, earth and turf run into each other, paint chips, engines drip.
 */

const blank = (): DataTexture => {
  const t = new DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, RGBAFormat);
  t.needsUpdate = true;
  return t;
};

export const wearUniforms = {
  uDetailUse: { value: blank() as Texture },
  /** Least x and z, largest x and z. */
  uDetailBounds: { value: new Vector4(0, 0, 1, 1) },
};

/** The same plan for the processor, which strews leaves by it. A quarter as fine. */
export class WearMap {
  constructor(private readonly data: Uint8ClampedArray, private readonly side: number, private readonly bounds: Vector4) {}

  /** Traffic, nearness of an edge, and fallen leaves at a point, each 0 to 1. */
  at(x: number, z: number, out: [number, number, number]): [number, number, number] {
    const { x: x0, y: z0, z: x1, w: z1 } = this.bounds;
    const i = Math.floor(((x - x0) / (x1 - x0)) * this.side);
    const j = Math.floor(((z - z0) / (z1 - z0)) * this.side);
    const inside = i >= 0 && j >= 0 && i < this.side && j < this.side;
    for (let k = 0; k < 3; k++) out[k] = inside ? this.data[(j * this.side + i) * 4 + k] / 255 : 0;
    return out;
  }
}

/** Null without the file: then the ground stays cleaner. */
export async function loadWear(url: string, bounds: [number, number, number, number]): Promise<WearMap | null> {
  try {
    const response = await fetch(url);
    if (!response.ok) return null;
    const t = await imageTexture(await response.arrayBuffer(), url, { halve: smallMemory() ? 1 : 0 });
    t.anisotropy = 4;
    wearUniforms.uDetailUse.value.dispose();
    wearUniforms.uDetailUse.value = t;
    wearUniforms.uDetailBounds.value.set(...bounds);
    const side = 1024;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = side;
    const context = canvas.getContext('2d', { willReadFrequently: true });
    if (!context) return null;
    context.drawImage(t.image as CanvasImageSource, 0, 0, side, side);
    return new WearMap(context.getImageData(0, 0, side, side).data, side, wearUniforms.uDetailBounds.value.clone());
  } catch (error) {
    console.warn('The plan of the wear did not load, so the ground stays cleaner.', error);
    return null;
  }
}

export function disposeWear(): void {
  wearUniforms.uDetailUse.value.dispose();
  wearUniforms.uDetailUse.value = blank();
}

export const WEAR_PARS = /* glsl */ `
#if defined( GROUND_HARD ) || defined( GROUND_SOFT ) || defined( GROUND_PAINT )
uniform sampler2D uDetailUse;
uniform vec4 uDetailBounds;
float groundRelief = 0.0;
vec4 groundTiny = vec4( 0.0 );
/** A small round spot in some of the squares of a grid: 1 inside. */
float groundSpot( vec2 at, float size, float share, float small, float large, float ragged ) {
  vec2 q = at / size, cell = floor( q );
  float a = fract( sin( dot( cell, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ), b = fract( a * 57.31 ), c = fract( a * 137.7 ), d = fract( a * 311.3 );
  if ( a > share ) return 0.0;
  float r = mix( small, large, d * d ), far = length( ( q - cell - 0.2 - 0.6 * vec2( b, c ) ) * size ) + ragged * r;
  return 1.0 - smoothstep( r * 0.2, r, far );
}
#endif
`;

/** Goes after the paint and the traced dirt are known, and before the light. */
export const WEAR_MAIN = /* glsl */ `
#if defined( GROUND_HARD ) || defined( GROUND_SOFT )
if ( uDetailLevel > 0.5 && detailFloor && vDetailNormal.y > 0.0 ) {
  vec2 groundAt = vDetailPos.xz;
  vec3 use = texture2D( uDetailUse, ( groundAt - uDetailBounds.xy ) / ( uDetailBounds.zw - uDetailBounds.xy ) ).rgb;
  vec4 wide = texture2D( uDetailNoise, mat2( 0.62, 0.78, -0.78, 0.62 ) * groundAt * 0.029 + 0.4 ) - 0.5;
  groundTiny = texture2D( uDetailNoise, mat2( 0.93, -0.37, 0.37, 0.93 ) * groundAt * 3.7 + 0.17 ) - 0.5;
  // From afar the small noises would show their repeat as a weave.
  groundTiny *= 1.0 - smoothstep( 0.008, 0.035, detailPixel );
  vec4 fine = detailFine * ( 1.0 - smoothstep( 0.03, 0.12, detailPixel ) );
  // Two noises whose repeats never meet: one alone draws rows across a lawn.
  vec4 other = ( texture2D( uDetailNoise, mat2( 0.36, 0.93, -0.93, 0.36 ) * groundAt * 0.433 + 0.71 ) - 0.5 ) * ( 1.0 - smoothstep( 0.06, 0.2, detailPixel ) );
  fine = fine * 0.62 + other.brga * 0.72;
  #ifdef GROUND_HARD
    float even = dot( diffuseColor.rgb, vec3( 0.333 ) );
    // Years of feet, tyres and rain: grey-brown stains whose outlines break up on the grain, and rubbed pale places between them.
    // Most of it lies where wheels pass and where water runs off, so the marks follow the lanes and the kerbs. Elsewhere they are faint.
    float grime = smoothstep( 0.02, 0.36, detailSlow.r * 0.45 + wide.g * 0.40 + fine.g * 0.85 + groundTiny.r * 0.55 ) * clamp( 0.34 + 1.1 * use.r + 0.7 * smoothstep( 0.55, 1.0, use.g ), 0.0, 1.0 );
    float rubbed = smoothstep( 0.04, 0.38, detailSlow.a * 0.45 + wide.r * 0.35 + fine.b * 0.85 + groundTiny.g * 0.6 );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.70, 0.685, 0.65 ), grime ) * ( 1.0 + 0.15 * rubbed * ( 1.0 - grime ) );
    // Rubber lies in the lanes, in smears along the way that wheels take.
    float rubber = clamp( use.r * ( 1.05 + wide.b * 0.6 + detailSlow.g * 0.5 + fine.r * 0.9 + groundTiny.b * 0.8 ), 0.0, 1.0 );
    diffuseColor.rgb *= 1.0 - rubber * vec3( 0.46, 0.455, 0.44 );
    roughnessFactor -= 0.10 * rubber;
    // Engines drip where cars stand and wait.
    float oil = uDetailLevel < 1.5 ? 0.0 : groundSpot( groundAt, 0.83, 0.03 + 0.42 * use.r, 0.02, 0.15, fine.a * 2.4 + groundTiny.a * 1.4 );
    oil = max( oil, 0.7 * smoothstep( 0.55, 0.85, use.r + detailSlow.b * 0.5 + fine.g * 0.3 ) );
    diffuseColor.rgb *= 1.0 - 0.46 * oil;
    roughnessFactor -= 0.22 * oil;
    // Sand and dust that rain has washed to the kerbs, damp dirt and moss right in the corner.
    float toEdge = use.g + detailSlow.b * 0.55 + wide.a * 0.45 + fine.a * 0.4 + groundTiny.a * 0.15;
    float dust = smoothstep( 0.42, 1.15, toEdge );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.305, 0.258, 0.190 ) * ( 1.0 + groundTiny.g * 0.7 ) * mix( 1.0, even * 3.4, 0.55 ), 0.50 * dust );
    float corner = smoothstep( 0.86, 1.02, use.g + detailSlow.r * 0.16 + fine.r * 0.22 + groundTiny.r * 0.12 );
    diffuseColor.rgb = mix( diffuseColor.rgb, mix( vec3( 0.085, 0.074, 0.052 ), vec3( 0.062, 0.075, 0.028 ), smoothstep( 0.0, 0.2, detailSlow.g ) ), 0.62 * corner );
    roughnessFactor += 0.2 * max( dust, corner );
    // Under trees leaves rot and stain the ground. Crumbs of them lie about.
    float rot = use.b * smoothstep( -0.30, 0.35, detailSlow.b + wide.r * 0.5 + fine.b * 0.5 + 0.25 * use.g );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.66, 0.60, 0.50 ), rot );
    float crumbs = smoothstep( 0.20, 0.30, groundTiny.b + fine.r * 0.55 + 0.16 * dust + 0.20 * rot - 0.06 );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.115, 0.075, 0.038 ) * ( 1.0 + 2.0 * groundTiny.r ), 0.7 * crumbs * max( rot, dust * 0.2 ) );
    if ( uDetailLevel > 1.5 && detailPixel < 0.012 ) {
      // Old chewing gum and small stains, only where people walk about.
      float gum = groundSpot( groundAt + 3.3, 0.61, 0.24, 0.007, 0.024, fine.r );
      diffuseColor.rgb *= 1.0 - 0.45 * gum * ( 1.0 - smoothstep( 0.006, 0.012, detailPixel ) );
    }
    groundRelief = 0.055 * ( 1.0 - rubber * 0.5 );
  #else
    float ragged = detailSlow.a * 0.9 + fine.b * 0.9 + groundTiny.g * 0.6;
    float tufts = groundTiny.r * 1.1 + groundTiny.b * 0.6 + fine.g * 0.65;
    float bare = 0.5 + ragged * 1.7 + 0.25 * use.b;
    const vec3 turf = vec3( 0.150, 0.192, 0.044 );
    vec3 earth = vec3( 0.185, 0.137, 0.083 ) * ( 1.0 + 0.7 * groundTiny.a + 0.5 * detailSlow.g );
    #ifdef GROUND_EARTH
      // Turf creeps in from the rim.
      bare = clamp( bare + ( 1.0 - use.g ) * 3.4, 0.0, 1.0 );
      diffuseColor.rgb = mix( turf * ( 1.0 + 0.9 * tufts ), diffuseColor.rgb * ( 1.0 + 0.45 * groundTiny.a + 0.35 * fine.r ), smoothstep( 0.15, 0.85, bare ) );
    #else
      bare = clamp( bare - ( 1.0 - use.g ) * 3.4, 0.0, 1.0 );
      // Thin places, where many feet pass or little light comes.
      float thin = smoothstep( 0.10, 0.36, wide.b * 0.30 + detailSlow.a * 0.25 + fine.b * 0.95 + groundTiny.g * 0.8 + 0.10 * use.b );
      // Mown turf is a mix: old straw, fresh shoots, and the darker rosettes of weeds.
      float straw = smoothstep( -0.04, 0.34, wide.r * 0.28 + detailSlow.g * 0.25 + fine.r * 0.95 + groundTiny.a * 0.8 );
      float weeds = smoothstep( 0.10, 0.26, detailSlow.r * 0.25 + fine.a * 0.95 + groundTiny.b * 0.5 );
      vec3 grown = diffuseColor.rgb * ( 1.0 + 1.0 * tufts );
      float body = dot( diffuseColor.rgb, vec3( 0.4, 0.5, 0.1 ) );
      grown = mix( grown, body * vec3( 1.42, 1.22, 0.55 ) * ( 1.0 + 0.8 * tufts ), 0.42 * straw );
      grown = mix( grown, body * vec3( 0.52, 0.86, 0.22 ) * ( 1.0 + 1.1 * groundTiny.g ), 0.42 * weeds );
      diffuseColor.rgb = mix( grown, earth, max( smoothstep( 0.2, 0.85, bare ) * 0.85, thin * 0.40 ) );
    #endif
    float fallen = use.b * smoothstep( 0.17, 0.27, groundTiny.b + fine.r * 0.6 + 0.10 * use.b );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.185, 0.112, 0.050 ) * ( 1.0 + 2.4 * groundTiny.r ), 0.75 * fallen );
    groundRelief = 0.20;
  #endif
  diffuseColor.rgb = max( diffuseColor.rgb, vec3( 0.012 ) );
} else if ( detailFloor && vDetailNormal.y > 0.0 ) {
  // Phones get the same stains, lanes and edges in broad strokes, for two looks at a picture.
  vec3 use = texture2D( uDetailUse, ( vDetailPos.xz - uDetailBounds.xy ) / ( uDetailBounds.zw - uDetailBounds.xy ) ).rgb;
  vec4 blot = texture2D( uDetailNoise, mat2( 0.62, 0.78, -0.78, 0.62 ) * vDetailPos.xz * 0.37 ) - 0.5;
  #ifdef GROUND_HARD
    diffuseColor.rgb *= ( 1.0 - vec3( 0.24, 0.25, 0.28 ) * smoothstep( 0.0, 0.3, blot.r ) * clamp( 0.45 + use.r + 0.5 * use.g, 0.0, 1.0 ) + 0.07 * smoothstep( 0.05, 0.3, blot.g ) ) * ( 1.0 - 0.36 * clamp( use.r * ( 1.0 + 2.0 * blot.b ), 0.0, 1.0 ) );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.25, 0.21, 0.15 ), 0.42 * smoothstep( 0.45, 1.1, use.g + blot.a * 0.9 ) );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.66, 0.60, 0.50 ), use.b * smoothstep( -0.3, 0.3, blot.b ) );
  #else
    float bare = 0.5 + blot.a * 2.2;
    #ifdef GROUND_EARTH
      diffuseColor.rgb = mix( vec3( 0.150, 0.192, 0.044 ), diffuseColor.rgb, clamp( bare + ( 1.0 - use.g ) * 3.4, 0.0, 1.0 ) );
    #else
      diffuseColor.rgb = mix( diffuseColor.rgb * ( 1.0 + 0.6 * blot.g ), dot( diffuseColor.rgb, vec3( 0.4, 0.5, 0.1 ) ) * vec3( 1.62, 1.36, 0.62 ), 0.38 * smoothstep( 0.0, 0.35, blot.r ) );
      diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.185, 0.146, 0.098 ), 0.8 * clamp( bare - ( 1.0 - use.g ) * 3.4, 0.0, 1.0 ) );
    #endif
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.185, 0.112, 0.050 ), 0.35 * use.b );
  #endif
}
#elif defined( GROUND_PAINT )
if ( uDetailLevel > 0.5 ) {
  groundTiny = texture2D( uDetailNoise, mat2( 0.93, -0.37, 0.37, 0.93 ) * detailUv * 3.7 + 0.17 ) - 0.5;
  // Paint on kerbs and roads has gone thin, chipped down to the concrete, and is grey with rubber.
  float gone = smoothstep( 0.10, 0.24, detailSlow.r * 0.45 + detailFine.r * 0.75 + groundTiny.g * 0.75 );
  diffuseColor.rgb *= 1.0 + 0.5 * groundTiny.r + 0.35 * detailFine.b;
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.235, 0.218, 0.188 ) * ( 1.0 + groundTiny.a ), 0.80 * gone );
  float soot = smoothstep( 0.0, 0.40, detailSlow.g + detailFine.g * 0.8 + groundTiny.b * 0.5 );
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.68, 0.655, 0.61 ), soot );
  roughnessFactor += 0.15 * gone;
  groundRelief = 0.05;
}
#endif
`;

/** Relief that a low sun or a view along the ground brings out. */
export const WEAR_RELIEF = /* glsl */ `
#if defined( GROUND_HARD ) || defined( GROUND_SOFT ) || defined( GROUND_PAINT )
  if ( detailFloor ) detailLean += vec3( detailFine.g + groundTiny.r * 1.6, 0.0, detailFine.b + groundTiny.g * 1.6 ) * groundRelief * ( 1.0 - smoothstep( 0.02, 0.12, detailPixel ) );
#endif
`;
