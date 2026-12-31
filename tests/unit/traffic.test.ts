import { readFileSync } from 'node:fs';
import { BatchedMesh, BoxGeometry, Group, Mesh, MeshStandardMaterial, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it, vi } from 'vitest';
import { Drivers, readTraffic, ride, Traffic, type TrafficData, type TrafficRoute, type Vehicle } from '../../src/world/traffic';

const kind = { size: [4.4, 1.8, 1.5, 1.3, -1.3, 0.75, 0.3], share: 1, pull: 1.5, pace: 1, paint: [['#ffffff', 0, 1], ['#53585c', 0.7, 1]] } as unknown as TrafficData['kinds'][string];
/** A straight road to the south, 390 m long, at 10 m/s. */
const straight = (more: Partial<TrafficRoute> = {}): TrafficRoute => ({ id: 'main', points: [[0, 0, 0, 10], [0, 0, 390, 10]], every: 1e9, ...more });
const drivers = (routes: TrafficRoute[]): Drivers => {
  const d = new Drivers({ model: '', kinds: { car: kind }, routes });
  d.vehicles.splice(1); // one is enough to look at
  return d;
};
const run = (d: Drivers, seconds: number, each: () => void = () => {}): void => {
  for (let t = 0; t < seconds; t += 1 / 30) {
    d.move(1 / 30);
    each();
  }
};
const start = (d: Drivers, at: number): Vehicle => {
  const [c] = d.vehicles;
  c.at = at;
  c.settle();
  return c;
};

/** Corners of a vehicle, a little inside of its outline. */
function touching(a: Vehicle, b: Vehicle): boolean {
  if (Math.abs(a.x - b.x) + Math.abs(a.z - b.z) > 10) return false;
  const inside = (c: Vehicle, x: number, z: number): boolean => {
    const s = Math.sin(c.yaw);
    const k = Math.cos(c.yaw);
    return Math.abs((x - c.x) * s + (z - c.z) * k) < c.length / 2 && Math.abs((x - c.x) * k - (z - c.z) * s) < c.width / 2;
  };
  const points = (c: Vehicle): [number, number][] => {
    const out: [number, number][] = [];
    for (let i = -4; i <= 4; i++) for (const j of [-1, 1]) {
      const u = (i / 4) * (c.length / 2 - 0.08);
      const w = j * (c.width / 2 - 0.08);
      out.push([c.x + Math.sin(c.yaw) * u + Math.cos(c.yaw) * w, c.z + Math.cos(c.yaw) * u - Math.sin(c.yaw) * w]);
    }
    return out;
  };
  return points(a).some(([x, z]) => inside(b, x, z)) || points(b).some(([x, z]) => inside(a, x, z));
}

