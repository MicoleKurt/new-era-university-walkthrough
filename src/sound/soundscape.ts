import type { CampusData, Vec3 } from '../types';
import { Bank, type Clip } from './bank';
import type { LoopName, ShotName } from './clips';
import { besideSpeaker, Music } from './music';
import { AVENUE, companies, type Company, crowns, type Cue, due, type Footing, Ground, nearestOn, type Programme, programme, type RoomName } from './places';
import { randomFrom } from './random';

interface Point {
  x: number;
  y: number;
  z: number;
}

/** A vehicle on its way, as in world/traffic.ts. `v` is its speed in metres per second. */
export interface Engine extends Point {
  readonly name: string;
  readonly v: number;
}

export interface Listener {
  /** Where the visitor stands, or the camera during the tour. */
  position: Point;
  /** Where the camera looks. Yaw 0 faces +Z. */
  yaw: number;
  /** Speed over the ground in metres per second. */
  speed: number;
  grounded: boolean;
  /** 0 by day, 1 at night. */
  night: number;
  /** The name of the room around the visitor, or null outdoors. */
  inside: string | null;
  /** How far the visitor is through a stride, 0 to 1. The heels land at 0 and at 0.5. Without it, steps follow the speed. */
  stride?: number;
  vehicles?: readonly Engine[];
  /** How strong the wind is around the visitor, 0 to about 1.1, as in world/wind.ts. Without it the leaves have a wind of their own. */
  gust?: number;
  /** Where birds sit on the ground. */
  birds?: Point | null;
  /** Seconds since an event began, or null while nobody can see it. */
  clock?: (event: string) => number | null;
}

interface Room {
  /** How much of the campus outside comes in, and up to which pitch. */
  outside: number;
  cutoff: number;
  /** Seconds until an echo has died away, its brightness, and how much of it is heard. */
  echo: number;
  bright: number;
  wet: number;
  /** Ventilation. */
  air: number;
}

const ROOMS: Record<RoomName, Room> = {
  outside: { outside: 1, cutoff: 20000, echo: 0, bright: 0, wet: 0, air: 0 },
  open: { outside: 0.95, cutoff: 14000, echo: 0.5, bright: 4500, wet: 0.1, air: 0 },
  court: { outside: 0.8, cutoff: 9000, echo: 1.3, bright: 3800, wet: 0.3, air: 0 },
  indoors: { outside: 0.3, cutoff: 1800, echo: 0.8, bright: 4200, wet: 0.24, air: 0.35 },
  gym: { outside: 0.1, cutoff: 900, echo: 2.3, bright: 3200, wet: 0.5, air: 0.5 },
  hall: { outside: 0.012, cutoff: 400, echo: 1.5, bright: 2600, wet: 0.34, air: 0.8 },
};

/** Loudness of each kind of sound at its reference distance. */
const LEVEL = {
  avenue: 0.8, hum: 0.075, leaves: 0.34, night: 0.4, air: 0.3,
  step: 0.42, bird: 0.5, horn: 0.34, ball: 0.9, squeak: 0.28, whistle: 0.3, plate: 0.3, applause: 0.5,
  talk: 0.3, eat: 0.42, cook: 0.34, speaker: 0.62, crowd: 0.26,
  car: 0.34, motorcycle: 0.5, jeepney: 0.62,
};
const LOOP_OF: Record<Company['kind'], LoopName> = { talk: 'talk', eat: 'talk', crowd: 'talk', cook: 'sizzle', speaker: 'speaker' };
/** Metres at which a source has the loudness of LEVEL. Twice as far away it is half as loud. */
const REACH: Record<Company['kind'], number> = { talk: 2.2, eat: 4, crowd: 6, cook: 2.2, speaker: 9 };

/** Ears hear steps of loudness, not of pressure. */
const loudness = (volume: number): number => 2.4 * volume ** 2;

const EAR = 1.6;
const SOUND_SPEED = 343;
const AUDIBLE = 0.012;
const COMPANY_VOICES = 4;
const ENGINE_VOICES = 3;
const PLAN_SECONDS = 0.25;
/** Length of one stride at a walk and at a run, in metres, as in actors/locomotion.ts. */
const strideAt = (speed: number): number => 1.5 + (Math.min(4, Math.max(1.4, speed)) - 1.4) * 0.5;
const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));
const distance = (a: Point, x: number, y: number, z: number): number => Math.hypot(a.x - x, a.y - y, a.z - z);
/** Air and leaves take the high notes away with distance. */
const cutoffAt = (metres: number): number => clamp(20000 * Math.exp(-metres / 70), 700, 20000);

