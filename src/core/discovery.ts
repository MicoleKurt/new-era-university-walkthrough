import type { Stop } from '../types';
import { isStringArray, load, save } from './storage';

/** Which stops the visitor has reached, kept between visits, and which one to point to next. */
export class Discovery {
  readonly found: Set<string>;

  constructor(private readonly stops: Stop[]) {
    const known = new Set(stops.map((s) => s.id));
    this.found = new Set(load('discovered', [], isStringArray).filter((id) => known.has(id)));
  }

  /** Returns true the first time a stop is reached. */
  add(id: string): boolean {
    if (this.found.has(id)) return false;
    this.found.add(id);
    save('discovered', [...this.found]);
    return true;
  }

  stopAt(x: number, y: number, z: number, margin = 0): Stop | null {
    let best: Stop | null = null;
    let bestDistance = Infinity;
    for (const stop of this.stops) {
      const d = Math.hypot(stop.position[0] - x, stop.position[2] - z);
      if (d <= stop.radius + margin && Math.abs(stop.position[1] - y) < 3 && d < bestDistance) {
        best = stop;
        bestDistance = d;
      }
    }
    return best;
  }

  /** The nearest stop not yet visited, or simply the nearest once all are. */
  next(x: number, z: number): Stop | null {
    const open = this.stops.filter((s) => !this.found.has(s.id));
    let best: Stop | null = null;
    let bestDistance = Infinity;
    for (const stop of open.length > 0 ? open : this.stops) {
      const d = Math.hypot(stop.position[0] - x, stop.position[2] - z);
      if (d < bestDistance) {
        best = stop;
        bestDistance = d;
      }
    }
    return best;
  }
}
