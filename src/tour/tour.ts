import type { Stop } from '../types';

const WORDS_PER_SECOND = 3.2;

/** Time to read a stop's text before the tour moves on. */
export const dwellSeconds = (stop: Stop): number => {
  const words = `${stop.subtitle} ${stop.body}`.trim().split(/\s+/).length;
  return Math.max(8, 4 + words / WORDS_PER_SECOND);
};

export const tourMinutes = (stops: Stop[]): number =>
  Math.max(1, Math.round(stops.reduce((sum, s) => sum + dwellSeconds(s) + 4, 0) / 60));

export interface TourEvents {
  /** The tour heads for a stop. Call `arrived()` once the camera is there. */
  onTravel(index: number): void;
  onChange(): void;
  onEnd(): void;
}

/** Order and timing of the guided tour. Knows nothing about cameras or panels. */
export class Tour {
  index = 0;
  paused = false;
  travelling = false;
  private dwell = 0;
  private dwellTotal = 1;

  constructor(
    private readonly stops: Stop[],
    private readonly events: TourEvents,
  ) {}

  get stop(): Stop {
    return this.stops[this.index];
  }
  get isFirst(): boolean {
    return this.index === 0;
  }
  get isLast(): boolean {
    return this.index === this.stops.length - 1;
  }
  /** Share of the reading time that has passed, 0 to 1. */
  get progress(): number {
    return this.travelling ? 0 : 1 - Math.max(0, this.dwell) / this.dwellTotal;
  }

  start(index = 0): void {
    this.paused = false;
    this.go(index);
  }

  go(index: number): void {
    if (index < 0 || index >= this.stops.length) return;
    this.index = index;
    this.travelling = true;
    this.dwellTotal = this.dwell = dwellSeconds(this.stop);
    this.events.onTravel(index);
    this.events.onChange();
  }

  next(): void {
    if (this.isLast) this.events.onEnd();
    else this.go(this.index + 1);
  }

  previous(): void {
    this.go(this.index - 1);
  }

  /** Leaves at least this many seconds, for example while the visitor looks around. */
  linger(seconds: number): void {
    if (!this.travelling && this.dwell > 0) this.dwell = Math.max(this.dwell, Math.min(seconds, this.dwellTotal));
  }

  togglePause(): void {
    this.paused = !this.paused;
    this.events.onChange();
  }

  arrived(): void {
    this.travelling = false;
    this.events.onChange();
  }

  update(dt: number): void {
    if (this.paused || this.travelling) return;
    // The last stop stays until the visitor leaves it.
    if (this.dwell <= 0) return;
    this.dwell -= dt;
    if (this.dwell <= 0 && !this.isLast) this.next();
  }
}