/** A loop that is moved to whatever deserves it most at the moment. */
interface Voice {
  key: string;
  source: AudioBufferSourceNode;
  gain: GainNode;
  filter: BiquadFilterNode;
  panner: PannerNode;
  last: number;
}

interface Wanted {
  key: string;
  loop: LoopName;
  at: Point;
  gain: number;
  reach: number;
  rate: number;
  heard: number;
}

/**
 * Everything the visitor hears. It needs a click or a key before a browser lets it start, and stays silent without complaint when
 * audio is not available. Recordings are fetched when `update` is first called after that.
 */
export class Soundscape {
  private context: AudioContext | null = null;
  private bank: Bank | null = null;
  private volume = 0.6;
  private music: Music | null = null;
  private musicVolume = 0;
  private musicPlan = 0;
  private musicRoom = 1;
  private broken = false;
  /** The visitor has clicked or pressed a key. */
  private touched = false;
  private readonly abort = new AbortController();

  private readonly ground: Ground;
  private readonly companies: Company[];
  private readonly programmes: Programme[];
  private readonly crowns: Vec3[];
  private readonly random = randomFrom(11);

  private master!: GainNode;
  /** Sounds of the campus, which walls keep out. */
  private outdoors!: GainNode;
  private wall!: BiquadFilterNode;
  /** Sounds in the visitor's own room. */
  private near!: GainNode;
  private send!: GainNode;
  private echo: ConvolverNode | null = null;
  private readonly beds = new Map<LoopName, { gain: GainNode; filter: BiquadFilterNode; pan: StereoPannerNode }>();
  private rain: { gain: GainNode; near: GainNode } | null = null;
  private readonly people = new Map<string, Voice>();
  private readonly engines = new Map<string, Voice>();
  private readonly engineKeys = new WeakMap<object, string>();
  private engineCount = 0;

  private room: RoomName | null = null;
  private readonly clocks = new Map<string, number>();
  private readonly ear: Point = { x: 0, y: 0, z: 0 };
  private phase = 0;
  private stride = -1;
  private lastStep = -1;
  private plan = 0;
  private gust = 0.5;
  private gustAim = 0.5;
  private gustLeft = 0;
  private wind: number | undefined;
  private flock: Point | null = null;
  private nextBird = 1;
  private nextHorn = 14;
  private nextPlate = 1;
  private nextSqueak = 2;

  constructor(
    private readonly base: string,
    data: Pick<CampusData, 'map' | 'events' | 'instances' | 'interiors'>,
  ) {
    this.ground = new Ground(data.map, data.interiors);
    this.companies = companies(data.events);
    this.programmes = data.events.map(programme);
    this.crowns = crowns(data.instances);
    const { signal } = this.abort;
    for (const type of ['pointerup', 'click', 'touchend', 'keydown']) window.addEventListener(type, () => this.wake(), { signal, capture: true, passive: true });
    document.addEventListener('visibilitychange', () => this.follow(), { signal });
  }

  /** Loudness of the campus from 0 to 1. At 0 only the music may run. */
  setVolume(volume: number): void {
    this.volume = clamp(volume, 0, 1);
    if (this.touched && !this.context) this.wake();
    if (!this.context) return;
    this.master.gain.setTargetAtTime(loudness(this.volume), this.context.currentTime, 0.05);
    this.follow();
  }

  /** Loudness of the music from 0 to 1. It does not depend on that of the campus. At 0 none is loaded. */
  setMusic(volume: number): void {
    this.musicVolume = clamp(volume, 0, 1);
    if (this.touched) this.wake();
    this.music?.setVolume(this.musicVolume);
    this.follow();
  }

  /** Makes a single sound, such as a ball that is hit. Unknown names are silent. */
  event(name: Cue['name'] | 'applause' | 'horn' | 'plate', position: Point): void {
    if (!this.running) return;
    if (name === 'clap' || name === 'applause') this.applaud([position.x, position.y, position.z], 20, false);
    else if (name === 'cheer') this.applaud([position.x, position.y, position.z], 10, true);
    else if (name === 'horn') this.play('horn', position, LEVEL.horn, 12, this.vary(0.08));
    else if (name === 'plate') this.play('plate', position, LEVEL.plate, 1.5, this.vary(0.1));
    else if (name === 'whistle') this.play('whistle', position, LEVEL.whistle, 6, 1);
    else if (name === 'serve' || name === 'dig' || name === 'set' || name === 'bounce') this.play(name, position, LEVEL.ball * (name === 'set' ? 0.4 : 1), 5.5, this.vary(0.06));
  }

