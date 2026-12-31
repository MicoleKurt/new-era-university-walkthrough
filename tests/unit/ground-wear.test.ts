import { Matrix4, MeshStandardMaterial, ShaderLib, UniformsUtils, Vector3, Vector4, type WebGLProgramParametersWithUniforms, type WebGLRenderer } from 'three';
import { describe, expect, it } from 'vitest';
import { WearMap } from '../../src/world/ground-wear';
import { Litter } from '../../src/world/litter';
import { SurfaceDetail } from '../../src/world/surface-detail';

function shaderOf(name: string, group: string): string {
  const material = new MeshStandardMaterial();
  material.name = name;
  material.userData.group = group;
  new SurfaceDetail().apply(material);
  const { vertexShader, fragmentShader, uniforms } = ShaderLib.physical;
  const shader = { vertexShader, fragmentShader, uniforms: UniformsUtils.clone(uniforms) } as unknown as WebGLProgramParametersWithUniforms;
  material.onBeforeCompile(shader, null as unknown as WebGLRenderer);
  return shader.fragmentShader;
}

describe('wear of the ground', () => {
  it('knows roads, turf, earth and kerbs, and leaves walls and floors alone', () => {
    expect(shaderOf('concrete-keep01', 'ground')).toContain('#define GROUND_HARD');
    expect(shaderOf('soil-keep02-texasphalt_04', 'ground')).toContain('#define GROUND_HARD');
    expect(shaderOf('soil-keep03', 'ground')).toContain('#define GROUND_EARTH');
    expect(shaderOf('paint-wear05', 'ground')).toContain('#define GROUND_PAINT');
    expect(shaderOf('lawn', 'main')).toContain('#define GROUND_SOFT');
    expect(shaderOf('concrete-keep01', 'main')).not.toContain('#define GROUND_');
  });

  it('finds its places in the shader', () => {
    for (const part of ['float rubber', 'groundRelief )', 'uDetailUse;']) expect(shaderOf('concrete', 'ground')).toContain(part.replace(' )', ''));
  });

  const plan = (tree: number): WearMap => new WearMap(Uint8ClampedArray.from([0, 0, tree, 255, 255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 0, 255]), 2, new Vector4(-50, -50, 50, 50));

  it('reads the plan at a place', () => {
    expect(plan(255).at(-10, -10, [0, 0, 0])).toEqual([0, 0, 1]);
    expect(plan(255).at(10, -10, [0, 0, 0])).toEqual([1, 0, 0]);
    expect(plan(255).at(90, 0, [1, 1, 1])).toEqual([0, 0, 0]);
  });

  it('strews leaves under trees, on the ground, the same ones on every visit', () => {
    const litter = new Litter({ ground: () => ({ y: 2, normalY: 1 }) });
    litter.configure(8);
    litter.strew(plan(255));
    const m = new Matrix4();
    const look = (x: number): string[] => {
      for (let i = 0; i < 60; i++) litter.update(new Vector3(x, 2, -20));
      const found: string[] = [];
      for (let i = 0; i < litter.mesh.count; i++) {
        litter.mesh.getMatrixAt(i, m);
        const p = new Vector3().setFromMatrixPosition(m);
        if (m.elements[0] !== 0 || m.elements[2] !== 0) found.push(p.toArray().map((v) => v.toFixed(3)).join());
      }
      return found.sort();
    };
    const first = look(-20);
    expect(first.length).toBeGreaterThan(150);
    for (const place of first) expect(Number(place.split(',')[1])).toBeCloseTo(2, 1);
    expect(look(30).length).toBeLessThan(first.length / 3);
    expect(look(-20)).toEqual(first);
    litter.dispose();
  });
});
