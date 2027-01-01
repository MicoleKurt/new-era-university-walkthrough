import { LOOPS, type LoopName, SHOTS, type ShotName } from './clips';

/** Every file with short sounds starts with a click at this moment, in seconds. It shows how far the decoder has moved the sound. */
const CLICK = 0.05;

/** What the visitor hears within the first seconds of a walk, in this order. */
const FIRST = ['steps.mp3', 'avenue.mp3', 'leaves.mp3', 'sparrows.mp3', 'near.mp3'];

const RAIN = ['rain.mp3', 'patter.mp3', 'roof.mp3', 'canvas.mp3', 'thunder.mp3'];

export interface Clip {
  buffer: AudioBuffer;
  start: number;
  length: number;
}

/** Fetches the recordings three at a time and cuts them into clips. A file that is missing leaves its sounds out. */
export class Bank {
  private readonly loops = new Map<LoopName, Clip>();
  private readonly shots = new Map<ShotName, Clip[]>();
  private readonly abort = new AbortController();
  private readonly started = new Set<string>();

  /** `context` turns files into sound. One with a low rate saves memory: at 48,000 Hz all of it takes about 55 MB. */
  constructor(
    private readonly base: string,
    private readonly context: Pick<BaseAudioContext, 'decodeAudioData'>,
  ) {}

  loop(name: LoopName): Clip | null {
    return this.loops.get(name) ?? null;
  }

  /** The variants of a short sound. */
  shot(name: ShotName): Clip[] {
    return this.shots.get(name) ?? [];
  }

  /** `first`: what the first seconds of a walk need. `rain`: what is heard only while it rains. */
  async load(what: 'all' | 'first' | 'rain' = 'all'): Promise<void> {
    if (this.started.has(what)) return;
    this.started.add(what);
    if (what === 'all') await this.load('first');
    const all = (): string[] => [...Object.values(SHOTS).map((s) => s.file), ...Object.values(LOOPS).map((l) => l.file)];
    const files = what === 'rain' ? [...RAIN] : what === 'first' ? [...FIRST] : [...new Set(all())].filter((f) => !RAIN.includes(f) && !FIRST.includes(f));
    const next = async (): Promise<void> => {
      for (let file = files.shift(); file && !this.abort.signal.aborted; file = files.shift()) await this.fetch(file);
    };
    // The campus may still be on its way. Three at a time keep the sound from waiting behind it, and the campus from waiting for the sound.
    await Promise.all([next(), next(), next()]);
  }

  private async fetch(file: string): Promise<void> {
    const first = FIRST.includes(file);
    for (let go = 0; go < 2; go++) {
      try {
        const response = await fetch(`${this.base}sound/${file}`, { signal: this.abort.signal, priority: first ? 'high' : 'auto' });
        if (!response.ok || response.headers.get('content-type')?.includes('text/html')) return;
        this.cut(file, await this.context.decodeAudioData(await response.arrayBuffer()));
        return;
      } catch {
        if (this.abort.signal.aborted) return;
        // Once more, for a network that failed for a moment. The walk works without this sound.
      }
    }
  }

  dispose(): void {
    this.abort.abort();
    this.loops.clear();
    this.shots.clear();
  }

  private cut(file: string, buffer: AudioBuffer): void {
    for (const [name, loop] of Object.entries(LOOPS)) {
      // Loops continue a little beyond both ends, so a small shift of the decoder does no harm.
      if (loop.file !== file) continue;
      closeLoop(buffer, loop.start, loop.length);
      this.loops.set(name as LoopName, { buffer, start: loop.start, length: loop.length });
    }
    const shift = clickShift(buffer);
    for (const [name, shot] of Object.entries(SHOTS)) {
      if (shot.file === file) this.shots.set(name as ShotName, shot.at.map(([start, length]) => ({ buffer, start: Math.max(0, start + shift), length })));
    }
  }
}

/** Blends the end of a loop into what comes before its beginning, so that going round makes no click. Compression leaves a small jump there. */
export function closeLoop(buffer: Pick<AudioBuffer, 'getChannelData' | 'sampleRate' | 'length' | 'numberOfChannels'>, start: number, length: number): void {
  const from = Math.round(start * buffer.sampleRate);
  const to = Math.round((start + length) * buffer.sampleRate);
  const n = Math.min(from, Math.round(0.02 * buffer.sampleRate));
  if (to > buffer.length) return;
  for (let channel = 0; channel < buffer.numberOfChannels; channel++) {
    const data = buffer.getChannelData(channel);
    for (let i = 1; i <= n; i++) {
      const share = 1 - (i - 1) / n;
      data[to - i] = data[to - i] * (1 - share) + data[from - i] * share;
    }
  }
}

/** By how many seconds a decoder has moved the sound: some keep the silence that MP3 adds in front. */
export function clickShift(buffer: Pick<AudioBuffer, 'getChannelData' | 'sampleRate' | 'length'>): number {
  const data = buffer.getChannelData(0);
  const end = Math.min(buffer.length, Math.round(0.14 * buffer.sampleRate));
  let peak = 0;
  for (let i = 0; i < end; i++) peak = Math.max(peak, Math.abs(data[i]));
  if (peak < 0.05) return 0;
  for (let i = 0; i < end; i++) if (Math.abs(data[i]) > peak * 0.5) return i / buffer.sampleRate - CLICK;
  return 0;
}