  /** How hard it rains, 0 to 1. The sound is made here: a hiss of many small drops and the patter of large ones. */
  setRain(share: number): void {
    const c = this.context;
    if (!c || !this.running) return;
    if (!this.rain) {
      if (share < 0.02) return;
      const gain = c.createGain();
      const near = c.createGain();
      gain.gain.value = near.gain.value = 0;
      for (const [seconds, drops, to] of [[7.3, 0, gain], [5.9, 1, near]] as const) {
        const source = c.createBufferSource();
        source.buffer = shower(c, seconds, drops, this.random);
        source.loop = true;
        source.connect(to);
        source.start();
      }
      gain.connect(this.outdoors);
      near.connect(this.outdoors);
      this.rain = { gain, near };
    }
    this.rain.gain.gain.setTargetAtTime(0.55 * share, c.currentTime, 0.4);
    this.rain.near.gain.setTargetAtTime(0.8 * share, c.currentTime, 0.4);
  }

  /** Rolls in as long after the flash as sound needs for the way, duller from further away. */
  thunder(metres: number): void {
    const c = this.context;
    if (!c || !this.running) return;
    const source = c.createBufferSource();
    source.buffer = rumble(c, this.random);
    const dull = c.createBiquadFilter();
    dull.type = 'lowpass';
    dull.frequency.value = clamp(900 - metres * 0.35, 160, 900);
    const gain = c.createGain();
    gain.gain.value = clamp(1.5 - metres / 1800, 0.45, 1.3);
    source.connect(dull).connect(gain).connect(this.outdoors);
    source.start(c.currentTime + metres / SOUND_SPEED);
  }

  update(dt: number, listener: Listener): void {
    this.accompany(dt, listener);
    if (!this.running || !this.bank) return;
    void this.bank.load();
    try {
      this.hear(dt, listener);
    } catch (error) {
      // A walk without sound is better than no walk.
      this.broken = true;
      console.warn('The sound has stopped.', error);
      void this.context?.suspend().catch(() => undefined);
    }
  }

  dispose(): void {
    this.abort.abort();
    this.bank?.dispose();
    this.music?.dispose();
    this.music = null;
    for (const voice of [...this.people.values(), ...this.engines.values()]) voice.source.stop();
    this.people.clear();
    this.engines.clear();
    void this.context?.close().catch(() => undefined);
    this.context = null;
    this.broken = true;
  }

  private get running(): boolean {
    return !this.broken && this.volume > 0 && this.context?.state === 'running';
  }

  /** Called from a click or a key, the only moment at which browsers allow sound to begin. */
  private wake(): void {
    this.touched = true;
    if (this.broken || (this.volume === 0 && this.musicVolume === 0)) return;
    if (!this.context) {
      try {
        const context = new AudioContext({ latencyHint: 'interactive' });
        this.build(context);
        this.context = context;
        this.bank = new Bank(this.base, context);
      } catch {
        this.broken = true;
        return;
      }
    }
    if (!this.music && this.musicVolume > 0) {
      try {
        this.music = new Music(this.base, this.context, Math.random);
        this.music.setVolume(this.musicVolume);
      } catch {
        this.musicVolume = 0; // The campus is heard all the same.
      }
    }
    this.follow();
  }

  /** The music starts with the walk or the tour, and steps back for loudspeakers and in University Hall. */
  private accompany(dt: number, { position: { x, y, z }, inside }: Listener): void {
    if (!this.music || this.broken || this.context?.state !== 'running') return;
    this.musicPlan -= dt;
    if (this.musicPlan <= 0) {
      this.musicPlan = PLAN_SECONDS;
      const speakers = this.volume > 0 ? this.companies.filter((c) => c.kind === 'speaker') : [];
      const closest = Math.min(Infinity, ...speakers.map(({ at }) => distance({ x, y: y + EAR, z }, ...at)));
      this.musicRoom = this.ground.room(x, y, z, inside) === 'hall' ? besideSpeaker(0) : besideSpeaker(closest);
    }
    this.music.update(this.musicRoom);
  }

  /** Runs while it can be heard, and rests in a hidden tab. */
  private follow(): void {
    const { context } = this;
    if (!context || this.broken || context.state === 'closed') return;
    const wanted = !document.hidden && (this.volume > 0 || this.musicVolume > 0);
    this.music?.rest(document.hidden || this.musicVolume === 0);
    if (wanted && context.state !== 'running') void context.resume().catch(() => undefined);
    if (!wanted && context.state === 'running') void context.suspend().catch(() => undefined);
  }

