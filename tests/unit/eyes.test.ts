import { ShaderChunk } from 'three';
import { describe, expect, it } from 'vitest';
import { eyeVertex } from '../../src/actors/eyes';

describe('the frame of an eye', () => {
  it('takes each bind matrix once, or the eyes of everybody who has turned look past and blink white', () => {
    expect(ShaderChunk.skinnormal_vertex).toMatch(/skinMatrix = bindMatrixInverse \* skinMatrix \* bindMatrix/);
    expect(eyeVertex('0.0')).toContain('modelMatrix * skinMatrix;');
    expect(eyeVertex('0.0')).not.toContain('bindMatrixInverse');
  });
});
