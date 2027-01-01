import { Matrix4, PerspectiveCamera } from 'three';
import { describe, expect, it } from 'vitest';
import { MOVERS, nearest, shiftOf } from '../../src/render/motion';

const car = (x: number, v = 5) => ({ x, y: 0, z: 0, yaw: 0, v, length: 4 });

describe('motion blur', () => {
  it('follows the closest vehicles that move', () => {
    const cars = [car(50), car(3), car(1, 0), car(400), ...Array.from({ length: 9 }, (_, i) => car(10 + i))];
    const found = nearest(cars, { x: 0, z: 0 });
    expect(found).toHaveLength(MOVERS);
    expect(found[0].x).toBe(3);
    expect(found.every((c) => c.v > 0 && c.x < 60)).toBe(true);
  });
  it('is left out while the camera rests', () => {
    const camera = new PerspectiveCamera(50, 1.6, 0.15, 1600);
    camera.position.set(3, 2, 1);
    const seen = (): Matrix4 => {
      camera.updateMatrixWorld();
      return new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    };
    const before = seen();
    expect(shiftOf(camera, before.clone().invert(), before)).toBeLessThan(1e-6);
    camera.rotation.y = 0.01;
    const turned = shiftOf(camera, seen().invert(), before);
    // A hundredth of a radian is at least that share of the picture's height, divided by what the height covers.
    expect(turned).toBeGreaterThan(0.006);
    expect(turned).toBeLessThan(0.02);
    camera.rotation.y = 0;
    camera.position.x += 0.02;
    expect(shiftOf(camera, seen().invert(), before)).toBeGreaterThan(0.01);
  });
});
