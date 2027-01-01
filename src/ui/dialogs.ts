import type { CampusData, Ground, QualityChoice, Stop, TimeOfDay } from '../types';
import { h, icon, iconButton, radioGroup } from './dom';
import { type MapState, MapView } from './map-view';

/** A native modal dialog: focus trap, Escape and inert background come from the browser. */
abstract class Sheet {
  readonly element: HTMLDialogElement;

  constructor(title: string, className: string, onToggle: () => void) {
    this.element = h(
      'dialog',
      { class: `sheet ${className}`, 'aria-label': title },
      h('header', {}, h('h2', {}, title), iconButton('close', 'Close', () => this.element.close(), 'Esc')),
    );
    this.element.addEventListener('close', () => onToggle());
    this.element.addEventListener('click', (e) => {
      if (e.target === this.element) this.element.close();
    });
    this.notify = onToggle;
  }
  private readonly notify: () => void;

  get isOpen(): boolean {
    return this.element.open;
  }
  open(): void {
    if (this.element.open) return;
    this.element.showModal();
    this.notify();
  }
  close(): void {
    if (this.element.open) this.element.close();
  }
}

/** The campus directory: the whole map with numbered stops, and the same stops as a list. */
export class MapDialog extends Sheet {
  private readonly view: MapView;
  private readonly count = h('p', { class: 'found' });
  private readonly items = new Map<string, HTMLButtonElement>();

  constructor(
    data: CampusData,
    private readonly state: () => MapState,
    actions: { onTravel: (stop: Stop) => void; onTour: () => void },
    onToggle: () => void,
  ) {
    super('Campus map', 'map-sheet', onToggle);
    this.view = new MapView(data.map, data.stops);
    const { canvas } = this.view;
    canvas.className = 'campus-map';
    canvas.style.aspectRatio = String(this.view.aspect);
    canvas.setAttribute('aria-hidden', 'true'); // The list below offers the same stops.
    const go = (stop: Stop): void => {
      this.close();
      actions.onTravel(stop);
    };
    canvas.addEventListener('click', (e) => {
      const stop = this.view.stopAt(e.offsetX, e.offsetY, 22);
      if (stop) go(stop);
    });
    canvas.addEventListener('pointermove', (e) => {
      canvas.style.cursor = this.view.stopAt(e.offsetX, e.offsetY, 22) ? 'pointer' : '';
    });
    const list = h(
      'ol',
      { class: 'stop-list' },
      ...data.stops.map((stop, i) => {
        const button = h(
          'button',
          { type: 'button', onClick: () => go(stop) },
          h('span', { class: 'stop-number' }, String(i + 1)),
          h('span', { class: 'stop-name' }, stop.title),
          h('span', { class: 'stop-found' }, icon('check'), h('span', { class: 'visually-hidden' }, 'Visited')),
        );
        this.items.set(stop.id, button);
        return h('li', {}, button);
      }),
    );
    this.element.append(
      h(
        'div',
        { class: 'map-body' },
        h('div', { class: 'map-frame' }, canvas),
        h(
          'div',
          { class: 'map-side' },
          h('p', { class: 'map-help' }, 'Choose a stop to go straight there.'),
          h('p', { class: 'map-credit' }, h('a', { href: 'https://www.openstreetmap.org/copyright', target: '_blank', rel: 'noopener' }, '© OpenStreetMap contributors')),
          list,
          h(
            'footer',
            {},
            this.count,
            h('button', { type: 'button', class: 'button', onClick: () => { this.close(); actions.onTour(); } }, 'Start guided tour'),
          ),
        ),
      ),
    );
  }

  override open(): void {
    super.open();
    this.refresh();
    // The first layout can come before the canvas has its size.
    requestAnimationFrame(() => this.refresh());
  }

  refresh(): void {
    if (!this.element.open) return;
    const state = this.state();
    let found = 0;
    for (const [id, button] of this.items) {
      const seen = state.discovered.has(id);
      if (seen) found++;
      button.classList.toggle('is-found', seen);
    }
    this.count.textContent = `${found} of ${this.items.size} visited`;
    this.view.draw(state);
  }
}

