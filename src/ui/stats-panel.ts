import type { Object3D, WebGLRenderer } from 'three';
import type { Tuning } from '../core/quality';
import { Behind, Pace, sceneBytes } from '../core/stats';
import { h } from './dom';

export interface Facts {
  tuning: Tuning;
  automatic: boolean;
  loading: boolean;
  /** Points of the canvas and of the scene, and the bytes that belong to them. */
  size: { canvas: [number, number]; scene: [number, number]; bytes: number };
  place: string;
  /** How often Safari has closed the page for want of memory. */
  broken: number;
}

const name = ({ level, scale, bridge }: Tuning): string => `${level}${bridge ? '+' : ''}${scale < 1 ? ` ${Math.round(scale * 100)}%` : ''}`;
const MB = 1048576;
/** Milliseconds between two looks. Counting the memory takes a while, so that comes less often. */
const EVERY = 500;
const COUNT_EVERY = 5000;

/** A few lines of numbers in the corner, so that a picture of the screen tells how the page runs there. */
export class StatsPanel {
  readonly element = h('pre', { class: 'stats', 'aria-hidden': 'true' });
  private readonly pace = new Pace();
  private readonly behind: Behind;
  private readonly changes: string[] = [];
  private readonly start = performance.now();
  private last = '';
  private shown = 0;
  private counted = -COUNT_EVERY;
  private memory = { pictures: 0, shapes: 0 };

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly scene: Object3D,
    private readonly chip: string,
    private readonly facts: () => Facts,
  ) {
    this.behind = new Behind(renderer);
  }

  /** After each frame. `began`: when the page started on it, `took`: the time since the frame before. */
  frame(began: number, took: number): void {
    const now = performance.now();
    this.pace.add(began, took, now - began);
    this.behind.look(now);
    if (now - this.shown < EVERY) return;
    this.shown = now;
    const facts = this.facts();
    const quality = name(facts.tuning);
    const seconds = Math.round((now - this.start) / 1000);
    if (quality !== this.last) this.changes.push(`${quality} at ${seconds} s`);
    this.last = quality;
    if (now - this.counted > COUNT_EVERY) {
      this.counted = now;
      this.memory = sceneBytes(this.scene);
    }
    const { fps, median, slowest, work } = this.pace.read;
    const { pictures, shapes } = this.memory;
    const { calls, triangles } = this.renderer.info.render;
    const { canvas, scene, bytes } = facts.size;
    this.element.textContent = [
      `${fps.toFixed(0)} fps  frame ${median.toFixed(1)} ms, slowest ${slowest.toFixed(0)}`,
      `page ${work.toFixed(1)} ms  graphics behind ${this.behind.ms.toFixed(0)} ms`,
      `quality ${quality} (${facts.automatic ? 'automatic' : 'fixed'})${facts.loading ? ', loading' : ''}`,
      `drawn ${scene.join('x')} on ${canvas.join('x')}, screen ${window.innerWidth}x${window.innerHeight} @${window.devicePixelRatio}`,
      `memory ~${Math.round((pictures + shapes + bytes) / MB)} MB: pictures ${Math.round(pictures / MB)}, shapes ${Math.round(shapes / MB)}, screen ${Math.round(bytes / MB)}`,
      `${calls} calls, ${(triangles / 1e6).toFixed(2)}M triangles`,
      `${this.chip.slice(0, 44)}`,
      `${facts.place}  ${seconds} s${facts.broken > 0 ? `  broke off ${facts.broken}x` : ''}`,
      `was ${this.changes.slice(-4).join(', ')}`,
    ].join('\n');
  }
}
