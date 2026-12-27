import { PlaneGeometry } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { describe, expect, it, vi } from 'vitest';
import { gaitFor } from '../../src/actors/locomotion';
import { LoopPath } from '../../src/actors/npc-path';
import { parseCampusData } from '../../src/core/campus-data';
import { angleDelta, turnToward, yawOf } from '../../src/core/math';
import { AutoQuality, firstLevel } from '../../src/core/quality';
import { Tour } from '../../src/tour/tour';
import { thinFoliage } from '../../src/world/foliage-lod';
import type { Stop } from '../../src/types';

const stop = (id: string): Stop => ({
  id, title: id, subtitle: '', body: 'Five words of body text.', position: [0, 0, 0], radius: 4,
  camera: { position: [0, 2, 5], target: [0, 1, 0] }, sourced: false, source: null, render: null,
});

describe('angles', () => {
  it('turns the short way round', () => {
    expect(angleDelta(3, -3)).toBeCloseTo(Math.PI * 2 - 6);
    expect(angleDelta(0.1, 0.1 + Math.PI * 4)).toBeCloseTo(0);
    expect(turnToward(3, -3, 100, 100, 1)).toBeGreaterThan(3);
  });
  it('uses the contract: yaw 0 faces +Z', () => {
    expect(yawOf(0, 1)).toBe(0);
    expect(yawOf(1, 0)).toBeCloseTo(Math.PI / 2);
  });
});

describe('gait', () => {
  const clips = { walk: 1.05, run: 0.68 };
  it('plays each clip at its own speed at the authored ground speeds', () => {
    const walk = gaitFor(1.4, clips);
    expect(walk).toMatchObject({ idle: 0, walk: 1, run: 0 });
    expect(walk.cadence * clips.walk).toBeCloseTo(1);
    const run = gaitFor(4, clips);
    expect(run).toMatchObject({ idle: 0, walk: 0, run: 1 });
    expect(run.cadence * clips.run).toBeCloseTo(1);
  });
  it('always blends to a full weight', () => {
    for (let v = 0; v <= 5; v += 0.25) {
      const g = gaitFor(v, clips);
      expect(g.idle + g.walk + g.run).toBeCloseTo(1);
    }
  });
});

describe('LoopPath', () => {
  it('wraps, and ignores a repeated closing point', () => {
    const path = new LoopPath([[0, 0, 0], [4, 0, 0], [4, 0, 4], [0, 0, 4], [0, 0, 0]]);
    expect(path.length).toBe(16);
    expect(path.at(6)).toEqual([4, 0, 2]);
    expect(path.at(-1)).toEqual(path.at(15));
  });
  it('treats a single point as standing still', () => {
    expect(new LoopPath([[1, 0, 1]]).walkable).toBe(false);
  });
});