  private build(c: AudioContext): void {
    this.master = c.createGain();
    this.master.gain.value = loudness(this.volume);
    // Catches the moments when many things happen at once.
    const limit = c.createDynamicsCompressor();
    limit.threshold.value = -12;
    limit.ratio.value = 6;
    limit.attack.value = 0.004;
    limit.release.value = 0.2;
    this.master.connect(limit).connect(c.destination);
    this.outdoors = c.createGain();
    this.wall = c.createBiquadFilter();
    this.wall.type = 'lowpass';
    this.outdoors.connect(this.wall).connect(this.master);
    this.near = c.createGain();
    this.near.connect(this.master);
    this.send = c.createGain();
    this.send.gain.value = 0;
    this.near.connect(this.send);
  }

  private hear(dt: number, listener: Listener): void {
    const { position, yaw, night } = listener;
    this.place(position, yaw);
    this.enter(this.ground.room(position.x, position.y, position.z, listener.inside));
    this.walk(dt, listener);
    this.follows(listener.clock ?? null, dt);
    this.drive(dt, listener.vehicles ?? []);
    this.wind = listener.gust;
    this.flock = listener.birds ?? null;
    this.chirp(dt, night);
    this.court(dt);
    this.plan -= dt;
    if (this.plan > 0) return;
    this.plan = PLAN_SECONDS;
    this.air(yaw, night);
    this.company();
  }

  private place({ x, y, z }: Point, yaw: number): void {
    const { listener, currentTime } = this.context as AudioContext;
    Object.assign(this.ear, { x, y: y + EAR, z });
    const [fx, fz] = [Math.sin(yaw), Math.cos(yaw)];
    if (!listener.positionX) {
      // Older versions of Safari and Firefox.
      listener.setPosition(x, y + EAR, z);
      listener.setOrientation(fx, 0, fz, 0, 1, 0);
      return;
    }
    const at = currentTime + 0.02;
    listener.positionX.setValueAtTime(x, at);
    listener.positionY.setValueAtTime(y + EAR, at);
    listener.positionZ.setValueAtTime(z, at);
    listener.forwardX.setValueAtTime(fx, at);
    listener.forwardZ.setValueAtTime(fz, at);
    listener.forwardY.setValueAtTime(0, at);
  }

  /** Walls, echo and ventilation of the place the visitor is in. */
  private enter(name: RoomName): void {
    if (name === this.room) return;
    const first = this.room === null;
    this.room = name;
    const c = this.context as AudioContext;
    const room = ROOMS[name];
    const slow = first ? 0.01 : 0.25;
    this.outdoors.gain.setTargetAtTime(room.outside, c.currentTime, slow);
    this.wall.frequency.setTargetAtTime(Math.min(room.cutoff, c.sampleRate / 2), c.currentTime, slow);
    this.send.gain.setTargetAtTime(room.wet, c.currentTime, slow);
    this.echo?.disconnect();
    if (this.echo) this.send.disconnect();
    this.echo = null;
    if (room.wet === 0) return;
    const echo = c.createConvolver();
    echo.buffer = echoes(c, room.echo, room.bright, this.random);
    this.send.connect(echo).connect(this.master);
    this.echo = echo;
  }

  /* Steps ------------------------------------------------------------------ */

  private walk(dt: number, { position, speed, grounded, stride }: Listener): void {
    if (!grounded || speed < 0.35) {
      this.stride = stride ?? -1;
      this.lastStep = -1;
      return;
    }
    if (stride === undefined) {
      this.phase = (this.phase + (speed * dt) / strideAt(speed)) % 1;
      stride = this.phase;
    }
    // Half a stride is one step. A heel lands whenever a new half begins.
    const half = Math.floor(stride * 2) % 2;
    const landed = this.lastStep >= 0 ? half !== this.lastStep : this.stride >= 0 && half !== Math.floor(this.stride * 2) % 2;
    this.lastStep = half;
    this.stride = stride;
    if (!landed) return;
    const footing: Footing = this.ground.footing(position.x, position.z, this.room ?? 'outside');
    // From a stroll to a run, feet land harder.
    const force = clamp(0.42 + (speed - 0.6) * 0.2, 0.3, 1.1);
    const side = half === 0 ? 0.12 : -0.12;
    this.play(footing, null, LEVEL.step * (footing === 'grass' ? 0.5 : 1) * force * (0.82 + this.random() * 0.3), 1, this.vary(0.05) * (speed > 2.5 ? 1.06 : 1), side);
  }

  /* Events ----------------------------------------------------------------- */

