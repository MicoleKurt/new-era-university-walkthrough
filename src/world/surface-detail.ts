import {
  LinearFilter,
  LinearMipmapLinearFilter,
  type Material,
  type MeshStandardMaterial,
  RepeatWrapping,
  RGBAFormat,
  DataTexture,
  type WebGLProgramParametersWithUniforms,
} from 'three';
import type { QualityLevel } from '../types';

/*
 * A small picture of four noises, made here instead of downloaded, varies the gloss and relief of walls, floors and windows
 * and breaks the repeat of the scans. It hardly touches the tone: clouds of light and dark are what gives a drawn surface
 * away. Colour comes from the scans, dirt from the traced maps; where they are dark, the gloss goes as well.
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
}

const make = (tone: [number, number], gloss: number, waves: number, untile = false, puddles = false): Recipe => ({ tone, gloss, waves, untile, puddles });
/** Names of shared materials begin with their family in blender/look.py. The first match counts. */
const RECIPES: [RegExp, Recipe][] = [
  [/^GLASS_mirror/, make([0.1, 0], 0.05, 0.014)],
  [/^GLASS_/, make([0.45, 0.1], 0.1, 0.022)],
  [/^pane/, make([0.2, 0.1], 0.18, 0.02)],
  [/^(stucco|smooth)/, make([0.03, 0], 0.18, 0.010, true)],
  [/^(concrete|castcrete|slab|roadconc)/, make([0.05, 0], 0.2, 0.012, true, true)],
  [/^asphalt/, make([0.06, 0], 0.18, 0.012, true, true)],
  [/^(pavers|brickpave|crazy)/, make([0.06, 0], 0.18, 0.02, false, true)],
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

const VERTEX_PARS = 'varying vec3 vDetailPos;\nvarying vec3 vDetailNormal;\n';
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
uniform float uDetailLevel; // 0 off, 1 noises, 2 also the second look at each scan
`;
const PLANE = /* glsl */ `
vec3 detailSide = abs( normalize( vDetailNormal ) );
bool detailFloor = detailSide.y > 0.6;
vec2 detailUv = detailFloor ? vDetailPos.xz : ( detailSide.x > detailSide.z ? vDetailPos.zy : vDetailPos.xy );
vec4 detailSlow = vec4( 0.0 );
vec4 detailFine = vec4( 0.0 );
float detailPuddle = 0.0;
if ( uDetailLevel > 0.5 ) {
  detailSlow = texture2D( uDetailNoise, detailUv * 0.117 ) - 0.5;
  detailFine = texture2D( uDetailNoise, mat2( 0.86, 0.51, -0.51, 0.86 ) * detailUv * 0.71 + 0.31 ) - 0.5;
}
`;
// The turned copy shows other parts of the scan, so the eye finds no repeat.
const MAP = /* glsl */ `
#ifdef USE_MAP
  vec4 detailTexel = texture2D( map, vMapUv );
  #ifdef DETAIL_UNTILE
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
`;
const GLOSS = /* glsl */ `#include <roughnessmap_fragment>
roughnessFactor += ( detailSlow.g + detailFine.b ) * uDetailTone.z;
#ifdef BAKE_SUN_MAP
  roughnessFactor += 0.22 * ( 1.0 - clamp( bakeWear, 0.0, 1.0 ) );
#endif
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
  normal = normalize( normal + ( viewMatrix * vec4( detailLean, 0.0 ) ).xyz );
  normal = normalize( mix( normal, nonPerturbedNormal, detailPuddle ) );
}`;
// Level floors tell the mirror pass in render/layers.ts how smooth they are. Everything else writes one.
const MIRROR = /* glsl */ `#include <dithering_fragment>
#ifdef OPAQUE
  if ( normalize( vDetailNormal ).y > 0.97 ) gl_FragColor.a = smoothstep( 0.06, 0.46, roughnessFactor );
#endif`;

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

const LEVEL: Record<QualityLevel, number> = { low: 0, medium: 1, high: 2 };

export class SurfaceDetail {
  private readonly noise: DataTexture;
  private readonly level = { value: LEVEL.high };
  private readonly wet = { value: 0 };
  /** Phones skip the second look at each scan. */
  private readonly simple = typeof window !== 'undefined' && window.matchMedia?.('(pointer: coarse)').matches === true;

  /** ?detail=0 shows the bare scans, to compare. */
  private readonly off = typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('detail') === '0';

  constructor() {
    this.noise = new DataTexture(noisePixels(), SIDE, SIDE, RGBAFormat);
    this.noise.wrapS = this.noise.wrapT = RepeatWrapping;
    this.noise.minFilter = LinearMipmapLinearFilter;
    this.noise.magFilter = LinearFilter;
    this.noise.generateMipmaps = true;
    this.noise.anisotropy = 4;
    this.noise.needsUpdate = true;
  }

  /** Weak machines draw the bare scans. Takes effect at once, without new shaders. */
  setQuality(quality: QualityLevel): void {
    this.level.value = LEVEL[quality];
  }

  setWet(share: number): void {
    this.wet.value = share;
  }

  /** Adds detail to a material from surfaces.glb. Others stay as they are. */
  apply(material: Material & MeshStandardMaterial): void {
    const recipe = recipeFor(material.name);
    if (this.off || !recipe || material.userData.detail === true) return;
    material.userData.detail = true;
    const untile = recipe.untile && !this.simple;
    const before = material.onBeforeCompile;
    const key = material.customProgramCacheKey();
    const uniforms = {
      uDetailNoise: { value: this.noise },
      uDetailTone: { value: [...recipe.tone, recipe.gloss] },
      uDetailWaves: { value: recipe.waves },
      uDetailLevel: this.level,
      uDetailWet: this.wet,
      uDetailPuddles: { value: recipe.puddles ? 1 : 0 },
    };
    material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms, renderer) => {
      before.call(material, shader, renderer);
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = VERTEX_PARS + shader.vertexShader.replace('#include <project_vertex>', VERTEX);
      const defines = untile ? '#define DETAIL_UNTILE\n' : '';
      shader.fragmentShader = (defines + FRAGMENT_PARS + shader.fragmentShader)
        .replace('#include <map_fragment>', PLANE + MAP + TONE)
        .replace('#include <roughnessmap_fragment>', GLOSS)
        .replace('#include <normal_fragment_maps>', WAVES)
        .replace('#include <dithering_fragment>', MIRROR);
    };
    material.customProgramCacheKey = () => `${key}|detail-${untile}`;
    material.needsUpdate = true;
  }

  dispose(): void {
    this.noise.dispose();
  }
}
