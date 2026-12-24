import { Group, Vector3 } from 'three';
import { damp, turnToward } from '../core/math';
import type { CharacterId } from '../types';
import type { CollisionWorld } from '../world/collision';
import type { Character, CharacterAsset } from './character';

const IDS: CharacterId[] = ['student_f', 'student_m'];

/** The two students standing side by side at the spawn point while the visitor chooses. */
export class CharacterStage {
  readonly root = new Group();
  readonly characters: Record<CharacterId, Character>;
  private chosen: CharacterId;
  private readonly forward = new Vector3();
  private readonly right = new Vector3();

  constructor(
    assets: Record<CharacterId, CharacterAsset>,
    private readonly spawn: Vector3,
    private yaw: number,
    private readonly world: CollisionWorld,
    chosen: CharacterId,
  ) {
    this.characters = { student_f: assets.student_f.create(), student_m: assets.student_m.create() };
    this.chosen = chosen;
    for (const id of IDS) this.root.add(this.characters[id].root);
    this.face(yaw);
  }

  /** Turns the stage. The camera looks along `yaw`, and the students look back at it. */
  face(yaw: number): void {
    this.yaw = yaw;
    this.forward.set(Math.sin(yaw), 0, Math.cos(yaw));
    this.right.set(-Math.cos(yaw), 0, Math.sin(yaw));
    this.reset();
  }

  /** Both students back at their marks, facing the camera, which stands behind the spawn point. */
  reset(): void {
    for (const id of IDS) {
      const { root } = this.characters[id];
      root.visible = true;
      this.mark(id, root.position);
      root.rotation.y = this.yaw + Math.PI;
    }
  }

  choose(id: CharacterId, greet: boolean): void {
    this.chosen = id;
    if (greet) this.characters[id].wave();
  }

  /** Leaves only the chosen student on stage and hands it over. */
  take(): Character {
    for (const id of IDS) this.characters[id].root.visible = id === this.chosen;
    return this.characters[this.chosen];
  }

  update(dt: number): void {
    const target = new Vector3();
    for (const id of IDS) {
      const character = this.characters[id];
      const { root } = character;
      this.mark(id, target);
      const before = root.position.clone();
      root.position.lerp(target, damp(4, dt));
      const inward = (id === 'student_f' ? 1 : -1) * 0.12;
      root.rotation.y = turnToward(root.rotation.y, this.yaw + Math.PI + inward, 6, 4, dt);
      const speed = dt > 0 ? before.distanceTo(root.position) / dt : 0;
      character.update(dt, speed > 0.08 ? Math.min(speed, 1.4) : 0);
    }
  }

  dispose(): void {
    for (const id of IDS) this.characters[id].dispose();
  }

  private mark(id: CharacterId, out: Vector3): Vector3 {
    const side = id === 'student_f' ? 0.5 : -0.5;
    const ahead = id === this.chosen ? -0.35 : 0.45;
    out.copy(this.spawn).addScaledVector(this.right, side).addScaledVector(this.forward, ahead);
    out.y = this.world.ground(out.x, out.y + 1.2, out.z, 6)?.y ?? out.y;
    return out;
  }
}