  private follows(clock: Listener['clock'] | null, dt: number): void {
    for (const p of this.programmes) {
      if (p.cues.length === 0) continue;
      const before = this.clocks.get(p.id);
      const now = clock ? clock(p.id) : ((before ?? 0) + dt) % p.period;
      if (now === null) {
        this.clocks.delete(p.id);
        continue;
      }
      this.clocks.set(p.id, now);
      if (before === undefined) continue;
      for (const cue of due(p, before, now)) {
        const [x, y, z] = cue.at;
        if (cue.name === 'clap' || cue.name === 'cheer') this.applaud(cue.at, cue.size, cue.name === 'cheer');
        else this.event(cue.name, { x, y, z });
      }
    }
  }

  /** `size` people clap. One recording covers all of them. */
  private applaud([x, y, z]: Vec3, size: number, cheer: boolean): void {
    this.play(cheer ? 'cheer' : 'applause', { x, y, z }, LEVEL.applause * clamp(Math.sqrt(size / 40), 0.3, 1.4), 7, this.vary(0.05));
  }

  /** Shoes squeak while a game goes on. */
  private court(dt: number): void {
    this.nextSqueak -= dt;
    if (this.nextSqueak > 0) return;
    this.nextSqueak = 0.5 + this.random() * 2.2;
    for (const { id, cues } of this.programmes) {
      const hits = cues.filter((c) => c.name === 'dig' || c.name === 'set');
      const now = this.clocks.get(id);
      if (hits.length === 0 || now === undefined || now > hits[hits.length - 1].time + 1) continue;
      const [x, y, z] = hits[Math.floor(this.random() * hits.length)].at;
      this.play('squeak', { x: x + this.random() * 4 - 2, y: y - 1, z: z + this.random() * 4 - 2 }, LEVEL.squeak, 4, this.vary(0.12));
    }
  }

  /* Birds, wind, street ---------------------------------------------------- */

  private chirp(dt: number, night: number): void {
    this.nextBird -= dt;
    if (this.nextBird <= 0) {
      this.nextBird = 0.5 + this.random() ** 2 * 5;
      const { flock } = this;
      if (flock && distance(this.ear, flock.x, flock.y, flock.z) < 30 && this.random() < 0.5) {
        this.play('sparrow', flock, LEVEL.bird * (0.35 + this.random() * 0.4), 4, this.vary(0.06));
        return;
      }
      const near = night < 0.4 && this.room !== 'hall' ? this.crowns.filter(([x, , z]) => { const d = Math.hypot(x - this.ear.x, z - this.ear.z); return d > 5 && d < 50; }) : [];
      if (near.length > 0) {
        const [x, y, z] = near[Math.floor(this.random() * near.length)];
        const which = this.random();
        const name: ShotName = which < 0.68 ? 'sparrow' : which < 0.88 ? 'bulbul' : 'dove';
        // Few trees, few birds.
        if (this.random() < 0.35 + near.length / 25) this.play(name, { x, y, z }, LEVEL.bird * (name === 'sparrow' ? 1 : 0.55) * (0.6 + this.random() * 0.5), 6, this.vary(0.05));
      }
    }
    this.nextHorn -= dt;
    if (this.nextHorn > 0) return;
    this.nextHorn = (18 + this.random() * 40) * (1 + night);
    const [x, z] = nearestOn(AVENUE, this.ear.x + this.random() * 160 - 80, 190);
    this.play('horn', { x, y: 3, z }, LEVEL.horn * (0.6 + this.random() * 0.4), 12, this.vary(0.09));
  }

  /** The beds: street, leaves, crickets, ventilation. */
  private air(yaw: number, night: number): void {
    const { ear } = this;
    this.gustLeft -= PLAN_SECONDS;
    if (this.gustLeft <= 0) {
      this.gustLeft = 2 + this.random() * 5;
      this.gustAim = 0.25 + this.random() ** 1.6;
    }
    // A crown goes on rustling for a moment after the gust has passed.
    if (this.wind === undefined) this.gust += (this.gustAim - this.gust) * 0.12;
    else this.gust += (0.12 + 1.15 * this.wind ** 1.4 - this.gust) * (this.wind > this.gust ? 0.5 : 0.22);
    const [ax, az] = nearestOn(AVENUE, ear.x, ear.z);
    const far = Math.hypot(ax - ear.x, az - ear.z);
    // To the right of a view along +Z lies -X.
    const right = far < 1 ? 0 : (-(ax - ear.x) * Math.cos(yaw) + (az - ear.z) * Math.sin(yaw)) / far;
    this.bed('avenue', (LEVEL.avenue / (1 + far / 11) + LEVEL.hum) * (1 - 0.45 * night), clamp(9000 * Math.exp(-far / 60), 480, 9000), right * clamp(far / 40, 0, 1) * 0.7);
    const trees = this.crowns.reduce((n, [x, , z]) => n + Math.max(0, 1 - Math.hypot(x - ear.x, z - ear.z) / 26), 0);
    this.bed('leaves', LEVEL.leaves * this.gust * clamp(0.12 + trees / 7, 0, 1), 12000, 0);
    this.bed('night', LEVEL.night * clamp(night * 1.2 - 0.2, 0, 1) * clamp(0.5 + trees / 10, 0, 1), 12000, 0);
    this.bed('air', LEVEL.air * ROOMS[this.room ?? 'outside'].air, 6000, 0, true);
  }

