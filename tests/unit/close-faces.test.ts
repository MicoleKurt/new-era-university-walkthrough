import { MeshStandardMaterial, PerspectiveCamera, Texture } from 'three';
import { describe, expect, it, vi } from 'vitest';
import { fadeOf } from '../../src/actors/face';
import { CloseFaces, type FineFace, pointsInPixel, type Seen } from '../../src/actors/close-faces';

const camera = new PerspectiveCamera(50, 1.6, 0.1, 100);
const painted = (): MeshStandardMaterial => {
  const rough = new Texture();
  return new MeshStandardMaterial({ map: new Texture(), normalMap: new Texture(), roughnessMap: rough, metalnessMap: rough });
};
const fine = (): FineFace => ({ map: new Texture(), normalMap: new Texture(), roughnessMap: new Texture() });
const settle = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0));

describe('CloseFaces', () => {
  it('measures how many points of a picture a pixel covers', () => {
    // At 1 m, 50 degrees and 900 rows a pixel is a millimetre wide, and a point of a 1024 picture 0.6.
    expect(pointsInPixel(1, 50, 900, 1024)).toBeCloseTo(1.75, 1);
  });

  it('fetches finer pictures near by, and gives the old ones back when the face has gone', async () => {
    const face = fine();
    const gone = vi.fn();
    face.map.addEventListener('dispose', gone);
    const load = vi.fn(async () => face);
    const faces = new CloseFaces(load, async () => undefined, 2, 1024);
    const material = painted();
    const old = { ...material };
    const look = async (range: number, seconds = 0.3): Promise<void> => {
      faces.update(seconds, camera, 900, () => [{ look: 'f1', range, material }]);
      await settle();
    };
    await look(5);
    expect(load).not.toHaveBeenCalled();
    await look(0.8);
    await look(0.8);
    expect(load).toHaveBeenCalledTimes(1);
    expect(material.map).toBe(face.map);
    expect(material.metalnessMap).toBe(face.roughnessMap);
    await look(5);
    expect(material.map).toBe(face.map);
    await look(5, 7);
    expect(material.map).toBe(old.map);
    expect(material.metalnessMap).toBe(old.metalnessMap);
    expect(gone).toHaveBeenCalledTimes(1);
    expect(faces.looks).toEqual([]);
  });

  it('keeps to the nearest few', async () => {
    const faces = new CloseFaces(async () => fine(), async () => undefined, 2, 1024);
    const people: Seen[] = ['m1', 'm2', 'm3'].map((look, i) => ({ look, range: 0.5 + i * 0.1, material: painted() }));
    for (let i = 0; i < 6; i++) {
      faces.update(0.3, camera, 900, () => people);
      await settle();
    }
    expect(faces.looks.sort()).toEqual(['m1', 'm2']);
    people.reverse().forEach((p, i) => (p.range = 0.5 + i * 0.1));
    for (let i = 0; i < 6; i++) {
      faces.update(0.3, camera, 900, () => people);
      await settle();
    }
    expect(faces.looks.sort()).toEqual(['m2', 'm3']);
  });

  it('lets the finer picture take over softly', async () => {
    const faces = new CloseFaces(async () => fine(), async () => undefined, 2, 1024);
    const material = painted();
    const old = material.map;
    const look = async (seconds: number): Promise<void> => {
      faces.update(seconds, camera, 900, () => [{ look: 'f1', range: 0.6, material }]);
      await settle();
    };
    await look(0.3);
    await look(0.3);
    const { map, share } = fadeOf(material);
    expect(map.value).toBe(old);
    expect(share.value).toBe(1);
    await look(0.3);
    expect(share.value).toBeCloseTo(0.5);
    await look(0.4);
    expect(share.value).toBe(0);
  });

  it('does without where a build has none', async () => {
    const load = vi.fn(async () => null);
    const faces = new CloseFaces(load, async () => undefined, 2, 1024);
    const material = painted();
    for (let i = 0; i < 5; i++) {
      faces.update(0.3, camera, 900, () => [{ look: 'f1', range: 0.6, material }]);
      await settle();
    }
    expect(load).toHaveBeenCalledTimes(1);
    expect(faces.looks).toEqual([]);
  });
});
