import type { CharacterId } from '../types';
import { h, icon, radioGroup } from './dom';

export const DISCLAIMER = 'Unofficial student project. Not affiliated with or endorsed by New Era University.';

/** Progress while the campus downloads. */
export class LoadingScreen {
  private readonly bar = h('div', { class: 'progress-fill' });
  private readonly track = h('div', {
    class: 'progress', role: 'progressbar', 'aria-label': 'Loading the campus', 'aria-valuemin': 0, 'aria-valuemax': 100,
  }, this.bar);
  private readonly note = h('p', { class: 'loading-note' }, 'Connecting');
  readonly element: HTMLElement;

  /** `picture`: a traced view of the campus to look at while the live one loads. */
  constructor(picture: string) {
    const image = h('img', { class: 'loading-picture', src: picture, alt: '', onError: () => image.remove() });
    this.element = h(
      'section',
      { class: 'screen loading' },
      image,
      h('div', { class: 'loading-sign' }, h('h1', {}, 'New Era University'), h('p', { class: 'lede' }, 'Campus walkthrough'), this.track, this.note),
    );
  }

  /** `fraction` null: downloads are done and the scene is being prepared. `total`: null while nobody knows it. */
  set(fraction: number | null, bytes = 0, total: number | null = null): void {
    const percent = Math.round((fraction ?? 1) * 100);
    this.bar.style.scale = `${percent / 100} 1`;
    this.track.setAttribute('aria-valuenow', String(percent));
    this.note.textContent = fraction === null ? 'Preparing the campus' : `Loading the campus, ${(bytes / 1e6).toFixed(1)}${total === null ? '' : ` of ${(total / 1e6).toFixed(1)}`} MB`;
  }
}

/** Full-page explanation when the walkthrough cannot run. */
export function errorScreen(title: string, message: string, detail: string | null, action: { label: string; run: () => void } | null): HTMLElement {
  return h(
    'section',
    { class: 'screen error', role: 'alert' },
    h(
      'div',
      { class: 'loading-sign' },
      h('h1', {}, title),
      h('p', {}, message),
      detail ? h('p', { class: 'error-detail' }, detail) : null,
      action ? h('button', { type: 'button', class: 'button primary', onClick: action.run }, action.label) : null,
    ),
  );
}

export interface StartActions {
  onCharacter: (id: CharacterId) => void;
  onWalk: () => void;
  onTour: () => void;
  onFilm: () => void;
}

/** Character choice and the two ways in. The students themselves stand in the 3D view beside it. */
export class StartScreen {
  readonly element: HTMLElement;
  private readonly choice: ReturnType<typeof radioGroup<CharacterId>>;
  private readonly walk: HTMLButtonElement;

  constructor(stopCount: number, minutes: number, hasFilm: boolean, actions: StartActions) {
    this.choice = radioGroup<CharacterId>(
      'character',
      'Who are you walking as?',
      [
        { value: 'student_f', label: 'Female student' },
        { value: 'student_m', label: 'Male student' },
      ],
      actions.onCharacter,
    );
    const row = (direction: string, title: string, note: string, run: () => void): HTMLButtonElement =>
      h(
        'button',
        { type: 'button', class: 'sign-row', onClick: run },
        h('span', { class: `sign-arrow ${direction}` }, icon(direction === 'film' ? 'play' : 'arrow')),
        h('span', { class: 'sign-text' }, h('strong', {}, title), h('span', {}, note)),
      );
    this.walk = row('ahead', 'Walk freely', 'Explore the campus at your own pace', actions.onWalk);
    const tour = row('right', 'Guided tour', `${stopCount} stops, about ${minutes} ${minutes === 1 ? 'minute' : 'minutes'}`, actions.onTour);
    if (stopCount === 0) tour.disabled = true;
    this.element = h(
      'section',
      { class: 'screen start', 'aria-label': 'Start' },
      h(
        'div',
        { class: 'start-panel' },
        h('header', {}, h('h1', {}, 'New Era University'), h('p', { class: 'lede' }, 'Walk the Quezon City campus')),
        this.choice.element,
        h('div', { class: 'sign-rows' }, this.walk, tour, hasFilm && row('film', 'Watch the film', 'The campus, rendered in Blender', actions.onFilm)),
        h('p', { class: 'disclaimer' }, DISCLAIMER),
      ),
    );
  }

  show(character: CharacterId, focus: boolean): void {
    this.element.hidden = false;
    this.choice.set(character);
    if (focus) this.walk.focus({ preventScroll: true });
  }

  hide(): void {
    this.element.hidden = true;
  }
}