  private bed(name: LoopName, level: number, cutoff: number, pan: number, indoors = false): void {
    const c = this.context as AudioContext;
    let bed = this.beds.get(name);
    if (!bed) {
      const clip = this.bank?.loop(name);
      if (!clip || level < 0.002) return;
      bed = { gain: c.createGain(), filter: c.createBiquadFilter(), pan: c.createStereoPanner() };
      bed.gain.gain.value = 0;
      bed.filter.type = 'lowpass';
      bed.filter.frequency.value = cutoff;
      this.turn(clip, 1, this.random()).connect(bed.filter).connect(bed.pan).connect(bed.gain).connect(indoors ? this.master : this.outdoors);
      this.beds.set(name, bed);
    }
    bed.gain.gain.setTargetAtTime(level, c.currentTime, 0.6);
    bed.filter.frequency.setTargetAtTime(cutoff, c.currentTime, 0.5);
    bed.pan.pan.setTargetAtTime(pan, c.currentTime, 0.15);
  }

  /* People and vehicles ---------------------------------------------------- */

  /** Gives the few voices to those who are heard best. */
  private company(): void {
    const { ear } = this;
    const wanted = this.companies.map(({ kind, at: [x, y, z], size }, i): Wanted => {
      const gain = LEVEL[kind] * clamp(Math.sqrt(size / (kind === 'talk' ? 3 : 12)), 0.6, 1.5);
      const reach = REACH[kind];
      return { key: String(i), loop: LOOP_OF[kind], at: { x, y, z }, gain, reach, rate: 0.94 + ((i * 0.37) % 1) * 0.12, heard: (gain * reach) / Math.max(reach, distance(ear, x, y, z)) };
    });
    this.share(this.people, wanted, COMPANY_VOICES);
    this.nextPlate -= PLAN_SECONDS;
    if (this.nextPlate > 0) return;
    this.nextPlate = 0.4 + this.random() * 2.4;
    const tables = this.companies.filter(({ kind, at: [x, y, z] }) => kind === 'eat' && distance(ear, x, y, z) < 30);
    if (tables.length === 0) return;
    const [x, y, z] = tables[Math.floor(this.random() * tables.length)].at;
    this.event('plate', { x: x + this.random() * 5 - 2.5, y: y - 0.7, z: z + this.random() * 5 - 2.5 });
  }

  private drive(dt: number, vehicles: readonly Engine[]): void {
    if (vehicles.length === 0 && this.engines.size === 0) return;
    const { ear } = this;
    const wanted: Wanted[] = [];
    for (const vehicle of vehicles) {
      const { x, y, z, v, name } = vehicle;
      const d = distance(ear, x, y, z);
      if (d > 110) continue;
      let key = this.engineKeys.get(vehicle);
      if (!key) this.engineKeys.set(vehicle, (key = String(this.engineCount++)));
      const loop: LoopName = name === 'motorcycle' || name === 'tricycle' ? 'motorcycle' : name === 'jeepney' || name === 'truck' ? 'jeepney' : 'car';
      const pace = clamp(v / 9, 0, 1.3);
      // Tyres are silent at rest. An engine keeps turning over.
      const gain = LEVEL[loop] * (loop === 'car' ? 0.06 + 0.94 * pace : 0.35 + 0.65 * pace);
      const rate = (loop === 'car' ? 0.8 + 0.25 * pace : 0.62 + 0.45 * pace) * (name === 'tricycle' ? 0.85 : 1);
      wanted.push({ key, loop, at: { x, y: y + 0.6, z }, gain, reach: 4, rate, heard: (gain * 4) / Math.max(4, d) });
    }
    this.share(this.engines, wanted, ENGINE_VOICES, dt);
  }

