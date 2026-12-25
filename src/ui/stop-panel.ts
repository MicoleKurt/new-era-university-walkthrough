import type { Stop } from '../types';
import { h, icon, iconButton } from './dom';

/** The information sign for one stop, shared by free walk and the guided tour. */
export class StopPanel {
  readonly element: HTMLElement;
  private readonly title = h('h2', { tabindex: -1 });
  private readonly subtitle = h('p', { class: 'panel-subtitle' });
  private readonly body = h('p', { class: 'panel-body' });
  private readonly origin = h('div', { class: 'panel-origin' });
  private readonly counter = h('p', { class: 'tour-count' });
  private readonly progress = h('div', { class: 'progress-fill' });
  private readonly pause: HTMLButtonElement;
  private readonly previous: HTMLButtonElement;
  private readonly next: HTMLButtonElement;
  private readonly stills: HTMLButtonElement;
  private readonly controls: HTMLElement;
  private readonly close: HTMLButtonElement;

  constructor(actions: { onClose: () => void; onPrevious: () => void; onNext: () => void; onPause: () => void; onStills: () => void }) {
    this.close = iconButton('close', 'Close', actions.onClose, 'Esc');
    this.previous = iconButton('previous', 'Previous stop', actions.onPrevious);
    this.pause = iconButton('pause', 'Pause tour', actions.onPause);
    this.next = iconButton('next', 'Next stop', actions.onNext);
    this.stills = h('button', { type: 'button', class: 'button quiet', 'aria-pressed': 'true', title: 'Pictures traced in Blender, or the live 3D view', onClick: actions.onStills }, 'Fine render');
    this.controls = h(
      'div',
      { class: 'tour-controls', role: 'group', 'aria-label': 'Tour controls' },
      this.previous,
      this.pause,
      this.next,
      this.counter,
      this.stills,
      h('button', { type: 'button', class: 'button quiet', onClick: actions.onClose }, 'Exit tour'),
    );
    this.element = h(
      'section',
      { class: 'stop-panel', 'aria-label': 'About this place', hidden: true },
      h('div', { class: 'panel-progress', 'aria-hidden': 'true' }, this.progress),
      h(
        'div',
        { class: 'panel-content' },
        h('header', {}, h('div', {}, this.title, this.subtitle), this.close),
        this.body,
        this.origin,
      ),
      this.controls,
    );
  }

  get isOpen(): boolean {
    return !this.element.hidden;
  }

  showStop(stop: Stop, focus: boolean): void {
    this.fill(stop);
    this.element.classList.remove('is-tour');
    this.controls.hidden = true;
    this.close.hidden = false;
    this.element.hidden = false;
    if (focus) this.title.focus({ preventScroll: true });
  }

  showTour(stop: Stop, index: number, count: number, paused: boolean, stills: boolean): void {
    this.fill(stop);
    this.element.classList.add('is-tour');
    this.controls.hidden = false;
    this.close.hidden = true;
    this.element.hidden = false;
    this.counter.textContent = `${index + 1} of ${count}`;
    this.stills.hidden = stop.render === null;
    this.stills.setAttribute('aria-pressed', String(stills));
    // aria-disabled keeps focus on the button when the first or last stop is reached.
    this.previous.setAttribute('aria-disabled', String(index === 0));
    this.next.setAttribute('aria-label', index === count - 1 ? 'Finish tour' : 'Next stop');
    this.next.title = index === count - 1 ? 'Finish tour' : 'Next stop';
    const label = paused ? 'Resume tour' : 'Pause tour';
    if (this.pause.getAttribute('aria-label') !== label) {
      this.pause.setAttribute('aria-label', label);
      this.pause.title = label;
      this.pause.replaceChildren(icon(paused ? 'play' : 'pause'));
    }
  }

  setProgress(fraction: number): void {
    this.progress.style.scale = `${fraction} 1`;
  }

  focusControls(): void {
    this.next.focus({ preventScroll: true });
  }

  hide(): void {
    this.element.hidden = true;
  }

  private fill(stop: Stop): void {
    this.title.textContent = stop.title;
    this.subtitle.textContent = stop.subtitle;
    this.subtitle.hidden = stop.subtitle === '';
    this.body.textContent = stop.body;
    this.origin.replaceChildren();
    if (!stop.sourced) this.origin.append(h('span', { class: 'interpretation' }, 'Artist’s interpretation'));
    else if (stop.source) {
      const host = new URL(stop.source).hostname.replace(/^www\./, '');
      this.origin.append(
        h('a', { href: stop.source, target: '_blank', rel: 'noopener noreferrer' }, `Source: ${host}`, icon('external'), h('span', { class: 'visually-hidden' }, ' (opens in a new tab)')),
      );
    }
  }
}
