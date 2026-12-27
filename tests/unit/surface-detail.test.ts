import { describe, expect, it } from 'vitest';
import { crackPixels, noisePixels, recipeFor } from '../../src/world/surface-detail';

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

  it('draws few and thin cracks that repeat without a seam', () => {
    const side = 512;
    const pixels = crackPixels(side).filter((_, i) => i % 2 === 0);
    const near = pixels.filter((v) => v < 60).length / pixels.length;
    expect(near).toBeGreaterThan(0.002);
    expect(near).toBeLessThan(0.04);
    // Distances never jump, also not across the edge of the picture. One point is 23 mm wide, which is 75 steps.
    let jump = 0;
    for (let i = 0; i < side; i++) jump = Math.max(jump, Math.abs(pixels[i * side] - pixels[i * side + side - 1]), Math.abs(pixels[i] - pixels[(side - 1) * side + i]));
    expect(jump).toBeLessThan(80);
  });

  it('knows surfaces by the name of their family', () => {
    for (const name of ['concrete-keep01', 'stucco', 'asphalt', 'smooth']) expect(recipeFor(name)?.tone[0]).toBeLessThan(0.1); // no clouds
    expect(recipeFor('pavers-keep012')?.untile).toBe(false);
    expect(recipeFor('soil-keep02-relief60-rough08-10-texasphalt_04-var08')?.puddles).toBe(true); // a road, whatever its family
    for (const name of ['stucco', 'smooth', 'tile']) expect(recipeFor(name)?.cracks).toBe(0);
    expect(recipeFor('LEAF_mango')).toBeNull();
  });
});