  /** Starts, moves and ends loops so that the loudest of `wanted` are heard. With `dt`, moving sources change their pitch. */
  private share(voices: Map<string, Voice>, wanted: Wanted[], limit: number, dt = 0): void {
    const c = this.context as AudioContext;
    // Whoever is heard already stays on unless somebody else is clearly louder.
    const chosen = wanted.filter((w) => w.heard > AUDIBLE).sort((a, b) => b.heard * (voices.has(b.key) ? 1.4 : 1) - a.heard * (voices.has(a.key) ? 1.4 : 1)).slice(0, limit);
    for (const [key, voice] of voices) {
      if (chosen.some((w) => w.key === key)) continue;
      voices.delete(key);
      voice.gain.gain.setTargetAtTime(0, c.currentTime, 0.15);
      voice.source.stop(c.currentTime + 0.9);
    }
    for (const { key, loop, at, gain, reach, rate } of chosen) {
      let voice = voices.get(key);
      const d = distance(this.ear, at.x, at.y, at.z);
      if (!voice) {
        const clip = this.bank?.loop(loop);
        if (!clip) continue;
        const source = this.turn(clip, rate, this.random());
        voice = { key, source, gain: c.createGain(), filter: c.createBiquadFilter(), panner: this.panner(at, reach), last: d };
        voice.gain.gain.value = 0;
        voice.filter.type = 'lowpass';
        voice.filter.frequency.value = cutoffAt(d);
        source.connect(voice.filter).connect(voice.gain).connect(voice.panner).connect(this.bus(at));
        const { filter, gain: volume, panner } = voice;
        source.onended = () => [source, filter, volume, panner].forEach((node) => node.disconnect());
        voices.set(key, voice);
      }
      voice.gain.gain.setTargetAtTime(gain, c.currentTime, 0.25);
      voice.filter.frequency.setTargetAtTime(cutoffAt(d), c.currentTime, 0.1);
      if (dt > 0) {
        move(voice.panner, at, c.currentTime);
        const closing = clamp((voice.last - d) / dt, -25, 25);
        voice.source.playbackRate.setTargetAtTime(rate * (SOUND_SPEED / (SOUND_SPEED - closing)), c.currentTime, 0.08);
      }
      voice.last = d;
    }
  }

  /* Playing ---------------------------------------------------------------- */

  /** Plays one of the variants of a short sound, at a place or, without one, at the visitor's own feet. */
  private play(name: ShotName, at: Point | null, gain: number, reach: number, rate: number, side = 0): void {
    const c = this.context as AudioContext;
    const variants = this.bank?.shot(name) ?? [];
    if (variants.length === 0) return;
    const d = at ? distance(this.ear, at.x, at.y, at.z) : 0;
    if ((gain * reach) / Math.max(reach, d) < AUDIBLE * 0.5) return;
    const { buffer, start, length } = variants[this.pick(name, variants.length)];
    const source = c.createBufferSource();
    source.buffer = buffer;
    source.playbackRate.value = rate;
    const volume = c.createGain();
    volume.gain.value = gain;
    const nodes: AudioNode[] = [source, volume];
    if (at) {
      const filter = c.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.value = cutoffAt(d);
      const panner = this.panner(at, reach);
      source.connect(filter).connect(volume).connect(panner).connect(this.bus(at));
      nodes.push(filter, panner);
    } else {
      const pan = c.createStereoPanner();
      pan.pan.value = side;
      source.connect(volume).connect(pan).connect(this.near);
      nodes.push(pan);
    }
    source.onended = () => nodes.forEach((node) => node.disconnect());
    // Sound needs time to arrive. A clap from the far side of a field is seen first.
    source.start(c.currentTime + d / SOUND_SPEED, start, length);
  }

  private readonly recent = new Map<ShotName, number>();
  /** Never the same variant twice in a row. */
  private pick(name: ShotName, n: number): number {
    const last = this.recent.get(name);
    let i = Math.floor(this.random() * n);
    if (n > 1 && i === last) i = (i + 1) % n;
    this.recent.set(name, i);
    return i;
  }

  private turn({ buffer, start, length }: Clip, rate: number, from: number): AudioBufferSourceNode {
    const source = (this.context as AudioContext).createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.loopStart = start;
    source.loopEnd = start + length;
    source.playbackRate.value = rate;
    source.start(0, start + from * length);
    return source;
  }

  private panner(at: Point, reach: number): PannerNode {
    const panner = (this.context as AudioContext).createPanner();
    panner.panningModel = 'equalpower'; // The other model costs phones too much.
    panner.distanceModel = 'inverse';
    panner.refDistance = reach;
    panner.rolloffFactor = 1;
    move(panner, at);
    return panner;
  }

  /** Sounds in the visitor's own room get its echo. All others come through its walls. */
  private bus({ x, y, z }: Point): GainNode {
    const { room, ear } = this;
    if (room === 'outside' || room === null) return this.outdoors;
    return this.ground.room(x, y, z) === room && distance(ear, x, y, z) < 70 ? this.near : this.outdoors;
  }

