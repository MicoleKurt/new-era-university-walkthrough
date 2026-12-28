import { h } from './dom';

const MS = 260;

/** A plain fade, used for fast travel and in place of camera flights with reduced motion. */
export class Curtain {
  readonly element = h('div', { class: 'curtain', 'aria-hidden': 'true' });
  private token = 0;

  /** Covers the view, runs `change`, then uncovers it, once what `change` returns is done. A newer call replaces an unfinished one. */
  async through(change: () => Promise<unknown> | null | void): Promise<void> {
    const token = ++this.token;
    this.element.classList.add('is-closed');
    await wait(MS);
    if (token !== this.token) return;
    const waiting = change();
    if (waiting) {
      this.element.textContent = 'Loading this room';
      await waiting;
      this.element.textContent = '';
    }
    // Give the renderer a moment to draw the new place before showing it.
    await wait(90);
    if (token === this.token) this.element.classList.remove('is-closed');
  }

  cancel(): void {
    this.token++;
    this.element.classList.remove('is-closed');
  }
}

const wait = (ms: number): Promise<void> => new Promise((resolve) => window.setTimeout(resolve, ms));
