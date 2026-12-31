import { Color, Group, PointLight, Vector3 } from 'three';
import { QUALITY } from '../core/quality';
import type { InteriorLight } from '../types';
import type { Lamps } from './lamp-field';
import { lampUniforms } from './lamp-light';

const FADE_SECONDS = 0.45;
const LAMP_CANDELA = 26;
const LAMP_RANGE = 17;
/** As many as the best quality lights. */
const SLOTS = QUALITY.high.lampLights;

interface Source {
  position: Vector3;
  color: Color;
  intensity: number;
  distance: number;
  /** Street lamps go out by day. Room lights do not. */
  isLamp: boolean;
}
interface Slot {
  light: PointLight;
  source: Source | null;
  level: number;
}

/**
 * A fixed number of point lights, lent to the lamps nearest the player. Their number never changes,
 * because three.js builds every shader anew when it does. Lights that are off cost next to nothing, see baked-light.ts.
 * In rooms they light people. Outside, what lamps light comes from the field in lamp-light.ts, and these only add the highlights on wet
 * ground, metal and glass.
 */
export class LightPool {
  readonly root = new Group();
  private lamps: Source[];
  private hasField = false;
  private readonly slots: Slot[] = Array.from({ length: SLOTS }, () => {
    const light = new PointLight(0xffffff, 0, LAMP_RANGE, 2);
    this.root.add(light);
    return { light, source: null, level: 0 };
  });
  /** Places of the lamps that shine at the moment and are not in a room. */
  *shining(): Generator<Vector3> {
    for (const { light, source } of this.slots) if (source?.isLamp && light.intensity > 0) yield light.position;
  }

  /** How many of them may be lit. */
  private count = SLOTS;
  private timer = 0;
  private wanted: Source[] = [];

  constructor(lampPositions: Vector3[], underRoofs: InteriorLight[] = []) {
    const color = new Color('#ffd2a0');
    this.lamps = lampPositions.map((position) => ({ position, color, intensity: LAMP_CANDELA, distance: LAMP_RANGE, isLamp: true }));
    this.lamps.push(...LightPool.toSources(underRoofs).map((s) => ({ ...s, isLamp: true })));
  }

  /** Takes the lamps as they hang in the models instead of the few that stood for them. */
  setField(field: Lamps): void {
    this.lamps = Array.from({ length: field.count }, (_, i) => {
      const [x, y, z, , , , candela, r, g, b, reach] = field.numbers.subarray(i * 11, i * 11 + 11);
      return { position: new Vector3(x, y, z), color: new Color(r, g, b), intensity: candela, distance: reach, isLamp: true };
    });
    this.hasField = true;
    this.timer = 0;
  }

  setCount(count: number): void {
    this.count = Math.min(count, SLOTS);
    this.timer = 0;
  }

  static toSources(lights: InteriorLight[]): Source[] {
    return lights.map((l) => ({
      position: new Vector3(...l.position),
      color: new Color(l.color),
      intensity: l.intensity,
      distance: l.distance,
      isLamp: false,
    }));
  }

  /** `night` scales the street lamps. Indoors, the room's own lights take every slot. */
  update(dt: number, focus: Vector3, night: number, indoor: Source[] | null): void {
    lampUniforms.uLampNight.value = this.hasField ? night : 0;
    const near = this.hasField && !indoor && night > 0.01 ? 0 : 1;
    const was = lampUniforms.uLampNear.value;
    lampUniforms.uLampNear.value = was + Math.max(-dt / FADE_SECONDS, Math.min(dt / FADE_SECONDS, near - was));
    this.timer -= dt;
    if (this.timer <= 0) {
      this.timer = 0.2;
      const pool = indoor ?? (night > 0.01 ? this.lamps : []);
      this.wanted = nearest(pool, focus, this.count);
    }
    const free = this.wanted.filter((s) => !this.slots.some((slot) => slot.source === s));
    for (const slot of this.slots) {
      const keep = slot.source !== null && this.wanted.includes(slot.source);
      slot.level = Math.min(1, Math.max(0, slot.level + (keep ? dt : -dt) / FADE_SECONDS));
      if (!keep && slot.level === 0) {
        slot.source = free.shift() ?? null;
        if (slot.source) {
          slot.light.position.copy(slot.source.position);
          slot.light.color.copy(slot.source.color);
          slot.light.distance = slot.source.distance;
        }
      }
      slot.light.intensity = slot.source ? slot.source.intensity * slot.level * (slot.source.isLamp ? night : 1) : 0;
    }
  }

  dispose(): void {
    for (const { light } of this.slots) {
      light.removeFromParent();
      light.dispose();
    }
  }
}

export type LightSource = Source;

/** The `count` sources that matter most at `p`: near ones, with the reach of each taken into account. Does not sort the whole list. */
function nearest(sources: Source[], p: Vector3, count: number): Source[] {
  const best: { source: Source; d: number }[] = [];
  for (const source of sources) {
    const d = source.position.distanceToSquared(p) / source.distance ** 2;
    if (best.length === count && d >= best[count - 1].d) continue;
    let i = best.length;
    while (i > 0 && best[i - 1].d > d) i--;
    best.splice(i, 0, { source, d });
    if (best.length > count) best.pop();
  }
  return best.map((b) => b.source);
}
