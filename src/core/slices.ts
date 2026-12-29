/*
 * Long work in small pieces. Parts of the campus arrive while the visitor walks, and a phone that stops for a tenth of a second to unpack
 * a house drops several pictures in a row. Such work is written as a generator that stops after every small step.
 */

/** Milliseconds of work between two pictures. */
const LEAST = 7;
/** Where pictures take long anyway, more work fits beside them. */
const SHARE = 0.25;
const MOST = 120;

/** Does all the work at once. For the time before the first picture. */
export function atOnce<T>(work: Generator<unknown, T>): T {
  for (;;) {
    const { done, value } = work.next();
    if (done) return value as T;
  }
}

/** Resolves when the page has drawn its next picture. In a hidden page, which draws none, after a moment. */
const drawn = (): Promise<void> =>
  new Promise((resolve) => {
    let open = true;
    const go = (): void => {
      if (!open) return;
      open = false;
      window.clearTimeout(timer);
      // After the picture, not before it.
      window.setTimeout(resolve);
    };
    const timer = window.setTimeout(go, 1000);
    window.requestAnimationFrame(go);
  });

/** Shares the time between several works that are cut into slices. */
export class Slices {
  private budget = LEAST;
  private until = 0;
  private urgent = 0;

  /** Call this between small steps. Waits for the next picture once the time for this one is used up. */
  async rest(): Promise<void> {
    if (performance.now() < this.until) return;
    const from = performance.now();
    await drawn();
    const now = performance.now();
    this.budget = this.urgent > 0 ? MOST : Math.min(MOST, Math.max(LEAST, (now - from) * SHARE));
    this.until = now + this.budget;
  }

  /** While somebody waits behind a dark screen for `work`, everything takes larger steps. */
  async hurry<T>(work: Promise<T>): Promise<T> {
    this.urgent++;
    try {
      return await work;
    } finally {
      this.urgent--;
    }
  }

  /** Waits for the next picture in any case. For steps that cannot be cut any finer. */
  async next(): Promise<void> {
    if (this.urgent === 0) this.until = 0;
    await this.rest();
  }

  /** The same work as atOnce(), spread over several pictures. */
  async run<T>(work: Generator<unknown, T>): Promise<T> {
    for (;;) {
      await this.rest();
      const { done, value } = work.next();
      if (done) return value as T;
    }
  }
}
export const slices = new Slices();
