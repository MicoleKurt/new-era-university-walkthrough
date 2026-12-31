import { MeshStandardMaterial, ShaderLib, UniformsUtils, type WebGLProgramParametersWithUniforms, type WebGLRenderer } from 'three';
import { describe, expect, it } from 'vitest';
import { createFoliageDepthMaterial, dressFoliage } from '../../src/world/foliage';

/** The shader as the renderer would hand it to the material. */
function compile(material: { onBeforeCompile: MeshStandardMaterial['onBeforeCompile'] }, base: 'physical' | 'depth'): WebGLProgramParametersWithUniforms {
  const { vertexShader, fragmentShader, uniforms } = ShaderLib[base];
  const shader = { vertexShader, fragmentShader, uniforms: UniformsUtils.clone(uniforms) } as unknown as WebGLProgramParametersWithUniforms;
  material.onBeforeCompile(shader, null as unknown as WebGLRenderer);
  return shader;
}

function leaves(name: string): MeshStandardMaterial {
  const material = new MeshStandardMaterial();
  material.name = name;
  dressFoliage(material);
  return material;
}

describe('foliage', () => {
  it('finds every place in the shaders that it changes', () => {
    const { vertexShader, fragmentShader } = compile(leaves('LEAF_trees'), 'physical');
    for (const part of ['windPush', 'vLeafTint =', 'vLeafHigh =']) expect(vertexShader).toContain(part);
    for (const part of ['leafSharp', 'leafGreen', 'leafSky', 'leafShiver( vMapUv ), -1.0', 'leafGlint( vMapUv );']) expect(fragmentShader).toContain(part);
    expect(fragmentShader).not.toContain('#include <alphatest_fragment>');
  });

  it('moves shadows with their leaves', () => {
    expect(compile(createFoliageDepthMaterial(), 'depth').vertexShader).toContain('windPush');
  });

  it('gives palms a shader of their own', () => {
    const [palm, tree] = [leaves('LEAF_palms'), leaves('LEAF_trees')];
    expect(palm.customProgramCacheKey()).not.toBe(tree.customProgramCacheKey());
    expect(compile(palm, 'physical').fragmentShader).toContain('#define LEAF_PALM');
    expect(compile(tree, 'physical').fragmentShader).not.toContain('#define LEAF_PALM');
  });

  it('hides small sprays that are seen from their edge', () => {
    const [spray, tree] = [leaves('LEAF_sprays'), leaves('LEAF_trees')];
    expect(spray.customProgramCacheKey()).not.toBe(tree.customProgramCacheKey());
    expect(compile(spray, 'physical').fragmentShader).toContain('#define LEAF_SPRAY');
    expect(compile(tree, 'physical').fragmentShader).not.toContain('#define LEAF_SPRAY');
  });
});