export interface SettingsValues {
  time: TimeOfDay;
  ground?: Ground;
  quality: QualityChoice;
  alwaysRun: boolean;
  pointerLock: boolean;
  sound?: boolean;
  /** 0 to 1. */
  volume?: number;
  music?: boolean;
  musicVolume?: number;
  /** Whether the numbers about the speed show. */
  speed?: boolean;
}

/** A checkbox with a slider for loudness beside it. Loudness goes from 0 to 1. */
function levelField(name: string, sliderName: string, onToggle?: (on: boolean) => void, onLevel?: (level: number) => void) {
  const check = h('input', {
    type: 'checkbox',
    onChange: () => {
      slider.disabled = !check.checked;
      onToggle?.(check.checked);
    },
  });
  const show = (): void => {
    slider.style.setProperty('--at', `${((Number(slider.value) - 5) / 95) * 100}%`);
    slider.setAttribute('aria-valuetext', `${slider.value} percent`);
  };
  const slider = h('input', { type: 'range', min: 5, max: 100, step: 5, 'aria-label': sliderName, onInput: () => {
    show();
    onLevel?.(Number(slider.value) / 100);
  } });
  return {
    element: h('div', { class: 'sound-field' }, h('label', { class: 'check' }, check, h('span', {}, name)), h('div', { class: 'volume' }, icon('quiet'), slider, icon('loud'))),
    set: (on: boolean, level: number): void => {
      check.checked = on;
      slider.disabled = !on;
      slider.value = String(Math.round(level * 100));
      show();
    },
  };
}

export class SettingsDialog extends Sheet {
  private readonly time: ReturnType<typeof radioGroup<TimeOfDay>>;
  private readonly ground: ReturnType<typeof radioGroup<Ground>>;
  private readonly quality: ReturnType<typeof radioGroup<QualityChoice>>;
  private readonly run: HTMLInputElement;
  private readonly lock: HTMLInputElement;
  private readonly speed: HTMLInputElement;
  private readonly sound: ReturnType<typeof levelField>;
  private readonly music: ReturnType<typeof levelField>;
  private readonly qualityNote = h('p', { class: 'field-note' });

  constructor(
    actions: {
      onTime: (v: TimeOfDay) => void;
      onGround?: (v: Ground) => void;
      onQuality: (v: QualityChoice) => void;
      onAlwaysRun: (v: boolean) => void;
      onPointerLock: (v: boolean) => void;
      onSound?: (on: boolean) => void;
      onVolume?: (volume: number) => void;
      onMusic?: (on: boolean) => void;
      onMusicVolume?: (volume: number) => void;
      onSpeed?: (on: boolean) => void;
      onChangeCharacter: () => void;
    },
    onToggle: () => void,
  ) {
    super('Settings', 'settings-sheet', onToggle);
    this.time = radioGroup<TimeOfDay>('time', 'Time of day', [
      { value: 'morning', label: 'Morning' },
      { value: 'golden', label: 'Golden hour' },
      { value: 'night', label: 'Night' },
    ], actions.onTime);
    this.ground = radioGroup<Ground>('ground', 'Weather', [
      { value: 'dry', label: 'Dry' },
      { value: 'wet', label: 'After rain' },
      { value: 'rain', label: 'Raining' },
    ], (v) => actions.onGround?.(v));
    this.quality = radioGroup<QualityChoice>('quality', 'Picture quality', [
      { value: 'auto', label: 'Automatic' },
      { value: 'low', label: 'Low' },
      { value: 'medium', label: 'Medium' },
      { value: 'high', label: 'High' },
    ], actions.onQuality);
    this.run = h('input', { type: 'checkbox', onChange: () => actions.onAlwaysRun(this.run.checked) });
    this.lock = h('input', { type: 'checkbox', onChange: () => actions.onPointerLock(this.lock.checked) });
    this.speed = h('input', { type: 'checkbox', onChange: () => actions.onSpeed?.(this.speed.checked) });
    this.sound = levelField('Sound', 'Volume', actions.onSound, actions.onVolume);
    this.music = levelField('Music', 'Music volume', actions.onMusic, actions.onMusicVolume);
    this.element.append(
      h(
        'div',
        { class: 'sheet-body' },
        this.time.element,
        actions.onGround !== undefined && this.ground.element,
        this.quality.element,
        this.qualityNote,
        actions.onSound !== undefined && this.sound.element,
        actions.onMusic !== undefined && this.music.element,
        h('label', { class: 'check' }, this.run, h('span', {}, 'Always run', h('small', {}, 'Hold Shift to walk instead'))),
        h('label', { class: 'check mouse-only' }, this.lock, h('span', {}, 'Look without dragging', h('small', {}, 'Click the view to capture the mouse, Esc to release it'))),
        actions.onSpeed !== undefined && h('label', { class: 'check' }, this.speed, h('span', {}, 'Show speed', h('small', {}, 'Numbers in the corner, for a picture of the screen when something runs badly'))),
        h('button', { type: 'button', class: 'button', onClick: () => { this.close(); actions.onChangeCharacter(); } }, 'Change character'),
      ),
    );
  }

