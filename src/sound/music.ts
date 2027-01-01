import { MUSIC } from './clips';

/** Seconds in which the first piece rises from silence, and in which one piece becomes the next. */
const RISE = 3.5;
const CROSS = 6;
/** After every second piece only the campus is heard for a while, in seconds. */
const REST: [number, number] = [25, 50];
const PIECES_BEFORE_REST = 2;
/** Seconds until another try after a piece that would not play. */
const RETRY = 20;

/** Music lies below steps and birds at the usual setting. The recordings have -20 LUFS, so that is about -29. */
export const musicGain = (volume: number): number => 2.2 * Math.min(1, Math.max(0, volume)) ** 2;

/** One of two players that take turns. The browser streams the file, so minutes of music never fill the memory. */
interface Deck {
  element: HTMLAudioElement;
  gain: GainNode;
}

/** Plays the pieces one after the other, on the audio context of the soundscape. */
export class Music {
  private readonly output: GainNode;
  private readonly decks: Deck[];
  private closed = false;
  private active = 0;
  private piece = -1;
  private played = 0;
  /** The piece that is on gives way to the next one or to a rest already. */
  private leaving = false;
  /** The moment on the clock of the context at which the next piece begins, or null while one is on. */
  private next: number | null = 0;
  private level = 0;
  private duck = 1;
  private resting = true;

  constructor(
    private readonly base: string,
    private readonly context: AudioContext,
    private readonly random: () => number,
    to: AudioNode = context.destination,
  ) {
    this.output = context.createGain();
    this.output.gain.value = 0;
    this.output.connect(to);
    this.decks = [0, 1].map(() => {
      const element = new Audio();
      element.preload = 'none';
      const gain = context.createGain();
      gain.gain.value = 0;
      context.createMediaElementSource(element).connect(gain).connect(this.output);
      return { element, gain };
    });
    this.touch();
  }

  /** Called from a tap. Safari lets an element play later on only if it was touched during one. */
  touch(): void {
    this.decks.forEach(({ element }, i) => {
      if (!element.src) element.load();
      // Refused before, when nobody had tapped yet.
      else if (i === this.active && element.paused && !element.ended && this.next === null && !this.resting) this.start(element);
    });
  }

  /** `volume` from 0 to 1. At 0 the music stops where it is. */
  setVolume(volume: number): void {
    this.level = musicGain(volume);
    this.turn(0.15);
  }

  /** Stops with the tab, and goes on at the same place. */
  rest(resting: boolean): void {
    if (resting === this.resting) return;
    this.resting = resting;
    for (const [i, { element }] of this.decks.entries()) {
      if (resting) element.pause();
      // The other deck may be fading out still. Its rest is not missed.
      else if (i === this.active && this.next === null) this.start(element);
    }
  }

  /** Called while the walk or the tour goes on. `duck`: how much room other voices leave, from 0 to 1. */
  update(duck: number): void {
    if (this.resting) return;
    if (Math.abs(duck - this.duck) > 0.01) {
      this.duck = duck;
      this.turn(0.9);
    }
    const now = this.context.currentTime;
    if (this.next !== null) {
      if (now >= this.next) this.begin(now);
      return;
    }
    const { element } = this.decks[this.active];
    if (element.error) return this.fail(element);
    const left = element.duration - element.currentTime; // NaN until the length is known
    if (!element.ended && !(left <= CROSS)) return;
    if (this.leaving) return;
    this.leaving = true;
    this.played++;
    fade(this.decks[this.active].gain, 0, now, CROSS);
    const pause = this.played % PIECES_BEFORE_REST === 0 || element.duration < CROSS * 3;
    this.next = pause ? now + CROSS + REST[0] + this.random() * (REST[1] - REST[0]) : now;
  }

  dispose(): void {
    this.closed = true;
    for (const { element } of this.decks) {
      element.pause();
      element.removeAttribute('src');
    }
    this.output.disconnect();
  }

  private begin(now: number): void {
    const first = this.piece < 0;
    // Another visit begins with another piece.
    this.piece = first ? Math.floor(this.random() * MUSIC.length) : (this.piece + 1) % MUSIC.length;
    this.active = 1 - this.active;
    this.next = null;
    this.leaving = false;
    const { element, gain } = this.decks[this.active];
    element.src = `${this.base}sound/${MUSIC[this.piece]}`;
    fade(gain, 1, now, first ? RISE : CROSS, 0);
    this.start(element);
  }

  private start(element: HTMLAudioElement): void {
    void element.play().catch((error: unknown) => {
      // The browser waits for a tap, which calls touch().
      if (!(error instanceof DOMException && error.name === 'NotAllowedError')) this.fail(element);
    });
  }

  /** A piece that is missing or refused is left out. The walk works without it. */
  private fail(element: HTMLAudioElement): void {
    if (this.closed || this.resting || this.next !== null || element !== this.decks[this.active].element) return;
    this.next = this.context.currentTime + RETRY;
  }

  private turn(slow: number): void {
    this.output.gain.setTargetAtTime(this.level * this.duck, this.context.currentTime, slow);
  }
}

/** A change of loudness in a straight line. It begins at the present value unless `from` is given. */
function fade({ gain }: GainNode, to: number, now: number, seconds: number, from = gain.value): void {
  gain.cancelScheduledValues(now);
  gain.setValueAtTime(from, now);
  gain.linearRampToValueAtTime(to, now + seconds);
}

/** How much room the music leaves to a loudspeaker or a stage that far away in metres: a quarter remains beside it, all of it from 45 m on. */
export const besideSpeaker = (metres: number): number => 0.25 + 0.75 * Math.min(1, Math.max(0, (metres - 12) / 33));
