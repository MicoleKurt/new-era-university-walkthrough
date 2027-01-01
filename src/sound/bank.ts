import { LOOPS, type LoopName, SHOTS, type ShotName } from './clips';

/** Every file with short sounds starts with a click at this moment, in seconds. It shows how far the decoder has moved the sound. */
const CLICK = 0.05;

export interface Clip {
  buffer: AudioBuffer;
  start: number;
  length: number;
}

/** Fetches the recordings one after the other and cuts them into clips. A file that is missing leaves its sounds out. */
export class Bank {
  private readonly loops = new Map<LoopName, Clip>();
  private readonly shots = new Map<ShotName, Clip[]>();
  private readonly abort = new AbortController();
  private started = false;

  constructor(
    private readonly base: string,
    private readonly context: BaseAudioContext,
  ) {}

  loop(name: LoopName): Clip | null {
    return this.loops.get(name) ?? null;
  }

  /** The variants of a short sound. */
  shot(name: ShotName): Clip[] {
    return this.shots.get(name) ?? [];
  }

  async load(): Promise<void> {
    if (this.started) return;
    this.started = true;
    // Steps come first, because the visitor hears them at once.
    const files = [...new Set([...Object.values(SHOTS).map((s) => s.file), ...Object.values(LOOPS).map((l) => l.file)])];
    for (const file of files) {
      try {
        const response = await fetch(`${this.base}sound/${file}`, { signal: this.abort.signal });
        if (!response.ok || response.headers.get('content-type')?.includes('text/html')) continue;
        this.cut(file, await this.context.decodeAudioData(await response.arrayBuffer()));
      } catch {
        if (this.abort.signal.aborted) return;
        // The walk works without this sound.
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
      if (loop.file === file) this.loops.set(name as LoopName, { buffer, start: loop.start, length: loop.length });
    }
    const shift = clickShift(buffer);
    for (const [name, shot] of Object.entries(SHOTS)) {
      if (shot.file === file) this.shots.set(name as ShotName, shot.at.map(([start, length]) => ({ buffer, start: Math.max(0, start + shift), length })));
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
