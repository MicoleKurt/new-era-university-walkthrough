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

// Displacement grows with height, so trunks and hedges stay rooted. The world position offsets the
// phase, which makes a gust travel across the campus instead of moving every tree at once.
const BODY = /* glsl */ `
#include <begin_vertex>
{
  #ifdef USE_INSTANCING
    vec4 windAnchor = modelMatrix * instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 );
  #else
    vec4 windAnchor = modelMatrix * vec4( position.x, 0.0, position.z, 1.0 );
  #endif
  float windPhase = dot( windAnchor.xz, vec2( 0.11, 0.07 ) );
  float windGust = 0.6 + 0.4 * sin( uWindTime * 0.37 + windPhase * 0.6 );
  float windReach = min( max( position.y, 0.0 ) * 0.011, 0.11 ) * uWindStrength * windGust;
  float windSway = sin( uWindTime * 1.3 + windPhase * 3.0 );
  float windFlutter = sin( uWindTime * 4.1 + dot( position, vec3( 2.3, 1.7, 2.9 ) ) );
  transformed.x += windReach * ( windSway + 0.28 * windFlutter );
  transformed.z += windReach * ( 0.5 * windSway - 0.28 * windFlutter );
}
`;

// Distant leaves keep their shape: the picture is read one step sharper than usual, and multisampling smooths the edges.
const LEAF_MAP = ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', 'texture2D( map, vMapUv, -1.0 )');
// The normals of a crown point outwards on both sides of a leaf card, so the back must not flip them.
const LEAF_NORMAL = ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', '');
// Sunlight that shines through a leaf is yellower than what it reflects.
const LEAF_GLOW = /* glsl */ `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert( diffuseColor.rgb * vec3( 1.0, 0.95, 0.4 ) ) * 0.28 * saturate( dot( geometryViewDir, - directLight.direction ) * 0.6 + 0.4 );
#endif`;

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
    shader.fragmentShader = shader.fragmentShader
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
