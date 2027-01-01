import type { CampusData, Vec3 } from '../types';
import { Bank, type Clip } from './bank';
import type { LoopName, ShotName } from './clips';
import { Life, type Passer, TENTS } from './life';
import { besideSpeaker, Music } from './music';
import { AVENUE, companies, type Company, crowns, type Cue, due, type Footing, Ground, nearestOn, type Programme, programme, type RoomName } from './places';
import { randomFrom } from './random';
import { Session } from './session';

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
  /** How wet the ground is, 0 to 1. */
  wet?: number;
  /** What keeps the rain off, while it rains outdoors. */
  cover?: 'umbrella' | 'tent' | null;
  /** Students who walk about. */
  walkers?: readonly Passer[];
  /** Where a bird has just taken off. */
  takeOff?: Point | null;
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

/** How loud rain is on what is overhead: sheet metal over the courts and yards, several floors of concrete elsewhere. */
const ROOF: Record<RoomName, number> = { outside: 0, open: 0.35, court: 0.42, indoors: 0.1, gym: 0.34, hall: 0, library: 0.1 };

const ROOMS: Record<RoomName, Room> = {
  outside: { outside: 1, cutoff: 20000, echo: 0, bright: 0, wet: 0, air: 0 },
  open: { outside: 0.95, cutoff: 14000, echo: 0.5, bright: 4500, wet: 0.1, air: 0 },
  court: { outside: 0.8, cutoff: 9000, echo: 1.3, bright: 3800, wet: 0.3, air: 0 },
  indoors: { outside: 0.3, cutoff: 1800, echo: 0.8, bright: 4200, wet: 0.24, air: 0.35 },
  gym: { outside: 0.1, cutoff: 900, echo: 2.3, bright: 3200, wet: 0.5, air: 0.5 },
  hall: { outside: 0.012, cutoff: 400, echo: 1.5, bright: 2600, wet: 0.34, air: 0.8 },
  // Shelves and books swallow most of the echo.
  library: { outside: 0.1, cutoff: 1100, echo: 0.7, bright: 2400, wet: 0.16, air: 0.22 },
};

/** Loudness of each kind of sound at its reference distance. */
const LEVEL = {
  avenue: 0.64, hum: 0.075, leaves: 0.34, night: 0.4, air: 0.3,
  step: 0.42, bird: 0.5, horn: 0.34, ball: 0.9, squeak: 0.28, whistle: 0.3, plate: 0.3, applause: 0.5,
  talk: 0.3, eat: 0.42, cook: 0.34, speaker: 0.62, crowd: 0.26,
  car: 0.3, motorcycle: 0.42, jeepney: 0.54,
  near: 0.3, unit: 0.2, cloth: 0.3, canvas: 0.4, rain: 0.2, patter: 0.2,
};
const LOOP_OF: Record<Company['kind'], LoopName> = { talk: 'talk', eat: 'talk', crowd: 'talk', cook: 'sizzle', speaker: 'speaker' };
/** Metres at which a source has the loudness of LEVEL. Twice as far away it is half as loud. */
const REACH: Record<Company['kind'], number> = { talk: 2.2, eat: 4, crowd: 6, cook: 2.2, speaker: 9 };

/**
 * Ears hear steps of loudness, not of pressure. At the usual setting of 0.6 a walk through the campus has about -20 LUFS and its lively
 * places about -16, as loud as a film on the same phone.
 */
const loudness = (volume: number): number => 5.8 * volume ** 2;

