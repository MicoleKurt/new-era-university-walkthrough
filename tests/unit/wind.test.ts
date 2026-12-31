import { BufferAttribute, BufferGeometry, Matrix4, type WebGLProgramParametersWithUniforms } from 'three';
import { describe, expect, it } from 'vitest';
import { FlagCloth } from '../../src/world/flags';
import { swingOf } from '../../src/world/hanging';
import { bendPlant, GUST, gustAt, learnPacking, windAim, windUniforms } from '../../src/world/wind';

const times = Array.from({ length: 1200 }, (_, i) => i * 0.25);

describe('the wind', () => {
  it('comes in gusts with quiet between them', () => {
    const all = times.map((t) => gustAt(10, 20, t));
    expect(Math.min(...all)).toBeGreaterThan(0.04);
    expect(Math.max(...all)).toBeGreaterThan(0.85);
    expect(Math.max(...all)).toBeLessThan(1.15);
    expect(all.filter((g) => g < 0.25).length / all.length).toBeGreaterThan(0.15);
    // No jumps: at most a third of a full gust in a quarter of a second.
    for (let i = 1; i < all.length; i++) expect(Math.abs(all[i] - all[i - 1])).toBeLessThan(0.33);
  });

  it('runs across the campus at the speed of a breeze', () => {
    const way = 20;
    const miss = (seconds: number): number => {
      let sum = 0;
      for (const t of times) sum += (gustAt(windAim[0] * way, windAim[1] * way, t + seconds) - gustAt(0, 0, t)) ** 2;
      return sum;
    };
    const delays = Array.from({ length: 21 }, (_, i) => i * 0.5);
    const best = delays.reduce((a, b) => (miss(b) < miss(a) ? b : a));
    expect(way / best).toBeGreaterThan(3);
    expect(way / best).toBeLessThan(7);
    expect(miss(best)).toBeLessThan(miss(0) * 0.35);
  });

  it('is the same on the graphics card', () => {
    // The shader is close enough to JavaScript to run it: only vectors have to be taken apart.
    const body = GUST.slice(GUST.indexOf('{') + 1, GUST.lastIndexOf('}'));
    const js = body
      .replace(/float u = /, 'let u = ')
      .replace('vec3 w = sin( vec3(', 'const w = sin3( vec3(')
      .replace(/(?<![\w])sin\(/g, 'Math.sin(')
      .replace('p.y * WIND_AIM.x - p.x * WIND_AIM.y', 'p.y * WIND_AIM.x - p.x * WIND_AIM.y');
    const run = new Function('p', 'uWindTime', 'uWindStrength', 'WIND_AIM', 'dot', 'vec3', 'sin3', 'max', js) as (...args: unknown[]) => number;
    const dot = (a: Record<string, number>, b: Record<string, number>): number => a.x * b.x + a.y * b.y + (a.z ?? 0) * (b.z ?? 0);
    const vec3 = (x: number, y: number, z: number) => ({ x, y, z });
    const sin3 = (v: { x: number; y: number; z: number }) => ({ x: Math.sin(v.x), y: Math.sin(v.y), z: Math.sin(v.z) });
    for (const [x, z, t] of [[0, 0, 0], [12, -40, 33.3], [-200, 180, 901]]) expect(run({ x, y: z }, t, 1, { x: windAim[0], y: windAim[1] }, dot, vec3, sin3, Math.max)).toBeCloseTo(gustAt(x, z, t), 9);
  });

  it('bends plants in the shader and knows how they are packed', () => {
    const shader = { vertexShader: 'void main() {\n#include <begin_vertex>\n}', fragmentShader: '', uniforms: {} } as unknown as WebGLProgramParametersWithUniforms;
    bendPlant(shader);
    expect(shader.vertexShader).toContain('windPush');
    expect(shader.uniforms.uWindTime).toBe(windUniforms.uWindTime);
    for (const unit of [0.0003, 0.002, 1]) learnPacking(new Matrix4().makeScale(unit, unit, unit).setPosition(-12, -0.4, -11));
    expect(windUniforms.uWindUnits.value.toArray()).toEqual([0.0003, 0.002]);
    expect(windUniforms.uWindRoot.value.toArray()).toEqual([12, 0.4, 11, 0]);
  });
});

describe('a flag', () => {
  const settle = (gust: number): FlagCloth => {
    const cloth = new FlagCloth(2, 1);
    for (let i = 0; i < 360; i++) cloth.move(1 / 60, gust, windAim);
    return cloth;
  };
  /** The mean height and reach of its free edge over two seconds. */
  const edge = (cloth: FlagCloth, gust: number): [number, number] => {
    let [y, out, n] = [0, 0, 0];
    for (let i = 0; i < 120; i++) {
      cloth.move(1 / 60, gust, windAim);
      for (let j = 0; j < cloth.rows; j++, n++) {
        const k = (j * cloth.columns + cloth.columns - 1) * 3;
        y += cloth.points[k + 1];
        out += cloth.points[k] * windAim[0] + cloth.points[k + 2] * windAim[1];
      }
    }
    return [y / n, out / n];
  };

  it('hangs down in still air and flies with the wind in a gust', () => {
    const [low, close] = edge(settle(0), 0);
    const [high, far] = edge(settle(1.1), 1.1);
    expect(low).toBeLessThan(-1.5);
    expect(close).toBeLessThan(0.8);
    expect(high).toBeGreaterThan(-1.0);
    expect(far).toBeGreaterThan(1.5);
  });

  it('keeps its size and stays on the pole', () => {
    const cloth = settle(0.9);
    const p = cloth.points;
    for (let j = 0; j < cloth.rows; j++) {
      expect(p[j * cloth.columns * 3]).toBe(0);
      let long = 0;
      for (let i = 1; i < cloth.columns; i++) {
        const k = (j * cloth.columns + i) * 3;
        long += Math.hypot(p[k] - p[k - 3], p[k + 1] - p[k - 2], p[k + 2] - p[k - 1]);
      }
      expect(long).toBeGreaterThan(1.85);
      expect(long).toBeLessThan(2.2);
    }
  });

  it('does not fly apart when pictures come seldom', () => {
    const cloth = new FlagCloth(2, 1);
    for (let i = 0; i < 60; i++) cloth.move(0.5, i % 2, windAim);
    expect(Math.max(...Array.from(cloth.points, Math.abs))).toBeLessThan(3);
  });
});

describe('cables', () => {
  it('swing in the middle and hold still at the poles', () => {
    // Two strips along a slope from one pole to the next, 30 m apart, and a short piece that belongs to neither.
    const points: number[] = [];
    const index: number[] = [];
    for (const z of [0, 5]) {
      for (let i = 0; i <= 10; i++) {
        points.push(i * 3, 9 - 0.1 * i * (10 - i), z + i, i * 3, 9.02 - 0.1 * i * (10 - i), z + i);
        const k = points.length / 3;
        if (i > 0) index.push(k - 4, k - 3, k - 2, k - 2, k - 3, k - 1);
      }
    }
    points.push(50, 8, 0, 50.4, 8, 0, 50, 8.1, 0);
    const n = points.length / 3;
    index.push(n - 3, n - 2, n - 1);
    const geometry = new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(points), 3)).setIndex(index);
    const swing = swingOf(geometry, new Matrix4());
    const far = (i: number): number => Math.hypot(swing[i * 3], swing[i * 3 + 2]);
    expect(far(0)).toBeLessThan(1e-6);
    expect(far(20)).toBeLessThan(1e-6);
    expect(far(10)).toBeGreaterThan(0.05);
    expect(far(10)).toBeLessThan(0.08);
    expect(far(32)).toBeCloseTo(far(10), 6);
    expect(far(n - 1)).toBe(0);
    // To the side, not along the cable.
    expect(Math.abs(swing[30] * 30 + swing[32] * 10)).toBeLessThan(1e-4);
  });
});
