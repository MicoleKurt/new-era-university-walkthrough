import { existsSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { clickShift, closeLoop } from '../../src/sound/bank';
import { LOOPS, MUSIC, SHOTS } from '../../src/sound/clips';
import { besideSpeaker, musicGain } from '../../src/sound/music';
import { companies, crowns, due, gather, Ground, nearestOn, programme } from '../../src/sound/places';
import { Life, nearestUnit, type Passer, type Scene, unitRuns } from '../../src/sound/life';
import { Session, silence } from '../../src/sound/session';
import { ceiling, type Listener, Soundscape } from '../../src/sound/soundscape';
import type { CampusData, CampusEvent, EventPerson, Vec2 } from '../../src/types';

const square = (x: number, z: number, size: number): Vec2[] => [[x, z], [x + size, z], [x + size, z + size], [x, z + size]];
const person = (x: number, z: number, clips: string[], acts: EventPerson['acts'] = []): EventPerson => ({ model: 'f2', position: [x, 0, z], yaw: 0, clips, acts, tint: null });
const game: CampusEvent = {
  id: 'volleyball',
  period: 10,
  ball: [[1, 0, 2, 0], [2.5, 5, 0.9, 0], [4, 8, 0.11, 0], [4.2, 9, 0.11, 0], [10, 0, 1, 0]],
  people: [person(0, 0, ['VolleyReady'], [[0, 'VolleyServe']]), person(5, 0, ['VolleyReady'], [[1.5, 'VolleyDig']]), person(3, 4, ['Idle'], [[4.5, 'Wave']]), person(4, 6, ['Sit'], [[5, 'SitClap']]), person(5, 6, ['Sit'], [[5.4, 'SitClap']])],
};
const map: CampusData['map'] = {
  bounds: [0, 0, 100, 100],
  buildings: [{ name: 'Main Building', polygon: square(50, 50, 10) }, { name: 'NEU Covered Court (gymnasium)', polygon: square(80, 50, 10) }],
  paths: [],
  areas: [{ kind: 'lawn', polygon: square(0, 0, 40), holes: [] }, { kind: 'walk', polygon: square(10, 10, 10), holes: [square(12, 12, 2)] }],
};
const data = { map, events: [game], interiors: [], instances: { mango: [[5, 0, 5, 0, 1]], 'mango-1': [[5, 0, 5, 0, 1]], sedan_red: [[1, 0, 1, 0, 1]] } } as unknown as CampusData;

describe('places', () => {
  const ground = new Ground(map);
  it('knows what is underfoot', () => {
    expect(ground.footing(5, 5, 'outside')).toBe('grass');
    expect(ground.footing(11, 11, 'outside')).toBe('paver');
    expect(ground.footing(13, 13, 'outside')).toBe('grass'); // a bed inside the path
    expect(ground.footing(70, 5, 'outside')).toBe('concrete');
    expect(ground.footing(55, 55, 'indoors')).toBe('tile');
  });
  it('knows the room', () => {
    expect(ground.room(55, 0, 55, null)).toBe('indoors');
    expect(ground.room(85, 0, 55, null)).toBe('court');
    expect(ground.room(5, 0, 5, 'Gymnasium')).toBe('gym');
    expect(ground.room(5, 0, 5, 'University Hall')).toBe('hall');
    expect(ground.room(5, 0, 5, 'Library hall')).toBe('library');
    expect(ground.room(5, 0, 5, 'Embrace Cafe')).toBe('indoors');
    expect(ground.room(5, 0, 5, null)).toBe('outside');
  });
  it('gathers people who stand together, also through each other', () => {
    expect(gather([[0, 0, 0], [4, 0, 0], [2, 0, 0], [20, 0, 0]], 2.5).map((g) => g.length).sort()).toEqual([1, 3]);
    const talk = { ...game, ball: [], people: [person(0, 0, ['Talk', 'Idle']), person(1, 0, ['Phone', 'Talk']), person(30, 0, ['Talk'])] };
    expect(companies([talk])).toMatchObject([{ kind: 'talk', size: 2, at: [0.5, 1.5, 0] }]);
  });
  it('counts a tree of two parts once', () => {
    expect(crowns(data.instances)).toHaveLength(1);
  });
  it('finds the closest point of a street', () => {
    expect(nearestOn([[0, 10], [100, 10]], 30, 0)).toEqual([30, 10]);
    expect(nearestOn([[0, 10], [100, 10]], -30, 0)).toEqual([0, 10]);
  });
});

describe('the programme of an event', () => {
  const plan = programme(game);
  it('hears hits when hand and ball meet, bounces, the whistle and one audience', () => {
    expect(plan.cues.map(({ time, name, size }) => [time, name, size])).toEqual([[1, 'serve', 1], [2.5, 'dig', 1], [4, 'bounce', 1], [4.5, 'whistle', 1], [5, 'clap', 2]]);
    expect(plan.cues[0].at).toEqual([0, 2, 0]);
  });
  it('gives each cue once, also when the event starts again', () => {
    expect(due(plan, 0.9, 1).map((c) => c.name)).toEqual(['serve']);
    expect(due(plan, 1, 1.1)).toEqual([]);
    expect(due(plan, 9.9, 1.05).map((c) => c.name)).toEqual(['serve']);
  });
});

describe('the recordings', () => {
  const folder = join(import.meta.dirname, '../../public/sound');
  const files = [...new Set([...Object.values(LOOPS), ...Object.values(SHOTS)].map((s) => s.file))];
  it('are all there and stay below 3 MB', () => {
    expect(files.filter((f) => !existsSync(join(folder, f)))).toEqual([]);
    expect(files.reduce((sum, f) => sum + statSync(join(folder, f)).size, 0)).toBeLessThan(3e6);
  });
  it('include music of at most 5 MB', () => {
    expect(MUSIC.filter((f) => !existsSync(join(folder, f)))).toEqual([]);
    expect(MUSIC.reduce((sum, f) => sum + statSync(join(folder, f)).size, 0)).toBeLessThan(5e6);
  });
  it('have silent stand-ins on the test campus, where every missing file would fail a test', () => {
    expect([...files, ...MUSIC].filter((f) => !existsSync(join(import.meta.dirname, '../fixtures/public/sound', f)))).toEqual([]);
  });
  it('have several variants of everything that repeats', () => {
    for (const name of ['concrete', 'paver', 'tile', 'grass', 'serve', 'dig', 'set'] as const) expect(SHOTS[name].at.length).toBeGreaterThanOrEqual(4);
  });
  it('go round without a jump', () => {
    const data = Float32Array.from({ length: 1200 }, (_, i) => Math.sin((i - 100) * 0.05) + (i > 600 ? 0.3 : 0));
    closeLoop({ sampleRate: 1000, length: 1200, numberOfChannels: 1, getChannelData: () => data }, 0.1, 1);
    expect(Math.abs(data[1099] - data[100])).toBeLessThan(0.06);
  });
  it('find the click that shows a shifted decoder', () => {
    const buffer = (at: number) => ({ sampleRate: 48000, length: 48000, getChannelData: () => { const d = new Float32Array(48000); d.fill(0.8, at, at + 12); return d; } });
    expect(clickShift(buffer(2400))).toBeCloseTo(0);
    expect(clickShift(buffer(2400 + 1105))).toBeCloseTo(1105 / 48000);
  });
});

describe('an iPhone', () => {
  afterEach(() => vi.unstubAllGlobals());
  it('plays a loop of silence where it is too old to be told', () => {
    const made: { paused: boolean; src: string; loop: boolean }[] = [];
    vi.stubGlobal('navigator', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 15_6 like Mac OS X)', maxTouchPoints: 5 });
    vi.stubGlobal('Audio', class { paused = true; loop = false; constructor(readonly src: string) { made.push(this); } setAttribute(): void {} play(): Promise<void> { this.paused = false; return Promise.resolve(); } pause(): void { this.paused = true; } });
    const session = new Session();
    session.play(true);
    session.play(true);
    expect(made).toMatchObject([{ paused: false, loop: true }]);
    session.play(false);
    expect(made[0].paused).toBe(true);
  });
  it('gets a real file of silence', () => {
    const bytes = Buffer.from(silence().split(',')[1], 'base64');
    expect([bytes.toString('latin1', 0, 4), bytes.toString('latin1', 8, 12), bytes.readUInt32LE(40)]).toEqual(['RIFF', 'WAVE', bytes.length - 44]);
    expect(new Set(bytes.subarray(44))).toEqual(new Set([128]));
  });
});

describe('the loudest moments', () => {
  it('are rounded off below full scale', () => {
    const curve = ceiling();
    expect(Math.max(...curve)).toBeLessThanOrEqual(0.97);
    expect(curve.every((v, i) => i === 0 || v >= curve[i - 1])).toBe(true);
    expect(curve[1024]).toBe(0);
  });
});

describe('life around the visitor', () => {
  const played: { name: string; x: number }[] = [];
  const life = (): Life => new Life({ map, events: [], instances: { flag_ph: [[3, 0, 0, 0, 1]] } } as unknown as CampusData, [{ kind: 'talk', at: [4, 1.5, 0], size: 3 }], randomOf(), (name, at) => played.push({ name, x: at.x }));
  const randomOf = (): (() => number) => { let i = 0; return () => (i = (i * 7 + 3) % 101) / 101; };
  const around = (more: Partial<Scene> = {}): Scene => ({ ear: { x: 0, y: 1.6, z: 0 }, room: 'outside', night: 0, gust: 0.8, rain: 0, wet: 0, walkers: [], takeOff: null, ...more });
  const heard = (name: string): number => played.filter((p) => p.name === name).length;
  beforeEach(() => void (played.length = 0));

  it('hears each foot of somebody who passes close by, and nobody far away', () => {
    const passer = (x: number): Passer & { character: { stride: number } } => ({ speed: 1.3, speaks: false, party: [], character: { stride: 0, root: { position: { x, y: 0, z: 0 } } } });
    const [close, far] = [passer(3), passer(30)];
    const l = life();
    for (let i = 0; i < 120; i++) {
      close.character.stride = far.character.stride = (i / 60) % 1;
      l.update(1 / 60, around({ walkers: [close, far] }));
    }
    const steps = played.filter((p) => p.name === 'concrete');
    expect(steps.every((p) => p.x === 3)).toBe(true);
    expect(steps.length).toBeGreaterThanOrEqual(3);
    expect(steps.length).toBeLessThanOrEqual(4);
  });
  it('lets flags beat in the wind, friends laugh, and the school bell ring now and then', () => {
    const l = life();
    for (let i = 0; i < 1000; i++) l.update(0.1, around());
    expect(heard('flap')).toBeGreaterThan(20);
    expect(heard('laugh')).toBeGreaterThan(1);
    expect(heard('bell')).toBe(1);
    expect(heard('page')).toBe(0);
    played.length = 0;
    for (let i = 0; i < 1000; i++) l.update(0.1, around({ room: 'hall' }));
    expect(played).toEqual([]);
  });
  it('finds the nearest air conditioner that runs, fewer at night', () => {
    const units = Array.from({ length: 200 }, (_, i) => [i, 3, 0]);
    const ear = { x: 50, y: 1.6, z: 0 };
    const first = nearestUnit(units, ear, 0);
    expect(unitRuns(first, 0)).toBe(true);
    expect(Math.abs(first - 50)).toBeLessThan(6);
    expect(nearestUnit(units, ear, 0, 13, first)).not.toBe(first);
    const count = (night: number): number => units.filter((_, i) => unitRuns(i, night)).length;
    expect(count(1)).toBeLessThan(count(0));
  });
});

/* A stand-in for Web Audio that remembers what was started. */
class Param {
  value = 0;
  setValueAtTime(v: number) { this.value = v; }
  setTargetAtTime(v: number) { this.value = v; }
  linearRampToValueAtTime(v: number) { this.value = v; }
  cancelScheduledValues(): void {}
}
class Node {
  gain = new Param(); frequency = new Param(); pan = new Param(); playbackRate = new Param(); threshold = new Param(); knee = new Param(); ratio = new Param(); attack = new Param(); release = new Param();
  positionX = new Param(); positionY = new Param(); positionZ = new Param();
  Q = new Param(); curve: unknown = null; type = ''; buffer: unknown = null; loop = false; onended: (() => void) | null = null; stopped = false; when: number[] = [];
  connect<T>(to: T): T { return to; }
  disconnect(): void {}
  start(...when: number[]): void { this.when = when; started.push(this); }
  stop(): void { this.stopped = true; }
}
/** A stand-in for an audio element, which plays 100 seconds. */
class Player {
  preload = ''; currentTime = 0; duration = 100; ended = false; error: unknown = null; paused = true; output = new Node();
  private file = '';
  constructor() { players.push(this); }
  get src(): string { return this.file; }
  set src(file: string) { [this.file, this.currentTime] = [file, 0]; }
  load(): void {}
  play(): Promise<void> { this.paused = false; return Promise.resolve(); }
  pause(): void { this.paused = true; }
  removeAttribute(): void { this.src = ''; }
}
let players: Player[] = [];
let started: Node[] = [];
let contexts: FakeContext[] = [];
class FakeContext {
  state = 'suspended'; currentTime = 0; onstatechange: (() => void) | null = null; slept = 0; sampleRate = 8000; destination = new Node(); closed = false;
  listener = { positionX: new Param(), positionY: new Param(), positionZ: new Param(), forwardX: new Param(), forwardY: new Param(), forwardZ: new Param() };
  constructor() { contexts.push(this); }
  createGain = () => new Node(); createBiquadFilter = () => new Node(); createPanner = () => new Node(); createStereoPanner = () => new Node(); createConvolver = () => new Node();
  createMediaElementSource = (player: Player) => ({ connect: (to: Node) => (player.output = to) });
  createDynamicsCompressor = () => new Node(); createWaveShaper = () => new Node(); createOscillator = () => Object.assign(new Node(), { frequency: new Param() }); createBufferSource = () => new Node();
  createBuffer = (_: number, length: number, sampleRate: number) => { const d = [new Float32Array(length), new Float32Array(length)]; return { length, sampleRate, getChannelData: (i: number) => d[i] }; };
  decodeAudioData = (bytes: ArrayBuffer) => Promise.resolve({ file: new TextDecoder().decode(bytes), length: 8000, sampleRate: 8000, getChannelData: () => new Float32Array(8000) });
  resume = () => { this.state = 'running'; return Promise.resolve(); };
  suspend = () => { this.slept++; this.state = 'suspended'; return Promise.resolve(); };
  close = () => { this.state = 'closed'; this.closed = true; return Promise.resolve(); };
}
const page = Object.assign(new EventTarget(), { hidden: false });
const fetched: string[] = [];
const files = (list: Node[]): string[] => list.map((n) => (n.buffer as { file: string }).file);
const settle = (): Promise<void> => new Promise((done) => setTimeout(done, 20));

describe('Soundscape', () => {
  const here: Listener = { position: { x: 5, y: 0, z: 5 }, yaw: 0, speed: 0, grounded: true, night: 0, inside: null };
  let sound: Soundscape;
  beforeEach(() => {
    [started, contexts, players] = [[], [], []];
    fetched.length = 0;
    page.hidden = false;
    vi.stubGlobal('window', new EventTarget());
    vi.stubGlobal('document', page);
    vi.stubGlobal('AudioContext', FakeContext);
    vi.stubGlobal('Audio', Player);
    vi.stubGlobal('fetch', (url: string) => {
      fetched.push(url);
      return Promise.resolve(new Response(url.split('/').pop()));
    });
    sound = new Soundscape('./', data);
  });
  afterEach(() => {
    sound.dispose();
    vi.unstubAllGlobals();
  });
  const click = (): boolean => window.dispatchEvent(new Event('click'));
  const ready = async (): Promise<void> => {
    click();
    sound.update(0.016, here);
    await settle();
    started = [];
  };

  it('makes and loads nothing before a click, and loads only once the walk has begun', () => {
    sound.update(0.016, here);
    expect(contexts).toHaveLength(0);
    click();
    expect(contexts).toHaveLength(1);
    expect(fetched).toEqual([]);
    sound.update(0.016, here);
    expect(fetched[0]).toBe('./sound/steps.mp3');
  });

  it('can fetch what the first seconds need before a click', async () => {
    vi.stubGlobal('OfflineAudioContext', FakeContext);
    sound.prepare();
    await settle();
    expect(fetched).toContain('./sound/steps.mp3');
    expect(fetched).not.toContain('./sound/court.mp3');
    const early = fetched.length;
    click();
    sound.update(0.016, here);
    await settle();
    expect(fetched).toContain('./sound/court.mp3');
    expect(new Set(fetched).size).toBe(fetched.length);
    expect(early).toBe(5);
  });

  it('says so while the browser holds the sound back, and wakes up after a call', async () => {
    await ready();
    const [context] = contexts;
    const later = (seconds: number, runs = true): void => {
      for (let t = 0; t < seconds; t += 0.1) {
        if (runs) context.currentTime += 0.1;
        sound.update(0.1, here);
      }
    };
    later(1);
    expect(sound.waiting).toBe(false);
    const { resume } = context;
    context.resume = () => Promise.reject(new Error('not now'));
    context.state = 'interrupted';
    context.onstatechange?.();
    later(1.5, false);
    expect(sound.waiting).toBe(true);
    context.resume = resume;
    click();
    later(0.2);
    expect([context.state, sound.waiting]).toEqual(['running', false]);
  });

  it('notices a context that says it runs while its clock stands still, and a tap builds a new one', async () => {
    await ready();
    const wait = async (): Promise<void> => {
      for (let i = 0; i < 32; i++) sound.update(0.1, here);
      await settle();
    };
    await wait();
    expect(contexts[0].slept).toBe(1);
    await wait();
    expect([contexts.length, sound.waiting]).toEqual([1, true]);
    const loaded = fetched.length;
    click();
    expect(contexts).toHaveLength(2);
    expect(contexts[0].closed).toBe(true);
    sound.update(0.016, here);
    await settle();
    expect(fetched).toHaveLength(loaded); // The recordings are kept.
  });

  it('fetches the sounds of rain only when it rains', async () => {
    await ready();
    expect(fetched.filter((f) => /rain|roof|thunder/.test(f))).toEqual([]);
    sound.setRain(1);
    await settle();
    expect(fetched).toContain('./sound/rain.mp3');
    sound.update(0.3, { ...here, cover: 'umbrella' });
    expect(files(started)).toEqual(expect.arrayContaining(['rain.mp3', 'canvas.mp3']));
  });

  it('tells an iPhone that this page plays media, and stops doing so when it is silent', async () => {
    const audioSession = { type: 'auto' };
    vi.stubGlobal('navigator', { userAgent: 'iPhone', maxTouchPoints: 5, audioSession });
    await ready();
    expect(audioSession.type).toBe('playback');
    sound.setVolume(0);
    expect(audioSession.type).toBe('auto');
  });

  it('puts a step on each half of the stride', async () => {
    await ready();
    for (let i = 0; i <= 40; i++) sound.update(0.0269, { ...here, speed: 1.4, stride: (i / 40 + 0.9) % 1 });
    expect(files(started).filter((f) => f === 'steps.mp3')).toHaveLength(2);
    started = [];
    for (let i = 0; i < 40; i++) sound.update(0.0269, { ...here, speed: 1.4, grounded: false, stride: i / 40 });
    expect(files(started)).not.toContain('steps.mp3');
  });

  it('follows the clock of the game', async () => {
    await ready();
    const at = (now: number | null): void => sound.update(0.016, { ...here, clock: () => now });
    at(0.95);
    at(1.01);
    expect(files(started).filter((f) => f === 'court.mp3')).toHaveLength(1);
    at(null);
    at(2.51); // Coming back into view does not repeat what was missed.
    expect(files(started).filter((f) => f === 'court.mp3')).toHaveLength(1);
  });

  it('gives three voices to the nearest vehicles and lets go of those that are gone', async () => {
    await ready();
    const cars = [10, 20, 30, 40].map((x) => ({ name: 'motorcycle', x: 5 + x, y: 0, z: 5, v: 8 }));
    sound.update(0.016, { ...here, vehicles: cars });
    const engines = started.filter((n) => files([n])[0] === 'motorcycle.mp3');
    expect(engines).toHaveLength(3);
    sound.update(0.016, { ...here, vehicles: [] });
    expect(engines.every((e) => e.stopped)).toBe(true);
  });

  it('rests in a hidden tab and at volume 0', async () => {
    await ready();
    const [context] = contexts;
    page.hidden = true;
    page.dispatchEvent(new Event('visibilitychange'));
    expect(context.state).toBe('suspended');
    page.hidden = false;
    page.dispatchEvent(new Event('visibilitychange'));
    expect(context.state).toBe('running');
    sound.setVolume(0);
    expect(context.state).toBe('suspended');
    sound.setVolume(0.5);
    expect(context.state).toBe('running');
    sound.hush(true);
    click();
    expect(context.state).toBe('suspended');
    sound.hush(false);
    expect(context.state).toBe('running');
  });

  describe('music', () => {
    const on = (): Player[] => players.filter((p) => !p.paused);
    const piece = (p: Player): number => MUSIC.findIndex((f) => p.src === `./sound/${f}`);
    const at = (time: number, listener: Partial<Listener> = {}): void => {
      contexts[0].currentTime = time;
      for (let i = 0; i < 20; i++) sound.update(0.016, { ...here, ...listener });
    };

    it('begins with the walk and not before', () => {
      sound.setMusic(0.4);
      expect(players).toHaveLength(0);
      click();
      expect(on()).toEqual([]);
      sound.update(0.016, here);
      expect(on()).toHaveLength(1);
      expect(piece(on()[0])).toBeGreaterThanOrEqual(0);
    });

    it('lets one piece become the next, and then leaves the campus alone for a while', () => {
      sound.setMusic(0.4);
      click();
      at(1);
      const [first] = on();
      first.currentTime = 95;
      at(96);
      at(96.1);
      const second = players.find((p) => p !== first) as Player;
      expect(second.paused).toBe(false);
      expect(piece(second)).toBe((piece(first) + 1) % MUSIC.length);
      expect([first.output.gain.value, second.output.gain.value]).toEqual([0, 1]);
      second.currentTime = 95;
      const last = first.src;
      at(190);
      at(200);
      expect(second.output.gain.value).toBe(0);
      expect(first.src).toBe(last);
      at(260);
      expect(piece(first)).toBe((piece(second) + 1) % MUSIC.length);
    });

    it('rests in a hidden tab, and does not need the sound of the campus', () => {
      sound.setVolume(0);
      sound.setMusic(0.4);
      click();
      at(1);
      const [player] = on();
      expect(fetched).toEqual([]);
      page.hidden = true;
      page.dispatchEvent(new Event('visibilitychange'));
      expect([player.paused, contexts[0].state]).toEqual([true, 'suspended']);
      page.hidden = false;
      page.dispatchEvent(new Event('visibilitychange'));
      expect([player.paused, contexts[0].state]).toEqual([false, 'running']);
      sound.setMusic(0);
      expect([player.paused, contexts[0].state]).toEqual([true, 'suspended']);
      sound.setMusic(0.6);
      expect(player.paused).toBe(false);
    });

    it('tries another piece later when one does not play', async () => {
      vi.stubGlobal('Audio', class extends Player { override play(): Promise<void> { return Promise.reject(new Error('missing')); } });
      sound.setMusic(0.4);
      click();
      at(1);
      await settle();
      const tried = players.map((p) => p.src);
      at(5);
      expect(players.map((p) => p.src)).toEqual(tried);
      at(30);
      expect(players.map((p) => p.src)).not.toEqual(tried);
    });

    it('is quiet at the usual setting and steps back for a loudspeaker', () => {
      expect(musicGain(0)).toBe(0);
      expect(20 * Math.log10(musicGain(0.4))).toBeLessThan(-8);
      expect([besideSpeaker(0), besideSpeaker(45), besideSpeaker(Infinity)]).toEqual([0.25, 1, 1]);
      expect(besideSpeaker(30)).toBeLessThan(besideSpeaker(40));
    });
  });

  it('never throws, whatever the browser refuses', async () => {
    vi.stubGlobal('AudioContext', class { constructor() { throw new Error('blocked'); } });
    expect(click()).toBe(true);
    expect(() => { sound.update(0.016, here); sound.event('horn', here.position); sound.setVolume(1); }).not.toThrow();
    const other = new Soundscape('./', data);
    vi.stubGlobal('AudioContext', FakeContext);
    vi.stubGlobal('fetch', () => Promise.reject(new Error('offline')));
    click();
    expect(() => other.update(0.016, { ...here, speed: 1.4 })).not.toThrow();
    await settle();
    expect(() => other.update(0.3, { ...here, speed: 1.4, inside: 'Gymnasium' })).not.toThrow();
    other.dispose();
    expect(() => other.update(0.016, here)).not.toThrow();
  });
});
