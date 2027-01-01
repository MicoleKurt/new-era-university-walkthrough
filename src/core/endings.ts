/*
 * Safari closes a page that takes too much memory and loads it again. The page is told nothing, and would run into the same wall a second time.
 * So it leaves a note in its tab while it is in sight, and takes the note back whenever it ends in an ordinary way. A note that is still there
 * at the start means that the last visit broke off.
 */
const OPEN = 'neu-walk:open';
const BROKEN = 'neu-walk:broken-off';

export class Endings {
  /** How often the page broke off in this tab. */
  readonly broken: number;

  constructor(private readonly store: Pick<Storage, 'getItem' | 'setItem' | 'removeItem'> | null = tabStorage()) {
    let broken = 0;
    try {
      broken = Number(store?.getItem(BROKEN)) || 0;
      if (store?.getItem(OPEN)) store.setItem(BROKEN, String(++broken));
    } catch {
      // Then nobody knows.
    }
    this.broken = broken;
    this.inSight(true);
  }

  /** In the background phones close pages for other reasons. */
  inSight(seen: boolean): void {
    try {
      if (seen) this.store?.setItem(OPEN, '1');
      else this.store?.removeItem(OPEN);
    } catch {
      // As above.
    }
  }

  /** The graphics card took everything away, which has the same reason. */
  lost(): void {
    try {
      this.store?.setItem(BROKEN, String(this.broken + 1));
    } catch {
      // As above.
    }
  }
}

function tabStorage(): Storage | null {
  try {
    return sessionStorage;
  } catch {
    return null;
  }
}
