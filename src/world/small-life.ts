import { type Camera, Group, type Mesh, type Object3D, Vector3 } from 'three';
import { crowns } from '../sound/places';
import { randomFrom } from '../sound/random';
import type { CampusData } from '../types';
import { Birds, type Place } from './birds';
import type { CollisionWorld } from './collision';
import { FallingLeaves, INSECT_LAMPS, Insects, LeafFall } from './drift';
import { windUniforms } from './wind';

/** What goes on around the visitor. */
export interface Around {
  camera: Camera;
  /** Where the visitor stands, or the camera's foot during the tour. */
  visitor: Vector3;
  people: readonly Object3D[];
  vehicles: readonly Place[];
  /** The lamps nearest to a place. */
  lamps: (place: Vector3, count: number) => Vector3[];
  night: number;
  rain: number;
  indoors: boolean;
  /** Height of the picture in pixels. */
  pixels: number;
}

/** Birds, falling leaves and insects: little of each, and only near the visitor. */
export class SmallLife {
  readonly root = new Group();
  private readonly birds: Birds;
  private readonly leaves: LeafFall;
  private readonly insects: Insects;
  private readonly others: Place[] = [];
  private clock = 0;
  /** Lamps with insects, and seconds until they are looked up again. */
  private lit: Vector3[] = [];
  private look = 0;

  constructor(world: Pick<CollisionWorld, 'ground'>, instances: CampusData['instances'], light: (mesh: Mesh) => void) {
    this.root.name = 'small-life';
    const trees = crowns(instances);
    const random = randomFrom(23);
    const ground = (x: number, z: number, y: number): number | null => {
      const hit = world.ground(x, y + 1.1, z, 4);
      return hit && hit.normalY > 0.965 ? hit.y : null;
    };
    this.birds = new Birds({ ground, crowns: trees }, random);
    this.leaves = new LeafFall(new FallingLeaves(trees, ground, random));
    this.insects = new Insects(random);
    light(this.birds.standing);
    light(this.leaves.mesh);
    this.root.add(this.birds.root, this.leaves.mesh, this.insects.points);
  }

  update(dt: number, { camera, visitor, people, vehicles, lamps, night, rain, indoors, pixels }: Around): void {
    const strength = windUniforms.uWindStrength.value;
    // Nothing of this for people who ask for less motion, and nothing in rooms far below the campus.
    this.root.visible = strength > 0 && visitor.y > -40;
    if (!this.root.visible) return;
    this.clock += dt;
    const { others } = this;
    others.length = 0;
    for (const { position } of people) if (Math.abs(position.x - visitor.x) < 30 && Math.abs(position.z - visitor.z) < 30) others.push(position);
    for (const v of vehicles) if (Math.abs(v.x - visitor.x) < 30 && Math.abs(v.z - visitor.z) < 30) others.push(v);
    this.birds.update(dt, visitor, camera.position, others, !indoors && night < 0.4 && rain < 0.2);
    this.leaves.update(dt, visitor, windUniforms.uWindTime.value, strength);
    this.look -= dt;
    if (night > 0 && this.look <= 0) {
      this.look = 0.7;
      this.lit = lamps(visitor, INSECT_LAMPS);
    }
    this.insects.update(this.clock, indoors || rain > 0.3 ? 0 : night, this.lit, pixels);
  }

  /** A bird on the ground, whose chirping one hears. */
  get flock(): Place | null {
    return this.root.visible ? (this.birds.flock.birds.find((b) => b.doing === 'stand' || b.doing === 'hop') ?? null) : null;
  }

  /** A bird that has left the ground since the last picture, whose wings one hears. */
  get takeOff(): Place | null {
    return this.root.visible ? (this.birds.flock.birds.find((b) => b.doing === 'fly' && !b.landing && b.flown <= 0.05) ?? null) : null;
  }

  dispose(): void {
    this.birds.dispose();
    this.leaves.dispose();
    this.insects.dispose();
    this.root.removeFromParent();
  }
}
