import { describe, expect, it } from 'vitest';
import { BufferGeometry, Mesh, Uint16BufferAttribute, Int8BufferAttribute, Vector3 } from 'three';
import { screenOf, slideAt } from '../../src/world/led-wall';

describe('the slides of the LED wall', () => {
  it('stay for a while and then hand over to the next one', () => {
    expect(slideAt(1, false)).toEqual({ now: 0, next: 1, wipe: 0 });
    expect(slideAt(6.99, false).wipe).toBeGreaterThan(0.95);
    expect(slideAt(7, false)).toEqual({ now: 1, next: 2, wipe: 0 });
  });

  it('greet by day and by night in their own way', () => {
    expect(slideAt(29, false).now).toBe(4);
    expect(slideAt(29, true).now).toBe(5);
    expect(slideAt(35, true).now).toBe(0);
  });
});

describe('the screen itself', () => {
  it('keeps its size although the file stores whole numbers', () => {
    const packed = new BufferGeometry();
    packed.setAttribute('position', new Uint16BufferAttribute([0, 0, 0, 600, 0, 0, 600, 400, 0, 0, 400, 0], 3));
    packed.setAttribute('normal', new Int8BufferAttribute(Array(4).fill([0, 0, 127]).flat(), 3, true));
    packed.setIndex([0, 1, 2, 0, 2, 3]);
    const mesh = new Mesh(packed);
    mesh.scale.setScalar(0.01);
    mesh.position.set(-3, 2, 5);
    const g = screenOf(mesh);
    g.computeBoundingBox();
    const size = g.boundingBox!.getSize(new Vector3());
    expect(size.x).toBeCloseTo(6);
    expect(size.y).toBeCloseTo(4);
    // Lower left, lower right, upper right, upper left for whoever stands in front.
    expect([...g.getAttribute('uv').array]).toEqual([0, 0, 1, 0, 1, 1, 0, 1]);
  });
});
