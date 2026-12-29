import { AssetError } from './campus-data';

/** Something that arrives while the visitor already walks. */
export interface Step<T = unknown> {
  /** The smallest number goes first. Asked again each time, because the visitor moves. */
  rank: () => number;
  load: () => Promise<T>;
  use: (loaded: T) => Promise<unknown> | void;
  failed: (error: unknown) => Promise<unknown> | void;
}
export const step = <T>(s: Step<T>): Step => s as Step;

/** Waits between tries, in milliseconds. Mobile connections come and go. */
const AGAIN = [1500, 6000];

async function persist<T>(load: () => Promise<T>, waits: readonly number[]): Promise<T> {
  for (const wait of waits) {
    try {
      return await load();
    } catch (error) {
      if (error instanceof AssetError && error.outdated) throw error;
      await new Promise((resolve) => setTimeout(resolve, wait));
    }
  }
  return load();
}

/**
 * Runs steps one after the other, and has the next one download meanwhile. What fails several times is left out. Ends early when `stopped` says so.
 */
export async function runSteps(steps: Step[], stopped: () => boolean, waits: readonly number[] = AGAIN): Promise<void> {
  const open = [...steps];
  const start = (): { step: Step; loaded: Promise<unknown> } | null => {
    if (open.length === 0) return null;
    const ranks = open.map((s) => s.rank());
    const [next] = open.splice(ranks.indexOf(Math.min(...ranks)), 1);
    const loaded = persist(next.load, waits);
    loaded.catch(() => undefined); // It is waited for below, which may be some time later.
    return { step: next, loaded };
  };
  let now = start();
  while (now && !stopped()) {
    const next = start();
    try {
      const loaded = await now.loaded;
      if (stopped()) return;
      await now.step.use(loaded);
    } catch (error) {
      await now.step.failed(error);
    }
    now = next;
  }
}