describe('drivers', () => {
  it('keep to the speed of the road', () => {
    const d = drivers([straight()]);
    const c = start(d, 20);
    run(d, 12);
    expect(c.v).toBeGreaterThan(8.5);
    expect(c.v).toBeLessThan(11);
    expect(c.turned).toBeCloseTo(c.at - 20, 3);
  });

  it('stop for somebody on the road, and go on when it is free', () => {
    const d = drivers([straight()]);
    const c = start(d, 20);
    d.walkers = [{ x: 0.3, y: 0, z: 100, vx: 0, vz: 0 }];
    run(d, 25);
    expect(c.v).toBeLessThan(0.05);
    expect(100 - (c.z + c.length / 2)).toBeGreaterThan(1.2);
    d.walkers = [];
    run(d, 10);
    expect(c.z).toBeGreaterThan(120);
  });

  it('slow down for somebody who is about to cross, but not for people beside the road', () => {
    const d = drivers([straight()]);
    const c = start(d, 60);
    d.walkers = [{ x: 3, y: 0, z: 90, vx: 0, vz: 0 }];
    run(d, 1);
    expect(c.v).toBeGreaterThan(8.5);
    d.walkers = [{ x: 3, y: 0, z: 92, vx: -1.4, vz: 0 }];
    run(d, 1);
    expect(c.v).toBeLessThan(7);
  });

  it('keep a safe distance to the one in front, and stop behind it', () => {
    const d = new Drivers({ model: '', kinds: { car: kind }, routes: [straight({ every: 3 })] });
    let least = Infinity;
    run(d, 40, () => {
      const row = [...d.vehicles].sort((a, b) => b.at - a.at);
      // Bumper to bumper: never closer than a second and a half metre less than a second behind.
      row.slice(1).forEach((c, i) => c.at > 40 && (least = Math.min(least, row[i].at - row[i].length / 2 - c.at - c.length / 2 - c.v * 0.6)));
    });
    expect(least).toBeGreaterThan(0.5);
    d.walkers = [{ x: 0, y: 0, z: 300, vx: 0, vz: 0 }];
    run(d, 45);
    const queue = d.vehicles.filter((c) => c.v < 0.05).sort((a, b) => b.at - a.at);
    expect(queue.length).toBeGreaterThan(2);
    const gap = queue[0].at - queue[1].at - (queue[0].length + queue[1].length) / 2;
    expect(gap).toBeGreaterThan(1);
    expect(gap).toBeLessThan(4);
  });

  it('are shaken by the road while they move, and only by their engine at rest', () => {
    const car = { at: 0, v: 10, pace: 1, name: 'sedan', moto: false };
    const heave = Array.from({ length: 200 }, (_, i) => ride({ ...car, at: i * 0.2 }, i / 60, [0, 0, 0])[0]);
    expect(Math.max(...heave)).toBeGreaterThan(0.005);
    expect(Math.max(...heave.map(Math.abs))).toBeLessThan(0.025);
    expect(ride({ ...car, v: 0 }, 3, [0, 0, 0]).every((v) => v === 0)).toBe(true);
    expect(ride({ ...car, v: 0, name: 'jeepney' }, 3.01, [0, 0, 0])[2]).not.toBe(0);
  });

  it('wait at the gate for the guard', () => {
    const d = new Drivers({ model: '', kinds: { car: kind }, routes: [straight({ every: 2, stops: [{ at: 200, share: 1, wait: [3, 3], aside: 0 }] })] });
    const seen = new Map<Vehicle, number>();
    let c: Vehicle | undefined;
    run(d, 60, () => {
      c ??= d.vehicles.find((v) => v.at < 10);
      if (c?.v === 0) seen.set(c, (seen.get(c) ?? 0) + 1 / 30);
    });
    expect(c?.at).toBeGreaterThan(200);
    expect(seen.get(c as Vehicle)).toBeGreaterThan(2.2);
  });

  it('do not touch each other in ten minutes on the real roads', () => {
    const data = readTraffic(JSON.parse(readFileSync(new URL('../../public/data/campus.json', import.meta.url), 'utf8')).traffic);
    if (!data) return;
    const d = new Drivers(data);
    let hits = 0;
    let most = 0;
    let longest = 0;
    for (let t = 0; t < 600; t += 0.1) {
      d.move(0.1);
      most = Math.max(most, d.vehicles.length);
      if (Math.round(t * 10) % 3 > 0) continue;
      d.vehicles.forEach((a, i) => {
        longest = Math.max(longest, a.idle);
        for (let j = 0; j < i; j++) if (touching(a, d.vehicles[j])) hits++;
      });
    }
    expect(hits).toBe(0); // looked at three times a second
    expect(most).toBeLessThan(80);
    expect(longest).toBeLessThan(75);
  }, 60000);
});

describe('drawing', () => {
  /** A garage with one kind: body, simple body, wheel and lamps. */
  function model(): Group {
    const scene = new Group();
    const node = new Group();
    node.name = 'drive_car';
    scene.add(node);
    for (const [name, material] of [['body_p', 'CARPAINT_0'], ['body_r', 'VEHICLE_parts'], ['far_body_p', 'CARPAINT_0'], ['far_body_r', 'VEHICLE_parts'], ['wheel0', 'VEHICLE_parts'], ['glow_head', 'x'], ['glow_tail', 'x']]) {
      const mesh = new Mesh(new BoxGeometry(1, 1, 1), new MeshStandardMaterial());
      mesh.material.name = material;
      mesh.name = name;
      node.add(mesh);
    }
    return scene;
  }
  const eye = (z: number): PerspectiveCamera => {
    const camera = new PerspectiveCamera(60, 1, 0.1, 2000);
    camera.position.set(6, 1.6, z);
    return camera;
  };

  it('needs one call for each material', () => {
    const light = vi.fn();
    const t = new Traffic({ model: '', kinds: { car: kind }, routes: [straight({ every: 3, beside: 'main' })] }, model(), light);
    t.update(0.1, eye(200), 0, null);
    const batches = t.root.children as BatchedMesh[];
    expect(batches).toHaveLength(5);
    expect(light).toHaveBeenCalledTimes(3);
    const wheels = batches.find((b) => b.name === 'traffic_VEHICLE_parts') as BatchedMesh;
    expect(wheels.instanceCount).toBeGreaterThanOrEqual(5);
  });

  it('keeps the visitor out of the cars', () => {
    const t = new Traffic({ model: '', kinds: { car: kind }, routes: [straight()] }, model(), () => {});
    const c = start(t.drivers, 100);
    const visitor = new Vector3(c.x + 0.5, 0, c.z);
    t.makeRoom(visitor);
    expect(visitor.x).toBeCloseTo(c.x + 0.9 + 0.32, 3);
  });

  it('leaves the streets empty when the data is damaged', () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    expect(readTraffic({ model: 'x', kinds: {}, routes: [{ id: 'a' }] })).toBeNull();
    expect(readTraffic(undefined)).toBeNull();
    expect(warn).toHaveBeenCalledOnce();
  });
});