  private vary(by: number): number {
    return 1 + (this.random() * 2 - 1) * by;
  }
}

function move(panner: PannerNode, { x, y, z }: Point, now?: number): void {
  if (!panner.positionX) panner.setPosition(x, y, z);
  else if (now === undefined) {
    panner.positionX.value = x;
    panner.positionY.value = y;
    panner.positionZ.value = z;
  } else {
    panner.positionX.setTargetAtTime(x, now, 0.03);
    panner.positionY.setTargetAtTime(y, now, 0.03);
    panner.positionZ.setTargetAtTime(z, now, 0.03);
  }
}

/** Rain without a seam at the end of the loop. `drops`: 0 a far hiss, 1 single drops close by. */
function shower(c: AudioContext, seconds: number, drops: number, random: () => number): AudioBuffer {
  const n = Math.floor(seconds * c.sampleRate);
  const buffer = c.createBuffer(2, n, c.sampleRate);
  for (let side = 0; side < 2; side++) {
    const out = buffer.getChannelData(side);
    if (drops === 0) {
      // Noise that loses strength slowly towards the high notes, as a million drops together do.
      let [a, b, d] = [0, 0, 0];
      const fade = Math.floor(c.sampleRate * 0.4);
      const at = new Float32Array(n + fade);
      for (let i = 0; i < n + fade; i++) {
        const white = random() * 2 - 1;
        a = 0.997 * a + white * 0.03;
        b = 0.96 * b + white * 0.11;
        d = 0.6 * d + white * 0.3;
        at[i] = (a + b + d) * 0.16;
      }
      for (let i = 0; i < n; i++) out[i] = i < fade ? at[i] * Math.sqrt(i / fade) + at[n + i] * Math.sqrt(1 - i / fade) : at[i];
      continue;
    }
    for (let k = 0; k < seconds * 170; k++) {
      const start = Math.floor(random() * n);
      const pitch = 900 + random() ** 2 * 4200;
      const size = 0.012 + random() ** 4 * 0.13;
      const length = Math.floor(c.sampleRate * (0.004 + random() * 0.012));
      for (let i = 0; i < length * 5; i++) out[(start + i) % n] += size * Math.exp(-i / length) * Math.sin((i / c.sampleRate) * pitch * 2 * Math.PI * (1 + (i / length) * 0.06));
    }
  }
  return buffer;
}

/** A crack that breaks up into a long roll. */
function rumble(c: AudioContext, random: () => number): AudioBuffer {
  const seconds = 6.5;
  const n = Math.floor(seconds * c.sampleRate);
  const buffer = c.createBuffer(1, n, c.sampleRate);
  const out = buffer.getChannelData(0);
  const claps = Array.from({ length: 9 }, (_, i) => ({ at: i === 0 ? 0 : random() * 3.6, size: i === 0 ? 1 : 0.25 + random() * 0.6, long: 0.25 + random() * 0.9 }));
  let low = 0;
  for (let i = 0; i < n; i++) {
    const t = i / c.sampleRate;
    low = 0.985 * low + (random() * 2 - 1) * 0.075;
    let strength = 0;
    for (const { at, size, long } of claps) if (t > at) strength += size * Math.exp(-(t - at) / long) * Math.min(1, (t - at) * 60);
    out[i] = low * strength * Math.min(1, (seconds - t) * 2);
  }
  return buffer;
}

/** The echo of a room: noise that dies away, high notes first, after a few early reflections from the walls. */
export function echoes(context: BaseAudioContext, seconds: number, bright: number, random: () => number): AudioBuffer {
  const rate = context.sampleRate;
  const n = Math.max(1, Math.floor(rate * seconds));
  const buffer = context.createBuffer(2, n, rate);
  const gap = Math.min(0.03, seconds * 0.012);
  for (let channel = 0; channel < 2; channel++) {
    const data = buffer.getChannelData(channel);
    let low = 0;
    for (let i = Math.floor(gap * rate); i < n; i++) {
      const t = i / n;
      // The filter closes while the echo fades.
      const k = 1 - Math.exp((-2 * Math.PI * bright * (1 - 0.7 * t)) / rate);
      low += (random() * 2 - 1 - low) * k;
      data[i] = low * Math.exp(-6.9 * t);
    }
    for (let r = 0; r < 6; r++) data[Math.floor((gap * (0.6 + r * 0.8) + random() * 0.006) * rate) % n] += (r % 2 ? -0.5 : 0.5) * 0.75 ** r;
  }
  return buffer;
}
