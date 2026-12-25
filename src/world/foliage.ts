import {
  CustomBlending,
  type Material,
  MeshDepthMaterial,
  OneFactor,
  ShaderChunk,
  type WebGLProgramParametersWithUniforms,
  ZeroFactor,
} from 'three';

/** Shared by every foliage material, so one write per frame moves all leaves. */
export const windUniforms = { uWindTime: { value: 0 }, uWindStrength: { value: 1 } };

const HEAD = /* glsl */ `
uniform float uWindTime;
uniform float uWindStrength;
`;

// Displacement grows with height, so trunks and hedges stay rooted. The world position offsets the phase, which makes a
// gust travel across the campus. The crown sways as one, every branch swings in its own time, and the leaves at its end tremble.
const BODY = /* glsl */ `
#include <begin_vertex>
#ifdef USE_INSTANCING
  vec4 windAnchor = modelMatrix * instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 );
#else
  vec4 windAnchor = modelMatrix * vec4( position.x, 0.0, position.z, 1.0 );
#endif
{
  float windPhase = dot( windAnchor.xz, vec2( 0.11, 0.07 ) );
  float windGust = 0.45 + 0.4 * sin( uWindTime * 0.37 + windPhase * 0.6 ) + 0.25 * sin( uWindTime * 0.91 + windPhase * 1.7 );
  float windReach = min( max( position.y, 0.0 ) * 0.011, 0.11 ) * uWindStrength * max( windGust, 0.08 );
  float windSway = sin( uWindTime * 1.1 + windPhase * 3.0 );
  float windBranch = sin( uWindTime * 2.3 + dot( position, vec3( 0.9, 0.5, 1.1 ) ) + windPhase * 5.0 );
  float windFlutter = sin( uWindTime * 6.1 + dot( position, vec3( 7.3, 5.7, 8.9 ) ) );
  float windOut = min( length( position.xz ) * 0.3, 1.0 );
  transformed.x += windReach * ( 0.8 * windSway + 0.45 * windBranch * windOut + 0.16 * windFlutter );
  transformed.z += windReach * ( 0.4 * windSway - 0.4 * windBranch * windOut + 0.16 * windFlutter );
  transformed.y += windReach * ( 0.5 * windBranch * windOut + 0.14 * windFlutter );
}
`;

// No two plants have the same green. Every copy gets a hue and a brightness from the place where it stands, and its
// branches differ from each other a little: some yellower, some darker.
const TINT = /* glsl */ `
{
  vec2 leafCell = floor( windAnchor.xz * 2.0 + 0.5 );
  float leafOwn = fract( sin( dot( leafCell, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
  float leafTone = fract( leafOwn * 57.31 );
  vec3 leafAt = position * 1.15 + leafOwn * 40.0;
  float leafBranch = sin( leafAt.x + 1.7 * sin( leafAt.y * 0.8 ) ) * sin( leafAt.z * 1.1 + 1.3 * sin( leafAt.x * 0.7 ) ) + 0.5 * sin( leafAt.y * 1.9 + leafAt.x * 1.3 );
  float leafWarm = clamp( leafOwn * 1.1 - 0.35 + 0.5 * leafBranch, -1.0, 1.0 );
  vLeafTint = ( leafWarm > 0.0 ? mix( vec3( 1.0 ), vec3( 1.45, 1.10, 0.92 ), leafWarm ) : mix( vec3( 1.0 ), vec3( 0.80, 0.94, 1.12 ), - leafWarm ) ) * ( 0.86 + 0.28 * leafTone );
}
`;

// Distant leaves keep their shape: the picture is read one step sharper than usual, and multisampling smooths the edges.
const LEAF_MAP = ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', 'texture2D( map, vMapUv, -1.0 )');
// The normals of a crown point outwards on both sides of a leaf card, so the back must not flip them.
export const LEAF_NORMAL = ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', '');
// Sunlight that shines through a leaf is yellower than what it reflects. Little of it gets through the leaves deep in a crown,
// whose vertex colour is dark, so a crown in front of the sun stays dark with a bright rim.
const LEAF_GLOW = /* glsl */ `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert( diffuseColor.rgb * vec3( 1.0, 0.95, 0.4 ) ) * 0.30 * leafRim * saturate( dot( geometryViewDir, - directLight.direction ) * 0.6 + 0.4 );
#endif
// From below one looks at the shaded side of a crown: other leaves, not the sky, stand over most of it.
float leafSky = smoothstep( -0.75, 0.45, inverseTransformDirection( normal, viewMatrix ).y ) * ( 0.45 + 0.55 * leafRim );
reflectedLight.indirectDiffuse *= mix( 0.28, 1.0, leafSky );
reflectedLight.indirectSpecular *= mix( 0.20, 1.0, leafSky );`;

// Dust and wax take the edge off the green.
const LEAF_COLOR = /* glsl */ `float leafRim = 0.0;
#include <color_fragment>
#ifdef USE_COLOR
  leafRim = smoothstep( 0.30, 0.80, vColor.g );
#endif
  diffuseColor.rgb = mix( diffuseColor.rgb * vLeafTint, vec3( 0.150, 0.152, 0.118 ), 0.10 );`;

function sway(shader: WebGLProgramParametersWithUniforms): void {
  Object.assign(shader.uniforms, windUniforms);
  shader.vertexShader = HEAD + shader.vertexShader.replace('#include <begin_vertex>', BODY);
}

export const isFoliage = (m: Material): boolean => m.name.startsWith('LEAF_');

/** Turns a material into leaves, once: they sway, let light through, and have soft edges. */
export function dressFoliage(material: Material): void {
  if (material.userData.foliage === true) return;
  material.userData.foliage = true;
  material.alphaToCoverage = true;
  // Coverage uses the alpha value. The picture's own alpha has to stay 1, or the page would shine through the edges.
  material.blending = CustomBlending;
  material.blendSrc = OneFactor;
  material.blendDst = ZeroFactor;
  material.blendSrcAlpha = ZeroFactor;
  material.blendDstAlpha = OneFactor;
  material.onBeforeCompile = (shader) => {
    sway(shader);
    shader.vertexShader = `varying vec3 vLeafTint;\n${shader.vertexShader.replace('#include <project_vertex>', `${TINT}\n#include <project_vertex>`)}`;
    shader.fragmentShader = `varying vec3 vLeafTint;\n${shader.fragmentShader}`
      .replace('#include <color_fragment>', LEAF_COLOR)
      .replace('#include <map_fragment>', LEAF_MAP)
      .replace('#include <normal_fragment_begin>', LEAF_NORMAL)
      .replace('#include <lights_fragment_end>', LEAF_GLOW);
  };
  material.customProgramCacheKey = () => 'foliage';
  material.needsUpdate = true;
}

/** Depth material that sways the same way, so shadows follow their leaves. */
export function createFoliageDepthMaterial(): MeshDepthMaterial {
  const depth = new MeshDepthMaterial();
  depth.onBeforeCompile = sway;
  depth.customProgramCacheKey = () => 'foliage';
  return depth;
}
