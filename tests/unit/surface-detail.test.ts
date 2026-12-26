import { describe, expect, it } from 'vitest';
import { noisePixels, recipeFor } from '../../src/world/surface-detail';

describe('surface detail', () => {
  it('makes four even noises that repeat without a seam', () => {
    const side = 64;
    const pixels = noisePixels(side);
    for (let channel = 0; channel < 4; channel++) {
      const at = (x: number, y: number): number => pixels[(y * side + x) * 4 + channel];
      let sum = 0;
      let seam = 0;
      let inside = 0;
      for (let y = 0; y < side; y++) {
        seam += Math.abs(at(0, y) - at(side - 1, y));
        inside += Math.abs(at(32, y) - at(31, y));
        for (let x = 0; x < side; x++) sum += at(x, y);
      }
      expect(sum / side ** 2).toBeCloseTo(127.5, -1);
      expect(seam).toBeLessThan(inside * 2.5 + side);
    }
  });

  it('knows surfaces by the name of their family', () => {
    for (const name of ['concrete-keep01', 'stucco', 'asphalt', 'smooth']) expect(recipeFor(name)?.tone[0]).toBeLessThan(0.1); // no clouds
    expect(recipeFor('pavers-keep012')?.untile).toBe(false);
    expect(recipeFor('LEAF_mango')).toBeNull();
  });
});
