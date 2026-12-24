import { type Material, MeshDepthMaterial, type WebGLProgramParametersWithUniforms } from 'three';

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

function patch(shader: WebGLProgramParametersWithUniforms): void {
  Object.assign(shader.uniforms, windUniforms);
  shader.vertexShader = HEAD + shader.vertexShader.replace('#include <begin_vertex>', BODY);
}

export const isFoliage = (m: Material): boolean => m.name.startsWith('LEAF_');

/** Adds wind sway to a material, once. */
export function addWind(material: Material): void {
  if (material.userData.wind === true) return;
  material.userData.wind = true;
  material.onBeforeCompile = patch;
  material.customProgramCacheKey = () => 'wind';
  material.needsUpdate = true;
}

/** Depth material that sways the same way, so shadows follow their leaves. */
export function createWindDepthMaterial(): MeshDepthMaterial {
  const depth = new MeshDepthMaterial();
  addWind(depth);
  return depth;
}