describe('AutoQuality', () => {
  const feed = (q: AutoQuality, ms: number, frames: number): void => {
    for (let i = 0; i < frames; i++) q.sample(ms);
  };
  it('goes up on a fast device, and back when that step is too slow', () => {
    const q = new AutoQuality('medium');
    feed(q, 16, 400);
    expect(q.tuning).toEqual({ level: 'medium', scale: 1, bridge: true });
    expect(q.next).toEqual({ level: 'high', scale: 0.75 });
    feed(q, 40, 110);
    expect(q.tuning).toEqual({ level: 'medium', scale: 1 });
  });
  it('stays at a screen that is limited to 30 pictures a second', () => {
    const q = new AutoQuality('medium');
    feed(q, 33.4, 3000);
    expect(q.tuning).toEqual({ level: 'medium', scale: 1 });
  });
  it('recovers after a slow start', () => {
    const q = new AutoQuality('medium');
    feed(q, 50, 220);
    expect(q.tuning.level).toBe('low');
    feed(q, 16, 6000);
    expect(q.tuning).toEqual({ level: 'high', scale: 1 });
  });
  it('gives up no quality while the campus still loads, unless it hardly moves', () => {
    const q = new AutoQuality('medium');
    for (let i = 0; i < 600; i++) q.sample(50, true);
    expect(q.tuning).toEqual({ level: 'medium', scale: 1 });
    for (let i = 0; i < 110; i++) q.sample(200, true);
    expect(q.tuning).toEqual({ level: 'medium', scale: 0.72 });
  });
  it('lowers the picture when that helps', () => {
    const q = new AutoQuality('medium');
    for (let i = 0; i < 2000; i++) q.sample(q.tuning.level === 'low' ? 30 : 45);
    expect(q.tuning).toEqual({ level: 'low', scale: 1 });
  });
  it('shows the best picture again when a plainer one is no faster', () => {
    const q = new AutoQuality('medium');
    let best = false;
    for (let i = 0; i < 420; i++) best = (q.sample(45), q.tuning.level === 'medium' && i > 300);
    expect(best).toBe(true);
  });
  it('guesses the first level from the graphics chip', () => {
    expect(firstLevel('ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)', false)).toBe('high');
    expect(firstLevel('ANGLE (Intel, Intel(R) UHD Graphics)', false)).toBe('medium');
    expect(firstLevel('Google SwiftShader', false)).toBe('low');
  });
  it('is not moved by single long frames', () => {
    const q = new AutoQuality('medium');
    for (let i = 0; i < 300; i++) q.sample(i % 10 === 0 ? 200 : 20);
    expect(q.tuning.level).toBe('medium');
  });
});

describe('Tour', () => {
  const make = (n: number) => {
    const events = { onTravel: vi.fn(), onChange: vi.fn(), onEnd: vi.fn() };
    return { tour: new Tour(Array.from({ length: n }, (_, i) => stop(`s${i}`)), events), events };
  };
  it('moves on by itself after the reading time, and waits while paused', () => {
    const { tour } = make(3);
    tour.start();
    tour.update(60);
    expect(tour.index).toBe(0); // Still flying there.
    tour.arrived();
    tour.togglePause();
    tour.update(60);
    expect(tour.index).toBe(0);
    tour.togglePause();
    tour.update(60);
    expect(tour.index).toBe(1);
  });
  it('stays at the last stop until the visitor finishes', () => {
    const { tour, events } = make(2);
    tour.start(1);
    tour.arrived();
    tour.update(120);
    expect(events.onEnd).not.toHaveBeenCalled();
    tour.next();
    expect(events.onEnd).toHaveBeenCalledOnce();
  });
  it('ignores previous at the first stop', () => {
    const { tour, events } = make(2);
    tour.start();
    tour.previous();
    expect(events.onTravel).toHaveBeenCalledTimes(1);
  });
});

describe('parseCampusData', () => {
  const minimal = { spawn: { position: [0, 0, 0], yaw: 0 }, stops: [], map: { bounds: [0, 0, 1, 1] } };
  it('fills in the optional parts', () => {
    expect(parseCampusData(minimal)).toMatchObject({ models: [], interiors: [], npcs: [], instances: {} });
  });
  it('names the field that is wrong', () => {
    expect(() => parseCampusData({ ...minimal, spawn: { position: [0, 0], yaw: 0 } })).toThrow('"spawn.position" should be 3 numbers');
  });
  it('drops links that are not web addresses', () => {
    const data = { ...minimal, stops: [{ ...stop('a'), sourced: true, source: 'javascript:alert(1)' }] };
    expect(parseCampusData(data).stops[0].source).toBeNull();
  });
});

describe('thinFoliage', () => {
  const cards = (n: number) => mergeGeometries(Array.from({ length: n }, (_, i) => new PlaneGeometry(1, 1).translate(i * 3, 0, 0)));
  it('keeps a share of the cards and enlarges them to cover the same area', () => {
    const thin = thinFoliage(cards(100), 0.25)!;
    expect(thin.index!.count).toBe(25 * 6);
    const p = thin.getAttribute('position');
    const [a, b] = [thin.index!.getX(0), thin.index!.getX(2)];
    expect(Math.abs(p.getX(a) - p.getX(b))).toBeCloseTo(2);
  });
  it('leaves solid meshes alone', () => {
    expect(thinFoliage(cards(5), 0.25)).toBeNull();
  });
});
