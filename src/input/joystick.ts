import { h } from '../ui/dom';

const RADIUS = 46;
/** Pushing the thumb this far from where it landed runs. A little less keeps running, so it does not flicker. */
const RUN_AT = 78;
const RUN_UNTIL = 64;

/** Left thumb stick. It recentres under the thumb, anywhere in its zone. */
export class Joystick {
  readonly element: HTMLElement;
  private readonly base: HTMLElement;
  private readonly knob: HTMLElement;
  private pointer: number | null = null;
  private originX = 0;
  private originY = 0;

  constructor(private readonly output: { x: number; y: number; run: boolean }) {
    this.knob = h('div', { class: 'stick-knob' });
    this.base = h('div', { class: 'stick-base' }, this.knob);
    this.element = h('div', { class: 'stick-zone', 'aria-hidden': 'true' }, this.base);
    // Holding a thumb still must not open the browser's menu.
    this.element.addEventListener('contextmenu', (e) => e.preventDefault());
    this.element.addEventListener('pointerdown', (e) => this.start(e));
    this.element.addEventListener('pointermove', (e) => this.drag(e));
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
      this.element.addEventListener(type, (e) => {
        if (e.pointerId === this.pointer) this.reset();
      });
    }
  }

  reset(): void {
    this.pointer = null;
    this.output.x = this.output.y = 0;
    this.setRun(false);
    this.base.style.translate = '';
    this.knob.style.translate = '';
    this.element.classList.remove('is-active');
  }

  private start(e: PointerEvent): void {
    if (this.pointer !== null) return;
    e.preventDefault();
    this.pointer = e.pointerId;
    try {
      this.element.setPointerCapture(e.pointerId);
    } catch {}
    this.base.style.translate = '';
    const rest = this.base.getBoundingClientRect();
    this.originX = e.clientX;
    this.originY = e.clientY;
    this.base.style.translate = `${e.clientX - rest.x - rest.width / 2}px ${e.clientY - rest.y - rest.height / 2}px`;
    this.element.classList.add('is-active');
  }

  private drag(e: PointerEvent): void {
    if (e.pointerId !== this.pointer) return;
    const dx = e.clientX - this.originX;
    const dy = e.clientY - this.originY;
    const length = Math.hypot(dx, dy);
    const k = length > RADIUS ? RADIUS / length : 1;
    this.knob.style.translate = `${dx * k}px ${dy * k}px`;
    const strength = Math.min(1, length / RADIUS);
    // A small dead zone, so a resting thumb does not creep.
    const amount = strength < 0.15 ? 0 : (strength - 0.15) / 0.85;
    this.output.x = length > 0 ? (dx / length) * amount : 0;
    this.output.y = length > 0 ? (-dy / length) * amount : 0;
    this.setRun(length > (this.output.run ? RUN_UNTIL : RUN_AT));
  }

  private setRun(on: boolean): void {
    this.output.run = on;
    this.element.classList.toggle('is-running', on);
  }
}
