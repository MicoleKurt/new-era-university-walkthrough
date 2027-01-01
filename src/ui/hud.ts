import type { TimeOfDay } from '../types';
import { h, icon, iconButton } from './dom';
import type { MapView } from './map-view';

const TIME_LABEL: Record<TimeOfDay, string> = { morning: 'Morning', golden: 'Golden hour', night: 'Night' };

export interface HudActions {
  onMap: () => void;
  onTime: () => void;
  onSettings: () => void;
  onHelp: () => void;
  onPrompt: () => void;
  onRunToggle: () => void;
  onWave: () => void;
  onMute: () => void;
  onMinimapClick: (x: number, y: number) => void;
}

/** Everything on screen while walking: a direction sign, a small map, four buttons and a prompt. */
export class Hud {
  readonly element: HTMLElement;
  private readonly arrow = h('span', { class: 'sign-arrow' }, icon('arrow'));
  private readonly place = h('strong');
  private readonly distance = h('span');
  private readonly sign = h('div', { class: 'wayfinder', hidden: true }, this.arrow, h('span', { class: 'sign-text' }, this.place, this.distance));
  private readonly promptText = h('span');
  private readonly prompt: HTMLButtonElement;
  private readonly toast = h('p', { class: 'toast', role: 'status' });
  private readonly time: HTMLButtonElement;
  private readonly run: HTMLButtonElement;
  private readonly sound: HTMLButtonElement;
  private readonly wake = h('button', { type: 'button', class: 'sound-hint', hidden: true }, icon('loud'), h('span', {}, 'Tap for sound'));
  private readonly touch: HTMLElement;
  private readonly hint = h(
    'dl',
    { class: 'key-hint' },
    ...(
      [
        ['W A S D', 'Walk'],
        ['Shift', 'Run'],
        ['Drag', 'Look around'],
        ['T', 'Wave'],
      ] as const
    ).map(([key, what]) => h('div', {}, h('dt', {}, key), h('dd', {}, what))),
  );
  private readonly touchHint = h(
    'dl',
    { class: 'key-hint touch-hint' },
    ...(
      [
        ['Left thumb', 'Walk. Push further to run'],
        ['Right thumb', 'Drag to look around'],
        ['Two fingers', 'Pinch to move the camera'],
      ] as const
    ).map(([key, what]) => h('div', {}, h('dt', {}, key), h('dd', {}, what))),
  );
  private toastTimer = 0;

  constructor(minimap: MapView, joystick: HTMLElement, actions: HudActions) {
    this.time = iconButton('morning', 'Time of day', actions.onTime, 'L');
    this.prompt = h('button', { type: 'button', class: 'prompt', hidden: true, onClick: actions.onPrompt }, h('kbd', {}, 'E'), this.promptText);
    this.sound = iconButton('loud', 'Turn the sound off', actions.onMute);
    this.run = h('button', { type: 'button', class: 'run-button', 'aria-pressed': 'false', 'aria-label': 'Run', onClick: actions.onRunToggle }, icon('run'));
    const wave = h('button', { type: 'button', class: 'run-button wave-button', 'aria-label': 'Wave', onClick: actions.onWave }, icon('wave'));
    this.touch = h('div', { class: 'touch-controls' }, joystick, this.run, wave);
    const mapButton = h(
      'button',
      {
        type: 'button',
        class: 'minimap',
        'aria-label': 'Open the campus map',
        title: 'Open the campus map (M)',
        onClick: (e: MouseEvent) => {
          // Keyboard activation has no pointer position, and always opens the full map.
          if (e.detail === 0) return actions.onMap();
          const box = minimap.canvas.getBoundingClientRect();
          actions.onMinimapClick(e.clientX - box.x, e.clientY - box.y);
        },
      },
      minimap.canvas,
    );
    this.element = h(
      'div',
      { class: 'hud', hidden: true },
      this.touch,
      this.sign,
      h(
        'div',
        { class: 'toolbar', role: 'toolbar', 'aria-label': 'Walkthrough tools' },
        iconButton('map', 'Campus map', actions.onMap, 'M'),
        this.time,
        this.sound,
        fullScreenButton(),
        iconButton('settings', 'Settings', actions.onSettings),
        iconButton('help', 'Help', actions.onHelp, 'H'),
      ),
      mapButton,
      // Any tap brings the sound. This only says so.
      h('div', { role: 'status' }, this.wake),
      h('div', { class: 'hud-bottom' }, this.toast, this.hint, this.touchHint, this.prompt),
    );
  }

  show(visible: boolean): void {
    this.element.hidden = !visible;
  }

  /** During the tour only the toolbar stays. */
  setTour(tour: boolean): void {
    this.element.classList.toggle('is-tour', tour);
  }

  /** Points to a place. `bearing` is clockwise from straight ahead, in radians; null means arrived. */
  setSign(title: string | null, metres: number, bearing: number | null): void {
    this.sign.hidden = title === null;
    if (title === null) return;
    if (this.place.textContent !== title) this.place.textContent = title;
    const here = bearing === null;
    this.sign.classList.toggle('is-here', here);
    const note = here ? 'You are here' : metres < 1000 ? `${Math.max(5, Math.round(metres / 5) * 5)} m` : `${(metres / 1000).toFixed(1)} km`;
    if (this.distance.textContent !== note) this.distance.textContent = note;
    this.arrow.style.setProperty('--turn', `${bearing ?? 0}rad`);
  }

  setPrompt(text: string | null): void {
    this.prompt.hidden = text === null;
    if (text !== null && this.promptText.textContent !== text) this.promptText.textContent = text;
  }

  hideHint(): void {
    this.hint.classList.add('is-gone');
    this.touchHint.classList.add('is-gone');
  }

  setTime(time: TimeOfDay): void {
    this.time.replaceChildren(icon(time));
    const label = `Time of day: ${TIME_LABEL[time].toLowerCase()}`;
    this.time.setAttribute('aria-label', label);
    this.time.title = `${label} (L)`;
  }

  setSound(on: boolean): void {
    this.sound.replaceChildren(icon(on ? 'loud' : 'muted'));
    this.sound.title = on ? 'Turn the sound off' : 'Turn the sound on';
    this.sound.setAttribute('aria-label', this.sound.title);
    this.sound.classList.toggle('is-off', !on);
  }

  /** The browser holds the sound back until somebody taps. */
  setWaiting(waiting: boolean): void {
    if (this.wake.hidden === waiting) this.wake.hidden = !waiting;
  }

  setRun(on: boolean): void {
    this.run.setAttribute('aria-pressed', String(on));
  }

  say(message: string): void {
    this.toast.textContent = message;
    this.toast.classList.add('is-visible');
    window.clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => this.toast.classList.remove('is-visible'), 2800);
  }
}

/** Hides the browser's bars, which take a good part of a phone's screen. Left out where the browser cannot do it, as on iPhone. */
function fullScreenButton(): HTMLButtonElement | null {
  if (!document.fullscreenEnabled) return null;
  const button = iconButton('full', 'Full screen', () => {
    const change = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen({ navigationUI: 'hide' });
    void change.catch(() => {});
  });
  button.classList.add('full-button');
  document.addEventListener('fullscreenchange', () => {
    const on = document.fullscreenElement !== null;
    button.replaceChildren(icon(on ? 'small' : 'full'));
    button.title = on ? 'Leave full screen' : 'Full screen';
    button.setAttribute('aria-label', button.title);
  });
  return button;
}
