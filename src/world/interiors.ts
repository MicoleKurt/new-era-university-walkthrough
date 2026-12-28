import { Box3, type Object3D, Vector3 } from 'three';
import { damp } from '../core/math';
import type { Interior } from '../types';
import { LightPool, type LightSource } from './lights';

interface Room {
  spec: Interior;
  box: Box3;
  lights: LightSource[];
}

/** Tracks which interior box holds the player, and how far the look has blended to it. */
export class Interiors {
  /** 0 outdoors, 1 fully indoors. */
  blend = 0;
  exposure = 1;
  envIntensity = 1;
  /** The room that holds the player now, or null outdoors. */
  current: Interior | null = null;
  lights: LightSource[] | null = null;
  private readonly rooms: Room[];

  constructor(specs: Interior[]) {
    this.rooms = specs.map((spec) => ({
      spec,
      box: new Box3().setFromPoints([new Vector3(...spec.min), new Vector3(...spec.max)]),
      lights: LightPool.toSources(spec.lights),
    }));
  }

  /** `point`: chest height of the player, or the camera during the tour. */
  update(dt: number, point: Vector3, snap = false): void {
    const room = this.rooms.find((r) => r.box.containsPoint(point)) ?? null;
    if (room) {
      const first = this.blend < 0.02;
      const k = snap || first ? 1 : damp(4, dt);
      this.exposure += (room.spec.exposure - this.exposure) * k;
      this.envIntensity += (room.spec.envIntensity - this.envIntensity) * k;
    }
    this.current = room?.spec ?? null;
    this.lights = room && room.lights.length > 0 ? room.lights : null;
    this.blend += ((room ? 1 : 0) - this.blend) * (snap ? 1 : damp(3, dt));
    if (Math.abs(this.blend - (room ? 1 : 0)) < 0.001) this.blend = room ? 1 : 0;
  }
}

const SHOW_RANGE = 70;
const HIDE_RANGE = 80;

/** Hides an extra model, such as a building's interior, while the camera and player are far from it. */
export class PlacedModelCuller {
  private readonly items: { root: Object3D; box: Box3 }[];

  constructor(roots: Object3D[]) {
    this.items = [];
    roots.forEach((root) => this.add(root));
  }

  add(root: Object3D): void {
    this.items.push({ root, box: new Box3().setFromObject(root) });
  }

  get visibleCount(): number {
    return this.items.filter((item) => item.root.visible).length;
  }

  update(eye: Vector3): void {
    for (const { root, box } of this.items) root.visible = box.distanceToPoint(eye) < (root.visible ? HIDE_RANGE : SHOW_RANGE);
  }
}
