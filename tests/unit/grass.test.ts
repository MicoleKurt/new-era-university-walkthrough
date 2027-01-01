import { Color, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { Grass, type LawnMap } from '../../src/world/grass';

/** An endless flat lawn. */
const lawn = { at: () => 0, cover: () => 1, color: (_x: number, _z: number, out: Color) => out.setRGB(0.1, 0.15, 0.04) } as unknown as LawnMap;

describe('grass', () => {
  it('goes on with simple tufts where the fine ones end', () => {
    const grass = new Grass(lawn);
    grass.configure(22, 18);
    grass.update(new Vector3(4, 1, -7));
    const [fine, wide] = grass.meshes;
    const triangles = (mesh: typeof fine): number => (mesh.geometry.index?.count ?? 0) / 3;
    expect(fine.count).toBeGreaterThan(5000);
    expect(wide.count).toBeGreaterThan(5000);
    expect(triangles(wide) * 6).toBeLessThan(triangles(fine));
    grass.dispose();
  });

  it('leaves the simple tufts out on weaker machines', () => {
    const grass = new Grass(lawn);
    grass.configure(13, 13);
    expect(grass.meshes.map((m) => m.visible)).toEqual([true, false]);
    grass.configure(0, 0);
    expect(grass.meshes.every((m) => !m.visible)).toBe(true);
    grass.dispose();
  });
});
