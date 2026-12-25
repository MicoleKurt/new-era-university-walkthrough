import { clamp } from '../core/math';

export type Action = 'interact' | 'wave' | 'map' | 'help' | 'time' | 'close';

const MOVE_KEYS: Record<string, [number, number]> = {
  KeyW: [0, 1], ArrowUp: [0, 1],
  KeyS: [0, -1], ArrowDown: [0, -1],
  KeyA: [-1, 0], ArrowLeft: [-1, 0],
  KeyD: [1, 0], ArrowRight: [1, 0],
};
const ACTION_KEYS: Record<string, Action> = {
  KeyE: 'interact', KeyT: 'wave', KeyM: 'map', KeyH: 'help', KeyL: 'time', Escape: 'close',
};
const LOOK_SPEED = 0.0042;
const TOUCH_LOOK_SPEED = 0.0062;
const PAD_LOOK_SPEED = 2.6;
const DEAD_ZONE = 0.18;

/** Merges keyboard, mouse, touch and gamepad into one movement vector and one look delta. */
export class Input {
  /** Set by the touch joystick: x right, y forward, length 0 to 1. `run` while the thumb is pushed past the ring. */
  readonly stick = { x: 0, y: 0, run: false };
  runToggle = false;
  pointerLock = false;

  private readonly held = new Set<string>();
  private readonly pointers = new Map<number, { x: number; y: number }>();
  private lookX = 0;
  private lookY = 0;
  private zoom = 1;
  private pinch = 0;
  private padButtons: boolean[] = [];
  private readonly abort = new AbortController();

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly onAction: (action: Action) => void,
    /** While true, movement and actions are ignored, for example when a dialog is open. */
    private readonly isBlocked: () => boolean,
  ) {
    const options = { signal: this.abort.signal };
    window.addEventListener('keydown', (e) => this.keyDown(e), options);
    window.addEventListener('keyup', (e) => this.held.delete(e.code), options);
    window.addEventListener('blur', () => this.release(), options);
    canvas.addEventListener('pointerdown', (e) => this.pointerDown(e), options);
    canvas.addEventListener('pointermove', (e) => this.pointerMove(e), options);
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
      canvas.addEventListener(type, (e) => this.pointerUp(e), options);
    }
    // Safari on iPhone scales the whole page on a pinch, whatever the viewport tag says.
    document.addEventListener('gesturestart', (e) => e.preventDefault(), { ...options, passive: false });
    canvas.addEventListener('contextmenu', (e) => e.preventDefault(), options);
    canvas.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        this.zoom *= Math.exp(clamp(e.deltaY, -120, 120) * 0.0014);
      },
      { ...options, passive: false },
    );
  }

  /** Lets go of everything. Without this, a key held while the window loses focus would stay down. */
  release(): void {
    this.held.clear();
    this.pointers.clear();
    this.stick.x = this.stick.y = 0;
    this.stick.run = false;
    this.lookX = this.lookY = 0;
  }

  /** Wanted movement relative to the camera, length 0 to 1. */
  move(): { x: number; y: number; run: boolean } {
    if (this.isBlocked()) return { x: 0, y: 0, run: false };
    let { x, y } = this.stick;
    for (const code of this.held) {
      const v = MOVE_KEYS[code];
      if (v) {
        x += v[0];
        y += v[1];
      }
    }
    const pad = this.pad();
    if (pad) {
      x += dead(pad.axes[0]);
      y -= dead(pad.axes[1]);
    }
    const length = Math.hypot(x, y);
    if (length > 1) {
      x /= length;
      y /= length;
    }
    const shift = this.held.has('ShiftLeft') || this.held.has('ShiftRight') || (pad?.buttons[7]?.pressed ?? false);
    return { x, y, run: shift !== this.runToggle || this.stick.run };
  }

  /** Look and zoom since the last call. */
  takeLook(dt: number): { x: number; y: number; zoom: number } {
    const pad = this.pad();
    if (pad && !this.isBlocked()) {
      this.lookX += dead(pad.axes[2]) * PAD_LOOK_SPEED * dt;
      this.lookY += dead(pad.axes[3]) * PAD_LOOK_SPEED * dt;
      this.padPress(pad, 0, 'interact');
      this.padPress(pad, 3, 'wave');
      this.padPress(pad, 8, 'map');
    }
    const out = { x: this.lookX, y: this.lookY, zoom: this.zoom };
    this.lookX = this.lookY = 0;
    this.zoom = 1;
    return out;
  }

  dispose(): void {
    this.abort.abort();
    if (document.pointerLockElement === this.canvas) document.exitPointerLock();
  }

  private keyDown(e: KeyboardEvent): void {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    // Radio groups and other form controls own the arrow keys while they have focus.
    const typing = e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement;
    if (typing || this.isBlocked()) return;
    if (MOVE_KEYS[e.code] || e.code.startsWith('Shift')) {
      if (e.code.startsWith('Arrow')) e.preventDefault();
      this.held.add(e.code);
    }
    const action = ACTION_KEYS[e.code];
    if (action && !e.repeat) this.onAction(action);
  }

  private pointerDown(e: PointerEvent): void {
    if (this.isBlocked()) return;
    this.canvas.focus({ preventScroll: true });
    if (e.pointerType === 'mouse' && this.pointerLock && document.pointerLockElement !== this.canvas) {
      void Promise.resolve(this.canvas.requestPointerLock()).catch(() => {});
      return;
    }
    // Capture fails for a pointer that is already gone. Dragging still works without it.
    try {
      this.canvas.setPointerCapture(e.pointerId);
    } catch {}
    this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    this.pinch = 0;
  }

  private pointerMove(e: PointerEvent): void {
    if (document.pointerLockElement === this.canvas) {
      this.lookX += e.movementX * LOOK_SPEED * 0.6;
      this.lookY += e.movementY * LOOK_SPEED * 0.6;
      return;
    }
    const last = this.pointers.get(e.pointerId);
    if (!last) return;
    const dx = e.clientX - last.x;
    const dy = e.clientY - last.y;
    last.x = e.clientX;
    last.y = e.clientY;
    if (this.pointers.size >= 2) {
      const [a, b] = [...this.pointers.values()];
      const spread = Math.hypot(a.x - b.x, a.y - b.y);
      if (this.pinch > 0 && spread > 0) this.zoom *= this.pinch / spread;
      this.pinch = spread;
      return;
    }
    const speed = e.pointerType === 'touch' ? TOUCH_LOOK_SPEED : LOOK_SPEED;
    this.lookX += dx * speed;
    this.lookY += dy * speed;
  }

  private pointerUp(e: PointerEvent): void {
    this.pointers.delete(e.pointerId);
    this.pinch = 0;
  }

  private pad(): Gamepad | null {
    return navigator.getGamepads?.().find((p) => p?.connected && p.mapping === 'standard') ?? null;
  }

  private padPress(pad: Gamepad, button: number, action: Action): void {
    const pressed = pad.buttons[button]?.pressed ?? false;
    if (pressed && !this.padButtons[button]) this.onAction(action);
    this.padButtons[button] = pressed;
  }
}

const dead = (v = 0): number => (Math.abs(v) < DEAD_ZONE ? 0 : (v - Math.sign(v) * DEAD_ZONE) / (1 - DEAD_ZONE));