const EAR = 1.6;
const SOUND_SPEED = 343;
const AUDIBLE = 0.012;
const COMPANY_VOICES = 6;
/** Short sounds at once, besides the visitor's own steps. */
const SHOT_VOICES = 20;
/** Seconds without sound that was asked for, before the page says so. */
const PATIENCE = 0.8;
const STUCK = 2;
const DRIVE_SECONDS = 1 / 20;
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
  private hushed = false;
  private readonly session = new Session();
  /** Seconds for which the sound should run and does not, and for which its clock has stood still although it says that it runs. */
  private silent = 0;
  private frozen = 0;
  private lastTime = -1;
  private revived = false;
  private limiter!: DynamicsCompressorNode;
  private shots = 0;
  private readonly life: Life;
  private readonly scene: Parameters<Life['update']>[1] = { ear: { x: 0, y: 0, z: 0 }, room: 'outside', night: 0, gust: 0, rain: 0, wet: 0, walkers: [], takeOff: null };
  private raining = 0;
  private wantedEngines: Wanted[] = [];
  private driven = DRIVE_SECONDS;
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
  private readonly beds = new Map<LoopName, { source: AudioBufferSourceNode; gain: GainNode; filter: BiquadFilterNode; pan: StereoPannerNode }>();
  private readonly echoes = new Map<RoomName, AudioBuffer>();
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
    const play: Life['play'] = (name, at, gain, reach, rate) => this.play(name, at, gain, reach, rate);
    this.ground = new Ground(data.map, data.interiors);
    this.companies = companies(data.events);
    this.programmes = data.events.map(programme);
    this.crowns = crowns(data.instances);
    this.life = new Life(data, this.companies, this.random, play);
    const { signal } = this.abort;
    for (const type of ['pointerup', 'click', 'touchend', 'keydown']) window.addEventListener(type, () => this.wake(), { signal, capture: true, passive: true });
    document.addEventListener('visibilitychange', () => this.follow(), { signal });
    // A page that Safari had put aside, and one that was behind another app, do not always change their visibility.
    for (const type of ['pageshow', 'focus']) window.addEventListener(type, () => this.follow(), { signal });
  }

  /** The browser holds the sound back, and only a tap can bring it. */
  get waiting(): boolean {
    return !this.broken && this.silent > PATIENCE;
  }

  /** Where air conditioners hang and where doors are, once the campus knows it. */
  setFittings(places: { ac: readonly number[][]; door: readonly number[][] }): void {
    this.life.units = places.ac;
    this.life.doors = places.door;
  }

  /** The visitor takes stairs, a lift or a door to another place. */
  pass(label: string): void {
    if (!this.running) return;
    if (/lift/i.test(label)) return this.play('lift', null, 0.3, 1, 1);
    if (!/go (up|back)/i.test(label)) return this.play('door', null, 0.4, 1, this.vary(0.05));
    for (let i = 0; i < 4; i++) this.play('stair', null, LEVEL.step * (0.8 - i * 0.14), 1, this.vary(0.06), i % 2 ? 0.12 : -0.12, i * 0.29);
  }

  /** A short tone that shows the sound is on. */
  private hello(): void {
    const c = this.context;
    if (!c || c.state !== 'running') return;
    for (const [i, hz] of [587.3, 880].entries()) {
      const tone = c.createOscillator();
      const gain = c.createGain();
      const at = c.currentTime + 0.05 + i * 0.11;
      tone.frequency.value = hz;
      gain.gain.value = 0;
      gain.gain.setValueAtTime(0, at);
      gain.gain.linearRampToValueAtTime(0.14, at + 0.012);
      gain.gain.setTargetAtTime(0, at + 0.03, 0.07);
      tone.connect(gain).connect(this.limiter);
      tone.onended = () => gain.disconnect();
      tone.start(at);
      tone.stop(at + 0.6);
    }
  }

  /** Call this when the visitor has just turned the sound on. */
  greet(): void {
    const c = this.context;
    if (!c) return;
    if (c.state === 'running') this.hello();
    else void c.resume().then(() => this.hello()).catch(() => undefined);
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
    else if (name === 'groan') this.play('groan', position, LEVEL.applause, 7, this.vary(0.05));
    else if (name === 'horn') this.play('horn', position, LEVEL.horn, 12, this.vary(0.08));
    else if (name === 'plate') this.play('plate', position, LEVEL.plate, 1.5, this.vary(0.1));
    else if (name === 'whistle') this.play('whistle', position, LEVEL.whistle, 6, 1);
    else if (name === 'serve' || name === 'dig' || name === 'set' || name === 'bounce') this.play(name, position, LEVEL.ball * (name === 'set' ? 0.4 : 1), 5.5, this.vary(0.06));
  }

  /** How hard it rains, 0 to 1. */
  setRain(share: number): void {
    this.raining = share;
    if (share > 0 && this.running) void this.bank?.load('rain');
  }

  /** Rolls in as long after the flash as sound needs for the way, duller from further away. */
  thunder(metres: number): void {
    const c = this.context;
    const [clip] = this.bank?.shot('thunder') ?? [];
    if (!c || !clip || !this.running) return;
    const source = c.createBufferSource();
    source.buffer = clip.buffer;
    source.playbackRate.value = this.vary(0.12);
    const dull = c.createBiquadFilter();
    dull.type = 'lowpass';
    dull.frequency.value = clamp(1500 - metres * 0.5, 260, 1400);
    const gain = c.createGain();
    gain.gain.value = clamp(0.8 - metres / 2400, 0.2, 0.7);
    source.connect(dull).connect(gain).connect(this.outdoors);
    source.onended = () => gain.disconnect();
    source.start(c.currentTime + metres / SOUND_SPEED, clip.start, clip.length);
  }

  update(dt: number, listener: Listener): void {
    this.listenIn(dt);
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
    this.tearDown();
    this.session.play(false);
    this.broken = true;
  }

  private tearDown(): void {
    this.music?.dispose();
    this.music = null;
    for (const voice of [...this.people.values(), ...this.engines.values()]) voice.source.stop();
    this.people.clear();
    this.engines.clear();
    this.beds.clear();
    this.echo = null;
    this.room = null;
    this.shots = 0;
    if (this.context) this.context.onstatechange = null;
    void this.context?.close().catch(() => undefined);
    this.context = null;
  }

  /**
   * Notices sound that should be heard and is not. After a call or a locked screen, iPhones sometimes leave a context that says it runs
   * while its clock stands still. Sleeping and waking helps, and if it does not, the next tap builds a new one.
   */
  private listenIn(dt: number): void {
    const { context } = this;
    if (!this.wanted || this.broken) {
      this.silent = this.frozen = 0;
      return;
    }
    if (context?.state !== 'running') {
      this.silent += dt;
      return;
    }
    if (context.currentTime !== this.lastTime) {
      this.lastTime = context.currentTime;
      this.silent = this.frozen = 0;
      this.revived = false;
      return;
    }
    this.frozen += dt;
    if (this.frozen < STUCK) return;
    if (this.revived) {
      this.silent += dt;
      return;
    }
    this.revived = true;
    this.frozen = 0;
    void context.suspend().then(() => context.resume()).catch(() => undefined);
  }

  /** Leaves the room to something else with sound of its own, such as the film. */
  hush(on: boolean): void {
    if (on === this.hushed) return;
    this.hushed = on;
    this.follow();
  }

  /** Somebody can hear it, and wants to. */
  private get wanted(): boolean {
    return !document.hidden && !this.hushed && (this.volume > 0 || this.musicVolume > 0);
  }

  private get running(): boolean {
    return !this.broken && this.volume > 0 && this.context?.state === 'running';
  }

  /**
   * Fetches what the first seconds need, before anybody has clicked. Then the click is heard at once, and not only when a dozen files have
   * come in behind the rest of the campus. `context`: what turns files into sound if nothing else can.
   */
  prepare(context?: AudioContext): void {
    if (this.bank || this.broken || (!context && this.volume === 0)) return;
    const decoder = decoderFor() ?? context;
    if (!decoder) return;
    this.bank = new Bank(this.base, decoder);
    if (!context) void this.bank.load('first');
  }

  /** Called from a click or a key, the only moment at which browsers allow sound to begin. */
  private wake(): void {
    this.touched = true;
    if (this.broken || this.hushed || (this.volume === 0 && this.musicVolume === 0)) return;
    // Before anything else: an iPhone decides by this whether its ring switch counts.
    this.session.play(true);
    if (this.context && this.revived && this.silent > PATIENCE && this.context.state === 'running') this.tearDown();
    if (!this.context) {
      try {
        const context = new AudioContext({ latencyHint: 'interactive' });
        this.build(context);
        this.context = context;
        // The state also changes by itself: a call, an alarm, or another app takes the sound away and gives it back.
        context.onstatechange = () => this.follow();
        this.prepare(context);
      } catch {
        this.broken = true;
        return;
      }
    }
    if (!this.music && this.musicVolume > 0) {
      try {
        this.music = new Music(this.base, this.context, Math.random, this.limiter);
        this.music.setVolume(this.musicVolume);
      } catch {
        this.musicVolume = 0; // The campus is heard all the same.
      }
    }
    this.music?.touch();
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
    const { wanted } = this;
    this.session.play(wanted);
    this.music?.rest(!wanted || this.musicVolume === 0);
    if (wanted && context.state !== 'running') void context.resume().catch(() => undefined);
    if (!wanted && context.state === 'running') void context.suspend().catch(() => undefined);
  }

  private build(c: AudioContext): void {
    this.master = c.createGain();
    this.master.gain.value = loudness(this.volume);
    // Small loudspeakers have nothing below this, and it would only push the rest down.
    const low = c.createBiquadFilter();
    low.type = 'highpass';
    low.frequency.value = phone() ? 110 : 40;
    // And where they are weakest, in steps and voices, they get a little help.
    const middle = c.createBiquadFilter();
    middle.type = 'peaking';
    middle.frequency.value = 1700;
    middle.Q.value = 0.5;
    middle.gain.value = phone() ? 3.5 : 2.5; // Laptops are not much better.
    // Brings quiet places up and loud ones down a little, as the sound of a film is.
    const even = c.createDynamicsCompressor();
    even.threshold.value = -24;
    even.knee.value = 14;
    even.ratio.value = 2;
    even.attack.value = 0.008;
    even.release.value = 0.3;
    // Catches the moments when many things happen at once. What still gets through is rounded off below full scale.
    this.limiter = c.createDynamicsCompressor();
    this.limiter.threshold.value = -7;
    this.limiter.knee.value = 4;
    this.limiter.ratio.value = 20;
    this.limiter.attack.value = 0.002;
    this.limiter.release.value = 0.12;
    const trim = c.createGain();
    trim.gain.value = TRIM;
    const round = c.createWaveShaper();
    round.curve = ceiling();
    this.master.connect(low).connect(middle).connect(even).connect(this.limiter).connect(trim).connect(round).connect(c.destination);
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
    const { scene } = this;
    scene.ear = this.ear;
    scene.room = this.room ?? 'outside';
    scene.night = night;
    scene.gust = listener.gust ?? this.gust;
    scene.rain = this.raining;
    scene.wet = this.room === 'outside' && listener.cover !== 'tent' ? (listener.wet ?? 0) : 0;
    scene.walkers = listener.walkers ?? NOBODY;
    scene.takeOff = listener.takeOff ?? null;
    this.life.update(dt, scene);
    this.plan -= dt;
    if (this.plan > 0) return;
    this.plan = PLAN_SECONDS;
    this.air(yaw, night);
    this.overhead(listener.cover ?? null);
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
    let answer = this.echoes.get(name);
    if (!answer) this.echoes.set(name, (answer = echoes(c, room.echo, room.bright, this.random)));
    echo.buffer = answer;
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
    // On stairs each step changes the height by that of a tread. Ramps are never that steep.
    const climbed = Math.abs(position.y - this.stood.y);
    const far = Math.hypot(position.x - this.stood.x, position.z - this.stood.z);
    const stairs = far < 2.5 && climbed > 0.1 && climbed / Math.max(far, 0.2) > 0.28;
    Object.assign(this.stood, { x: position.x, y: position.y, z: position.z });
    // From a stroll to a run, feet land harder.
    const force = clamp(0.42 + (speed - 0.6) * 0.2, 0.3, 1.1);
    const side = half === 0 ? 0.12 : -0.12;
    const gain = LEVEL.step * force * (0.82 + this.random() * 0.3);
    const rate = this.vary(0.05) * (speed > 2.5 ? 1.06 : 1);
    const { wet } = this.scene;
    if (wet > 0.15) this.play('wet', null, gain * (0.15 + 0.4 * wet), 1, rate * (footing === 'grass' ? 0.78 : 1), side);
    this.play(stairs && footing !== 'grass' ? 'stair' : footing, null, gain * (footing === 'grass' ? 0.5 : 1) * (1 - 0.35 * wet), 1, rate, side);
  }
  /** Where the last foot landed. */
  private readonly stood: Point = { x: 0, y: 0, z: 0 };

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
    this.play(cheer ? 'roar' : 'applause', { x, y, z }, LEVEL.applause * clamp(Math.sqrt(size / 40), 0.3, 1.4), 7, this.vary(0.05));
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

  /** Rain on the roof, on a tent or on the umbrella. */
  private overhead(cover: 'umbrella' | 'tent' | null): void {
    const { raining } = this;
    const room = this.room ?? 'outside';
    if (raining === 0 && !this.beds.has('rain')) return;
    this.bed('rain', LEVEL.rain * raining, 20000, 0);
    // Under a roof the drops around are further away.
    this.bed('patter', LEVEL.patter * raining * (room === 'outside' && cover !== 'tent' ? 1 : 0.35), 20000, 0);
    this.bed('roof', ROOF[room] * raining, room === 'court' || room === 'gym' || room === 'open' ? 9000 : 1400, 0, true);
    this.bed('canvas', room === 'outside' && cover ? LEVEL.canvas * raining * (cover === 'umbrella' ? 0.8 : 1) : 0, 9000, 0, true, cover === 'umbrella' ? 1.35 : 1);
  }

  private bed(name: LoopName, level: number, cutoff: number, pan: number, indoors = false, rate = 1): void {
    const c = this.context as AudioContext;
    let bed = this.beds.get(name);
    if (!bed) {
      const clip = this.bank?.loop(name);
      if (!clip || level < 0.002) return;
      bed = { source: this.turn(clip, rate, this.random()), gain: c.createGain(), filter: c.createBiquadFilter(), pan: c.createStereoPanner() };
      bed.gain.gain.value = 0;
      bed.filter.type = 'lowpass';
      bed.filter.frequency.value = cutoff;
      bed.source.connect(bed.filter).connect(bed.pan).connect(bed.gain).connect(indoors ? this.master : this.outdoors);
      this.beds.set(name, bed);
    }
    bed.source.playbackRate.value = rate;
    bed.gain.gain.setTargetAtTime(level, c.currentTime, 0.6);
    bed.filter.frequency.setTargetAtTime(cutoff, c.currentTime, 0.5);
    bed.pan.pan.setTargetAtTime(pan, c.currentTime, 0.15);
  }

  /* People and vehicles ---------------------------------------------------- */

  /** Gives the few voices to those who are heard best. */
  private company(): void {
    const { ear } = this;
    const wanted: Wanted[] = [];
    const want = (key: string, loop: LoopName, x: number, y: number, z: number, gain: number, reach: number, rate: number): void => {
      const heard = (gain * reach) / Math.max(reach, distance(ear, x, y, z));
      if (heard > AUDIBLE) wanted.push({ key, loop, at: { x, y, z }, gain, reach, rate, heard });
    };
    this.companies.forEach(({ kind, at: [x, y, z], size, hush }, i) => {
      const few = kind === 'talk' && size <= 4;
      const gain = LEVEL[few ? 'near' : kind] * clamp(Math.sqrt(size / (kind === 'talk' ? 3 : 12)), 0.6, 1.5) * (hush ? 0.3 : 1);
      want(String(i), few ? 'near' : LOOP_OF[kind], x, y, z, gain, REACH[kind], 0.94 + ((i * 0.37) % 1) * 0.12);
    });
    const { walkers, gust } = this.scene;
    for (let i = 0; i < walkers.length; i++) {
      const who = walkers[i];
      if (!who?.party.length) continue;
      const { x, y, z } = who.character.root.position;
      want(`w${i}`, 'near', x, y + 1.5, z, LEVEL.near * 0.8, REACH.talk, 0.93 + ((i * 0.37) % 1) * 0.14);
    }
    for (const i of this.life.running) if (i >= 0) want(`u${i}`, 'unit', this.life.units[i][0], this.life.units[i][1], this.life.units[i][2], LEVEL.unit, 2, 0.94 + ((i * 0.37) % 1) * 0.12);
    TENTS.forEach(([x, y, z], i) => want(`t${i}`, 'cloth', x, y, z, LEVEL.cloth * clamp(gust * 1.4 - 0.1, 0, 1), 4, 1));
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
    this.driven += dt;
    if (this.driven < DRIVE_SECONDS && vehicles.length > 0) return;
    dt = this.driven;
    this.driven = 0;
    const { ear, wantedEngines: wanted } = this;
    wanted.length = 0;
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
      if (key[0] === 'w') move(voice.panner, at, c.currentTime, 0.12);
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
  private play(name: ShotName, at: Point | null, gain: number, reach: number, rate: number, side = 0, later = 0): void {
    const c = this.context as AudioContext;
    const variants = this.bank?.shot(name) ?? [];
    if (variants.length === 0) return;
    const d = at ? distance(this.ear, at.x, at.y, at.z) : 0;
    if ((gain * reach) / Math.max(reach, d) < AUDIBLE * 0.5) return;
    if (at && this.shots >= SHOT_VOICES) return;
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
    this.shots++;
    source.onended = () => {
      this.shots = Math.max(0, this.shots - 1);
      nodes.forEach((node) => node.disconnect());
    };
    // Sound needs time to arrive. A clap from the far side of a field is seen first.
    source.start(c.currentTime + d / SOUND_SPEED + later, start, length);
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

const NOBODY: readonly Passer[] = [];
/** The compressors raise what they have pressed, so a little is taken off again. Found by measuring. */
const TRIM = 0.85;

const phone = (): boolean => window.matchMedia?.('(pointer: coarse)').matches ?? false;

/** Turns files into sound, also before a click. On phones at 32,000 Hz, which takes a third less of their small memory and keeps all that they can play. */
function decoderFor(): Pick<BaseAudioContext, 'decodeAudioData'> | null {
  try {
    return new OfflineAudioContext(1, 1, phone() ? 32000 : 48000);
  } catch {
    return null;
  }
}

/** Leaves everything up to 0.7 as it is, and never lets more than 0.97 through. */
export function ceiling(steps = 2049): Float32Array<ArrayBuffer> {
  const curve = new Float32Array(steps);
  for (let i = 0; i < steps; i++) {
    const v = (i / (steps - 1)) * 2 - 1;
    const size = Math.abs(v);
    curve[i] = Math.sign(v) * (size < 0.7 ? size : 0.7 + 0.27 * Math.tanh((size - 0.7) / 0.27));
  }
  return curve;
}

function move(panner: PannerNode, { x, y, z }: Point, now?: number, slow = 0.03): void {
  if (!panner.positionX) panner.setPosition(x, y, z);
  else if (now === undefined) {
    panner.positionX.value = x;
    panner.positionY.value = y;
    panner.positionZ.value = z;
  } else {
    panner.positionX.setTargetAtTime(x, now, slow);
    panner.positionY.setTargetAtTime(y, now, slow);
    panner.positionZ.setTargetAtTime(z, now, slow);
  }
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
