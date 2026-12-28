import { readTraffic } from '../world/traffic';
import type {
  CampusData, CampusEvent, CampusMap, Interior, InteriorLight, LightFiles, NpcSpec, PlacedModel, Placement, Portal, Stop, StopRender, Vec2, Vec3,
} from '../types';

/** Thrown when an asset is missing or malformed. The message is shown to the visitor. */
export class AssetError extends Error {
  constructor(
    readonly file: string,
    message: string,
    /** The page is older than the site: a new version has been published, and this file went away with the old one. */
    readonly outdated = false,
  ) {
    super(message);
    this.name = 'AssetError';
  }
}

const isRecord = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);

/** Checks campus.json against docs/CONTRACT.md, naming the first field that breaks it. */
export function parseCampusData(raw: unknown, file = 'campus.json'): CampusData {
  const fail = (path: string, want: string): never => {
    throw new AssetError(file, `${file}: "${path}" should be ${want}.`);
  };
  const record = (v: unknown, path: string) => (isRecord(v) ? v : fail(path, 'an object'));
  const list = (v: unknown, path: string) => (Array.isArray(v) ? (v as unknown[]) : fail(path, 'a list'));
  const num = (v: unknown, path: string) => (typeof v === 'number' && Number.isFinite(v) ? v : fail(path, 'a number'));
  const str = (v: unknown, path: string) => (typeof v === 'string' ? v : fail(path, 'text'));
  const nums = (v: unknown, n: number, path: string) => {
    const a = list(v, path);
    if (a.length !== n) fail(path, `${n} numbers`);
    return a.map((x, i) => num(x, `${path}[${i}]`));
  };
  const vec3 = (v: unknown, path: string) => nums(v, 3, path) as Vec3;
  const vec2 = (v: unknown, path: string) => nums(v, 2, path) as Vec2;

  const render = (v: unknown, path: string): StopRender => {
    const o = record(v, path);
    return { around: str(o.around, `${path}.around`), front: str(o.front, `${path}.front`), tan: vec2(o.tan, `${path}.tan`), k: num(o.k, `${path}.k`) };
  };
  const portal = (v: unknown, i: number): Portal => {
    const p = `portals[${i}]`;
    const o = record(v, p);
    const to = record(o.to, `${p}.to`);
    return {
      position: vec3(o.position, `${p}.position`),
      radius: num(o.radius, `${p}.radius`),
      label: str(o.label, `${p}.label`),
      to: { position: vec3(to.position, `${p}.to.position`), yaw: num(to.yaw, `${p}.to.yaw`) },
    };
  };
  const KINDS = ['lawn', 'road', 'walk', 'lot'];
  const area = (v: unknown, path: string): CampusMap['areas'][number] => {
    const o = record(v, path);
    const kind = str(o.kind, `${path}.kind`);
    if (!KINDS.includes(kind)) fail(`${path}.kind`, KINDS.join(', '));
    const outline = (q: unknown, at: string) => list(q, at).map((c, j) => vec2(c, `${at}[${j}]`));
    return {
      kind: kind as CampusMap['areas'][number]['kind'],
      polygon: outline(o.polygon, `${path}.polygon`),
      holes: list(o.holes ?? [], `${path}.holes`).map((q, j) => outline(q, `${path}.holes[${j}]`)),
    };
  };
  const light = (v: unknown): LightFiles => {
    const o = record(v, 'light');
    return {
      maps: Object.fromEntries(Object.entries(record(o.maps, 'light.maps')).map(([k, f]) => [k, str(f, `light.maps.${k}`)])),
      bounds: nums(o.bounds, 4, 'light.bounds') as LightFiles['bounds'],
      scale: num(o.scale, 'light.scale'),
      indoor: list(o.indoor ?? [], 'light.indoor').map((g, i) => str(g, `light.indoor[${i}]`)),
    };
  };

  const event = (v: unknown, path: string): CampusEvent => {
    const o = record(v, path);
    return {
      id: str(o.id, `${path}.id`),
      period: num(o.period ?? 60, `${path}.period`),
      ball: list(o.ball ?? [], `${path}.ball`).map((q, i) => nums(q, 4, `${path}.ball[${i}]`) as CampusEvent['ball'][number]),
      people: list(o.people, `${path}.people`).map((q, i) => {
        const p = `${path}.people[${i}]`;
        const e = record(q, p);
        const clips = list(e.do, `${p}.do`).map((c, j) => str(c, `${p}.do[${j}]`));
        if (clips.length === 0) fail(`${p}.do`, 'at least one movement');
        return {
          model: str(e.model, `${p}.model`),
          position: vec3(e.at, `${p}.at`),
          yaw: num(e.yaw ?? 0, `${p}.yaw`),
          clips,
          acts: list(e.acts ?? [], `${p}.acts`).map((a, j): [number, string] => {
            const [start, name] = list(a, `${p}.acts[${j}]`);
            return [num(start, `${p}.acts[${j}][0]`), str(name, `${p}.acts[${j}][1]`)];
          }),
          tint: e.tint === undefined || e.tint === null ? null : str(e.tint, `${p}.tint`),
        };
      }),
    };
  };

  const root = record(raw, 'root');
  const spawn = record(root.spawn, 'spawn');
  const map = record(root.map, 'map');

  const stops = list(root.stops, 'stops').map((v, i): Stop => {
    const p = `stops[${i}]`;
    const s = record(v, p);
    const camera = record(s.camera, `${p}.camera`);
    return {
      id: str(s.id, `${p}.id`),
      title: str(s.title, `${p}.title`),
      subtitle: str(s.subtitle ?? '', `${p}.subtitle`),
      body: str(s.body, `${p}.body`),
      position: vec3(s.position, `${p}.position`),
      radius: num(s.radius, `${p}.radius`),
      camera: { position: vec3(camera.position, `${p}.camera.position`), target: vec3(camera.target, `${p}.camera.target`) },
      sourced: s.sourced === true,
      source: safeUrl(s.source),
      render: s.render === undefined || s.render === null ? null : render(s.render, `${p}.render`),
    };
  });

  const instances: CampusData['instances'] = {};
  for (const [name, items] of Object.entries(record(root.instances ?? {}, 'instances'))) {
    instances[name] = list(items, `instances.${name}`).map(
      (v, i) => nums(v, Array.isArray(v) && v.length === 7 ? 7 : 5, `instances.${name}[${i}]`) as Placement,
    );
  }

  const companion = ([index, left, behind]: number[], self: number): NpcSpec['with'] =>
    Number.isInteger(index) && index >= 0 && index < self ? { index, left, behind } : undefined;
  const npcs = list(root.npcs ?? [], 'npcs').map((v, i): NpcSpec => {
    const p = `npcs[${i}]`;
    const n = record(v, p);
    return {
      model: str(n.model, `${p}.model`),
      path: list(n.path, `${p}.path`).map((q, j) => vec3(q, `${p}.path[${j}]`)),
      speed: num(n.speed ?? 1.3, `${p}.speed`),
      tint: num(n.tint ?? 0, `${p}.tint`),
      yaw: num(n.yaw ?? 0, `${p}.yaw`),
      ...(n.start === undefined ? {} : { start: num(n.start, `${p}.start`) }),
      ...(n.with === undefined ? {} : { with: companion(nums(n.with, 3, `${p}.with`), i) }),
    };
  });

  const models = list(root.models ?? [], 'models').map((v, i): PlacedModel => {
    const p = `models[${i}]`;
    const m = record(v, p);
    return { url: str(m.url, `${p}.url`), position: vec3(m.position, `${p}.position`), yaw: num(m.yaw ?? 0, `${p}.yaw`), scale: m.scale === undefined ? null : vec3(m.scale, `${p}.scale`) };
  });

  function roomLights(value: unknown, path: string): InteriorLight[] {
    return list(value ?? [], path).map((q, i) => {
      const l = record(q, `${path}[${i}]`);
      return {
        position: vec3(l.position, `${path}[${i}].position`),
        color: str(l.color ?? '#ffffff', `${path}[${i}].color`),
        intensity: num(l.intensity, `${path}[${i}].intensity`),
        distance: num(l.distance ?? 0, `${path}[${i}].distance`),
      };
    });
  }

  const interiors = list(root.interiors ?? [], 'interiors').map((v, i): Interior => {
    const p = `interiors[${i}]`;
    const box = record(v, p);
    return {
      name: str(box.name ?? '', `${p}.name`),
      min: vec3(box.min, `${p}.min`),
      max: vec3(box.max, `${p}.max`),
      exposure: num(box.exposure ?? 1, `${p}.exposure`),
      envIntensity: num(box.envIntensity ?? 0.35, `${p}.envIntensity`),
      lights: roomLights(box.lights, `${p}.lights`),
    };
  });

  return {
    spawn: { position: vec3(spawn.position, 'spawn.position'), yaw: num(spawn.yaw, 'spawn.yaw') },
    stops,
    instances,
    npcs,
    models,
    interiors,
    lamps: roomLights(root.lamps, 'lamps'),
    map: {
      bounds: nums(map.bounds, 4, 'map.bounds') as [number, number, number, number],
      buildings: list(map.buildings ?? [], 'map.buildings').map((v, i) => {
        const b = record(v, `map.buildings[${i}]`);
        return {
          name: str(b.name ?? '', `map.buildings[${i}].name`),
          polygon: list(b.polygon, `map.buildings[${i}].polygon`).map((q, j) => vec2(q, `map.buildings[${i}].polygon[${j}]`)),
        };
      }),
      paths: list(map.paths ?? [], 'map.paths').map((v, i) =>
        list(v, `map.paths[${i}]`).map((q, j) => vec2(q, `map.paths[${i}][${j}]`)),
      ),
      areas: list(map.areas ?? [], 'map.areas').map((v, i) => area(v, `map.areas[${i}]`)),
    },
    portals: list(root.portals ?? [], 'portals').map(portal),
    light: root.light === undefined || root.light === null ? null : light(root.light),
    detail: Object.fromEntries(Object.entries(record(root.detail ?? {}, 'detail')).map(([k, v]) => [k, num(v, `detail.${k}`)])),
    later: list(root.later ?? [], 'later').map((v, i) => {
      const o = record(v, `later[${i}]`);
      return { model: str(o.model, `later[${i}].model`), maps: list(o.maps ?? [], `later[${i}].maps`).map((m, j) => str(m, `later[${i}].maps[${j}]`)) };
    }),
    film: typeof root.film === 'string' && root.film !== '' ? root.film : null,
    crowd: list(root.crowd ?? [], 'crowd').map((v, i) => str(v, `crowd[${i}]`)),
    events: list(root.events ?? [], 'events').map((v, i) => event(v, `events[${i}]`)),
    traffic: readTraffic(root.traffic),
  };
}

function safeUrl(value: unknown): string | null {
  if (typeof value !== 'string' || value === '') return null;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : null;
  } catch {
    return null;
  }
}