  set(values: SettingsValues, activeQuality: string): void {
    this.time.set(values.time);
    this.ground.set(values.ground ?? 'dry');
    this.quality.set(values.quality);
    this.run.checked = values.alwaysRun;
    this.lock.checked = values.pointerLock;
    this.speed.checked = values.speed ?? false;
    this.sound.set(values.sound ?? true, values.volume ?? 0.6);
    this.music.set(values.music ?? true, values.musicVolume ?? 0.4);
    this.qualityNote.textContent = values.quality === 'auto' ? `Now using ${activeQuality}, based on how fast your device draws.` : '';
    this.qualityNote.hidden = values.quality !== 'auto';
  }
}

/** The film. It is fetched only when somebody opens it. */
export class FilmDialog extends Sheet {
  private readonly video = h('video', { class: 'film', controls: true, playsinline: true, preload: 'none' });

  constructor(private readonly source: string, onToggle: () => void) {
    super('Film', 'film-sheet', onToggle);
    this.element.append(this.video);
    this.element.addEventListener('close', () => this.video.pause());
  }

  override open(): void {
    if (!this.video.src) this.video.src = this.source;
    super.open();
    void this.video.play().catch(() => undefined); // Some browsers wait for a tap on the controls.
  }
}

export class HelpDialog extends Sheet {
  constructor(disclaimer: string, onToggle: () => void) {
    super('Help', 'help-sheet', onToggle);
    const table = (className: string, title: string, rows: [string, string][]): HTMLElement =>
      h(
        'section',
        { class: className },
        h('h3', {}, title),
        h('dl', { class: 'keys' }, ...rows.map(([what, how]) => h('div', {}, h('dt', {}, what), h('dd', {}, how)))),
      );
    this.element.append(
      h(
        'div',
        { class: 'sheet-body' },
        table('help-keys', 'Keyboard and mouse', [
          ['Walk', 'W A S D or arrow keys'],
          ['Run', 'Hold Shift'],
          ['Look around', 'Drag the view'],
          ['Move the camera closer', 'Mouse wheel'],
          ['Read about a place', 'E'],
          ['Wave', 'T'],
          ['Campus map', 'M'],
          ['Change the time of day', 'L'],
          ['Close a panel', 'Esc'],
        ]),
        table('help-touch', 'Touch', [
          ['Walk', 'Thumb stick on the left'],
          ['Look around', 'Drag anywhere else'],
          ['Move the camera closer', 'Pinch'],
          ['Run', 'Push the thumb stick further, or tap the button on the right to keep running'],
          ['Wave', 'Hand button on the right'],
          ['Read about a place, use stairs and doors', 'Tap the sign that appears'],
        ]),
        h('p', { class: 'help-about' }, 'Places marked “Artist’s interpretation” are filled in where no plan or photograph of that exact spot was found.'),
        h('p', { class: 'help-about' }, disclaimer),
      ),
    );
  }
}
