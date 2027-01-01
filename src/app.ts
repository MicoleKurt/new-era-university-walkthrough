import { Euler, Object3D, PerspectiveCamera, Quaternion, Scene, type Texture, Vector3, type WebGLRenderer } from 'three';
import type { Character, CharacterAsset } from './actors/character';
import { faceTime } from './actors/face';
import type { FineHair } from './actors/fine-hair';
import { Mover } from './actors/mover';
import { EventCrowd } from './actors/event-crowd';
import { NpcCrowd } from './actors/npcs';
import { CloseFaces, type Seen } from './actors/close-faces';
import { skinFine } from './actors/skin';
import { CharacterStage } from './actors/stage';
import { Flight, viewFrom } from './camera/flight';
import { FollowCamera, HIDE_CHARACTER_DISTANCE, swayAt } from './camera/follow';
import { AssetError } from './core/campus-data';
import { Discovery } from './core/discovery';
import { angleDelta, clamp, damp, lerp, smootherstep, turnToward, yawOf } from './core/math';
import { type Step, step, runSteps } from './core/later';
import { slices } from './core/slices';
import { firstTime, PARAMS } from './core/params';
import { AutoQuality, firstStep, type QualitySettings, sameTuning, settingsOf, stepsFor, type Tuning } from './core/quality';
import { dropsCopies, freeCopies, smallMemory, smallScreen } from './core/memory';
import { Endings } from './core/endings';
import { renewPage } from './core/renew';
import { isOneOf, load, save, takePlace, leavePlace } from './core/storage';
import { type Action, Input } from './input/input';
import { Joystick } from './input/joystick';
import { Soundscape } from './sound/soundscape';
import { prepareTraffic, Traffic } from './world/traffic';
import { graphicsChip, isStrongInHand, Pipeline } from './render/pipeline';
import { StillDome } from './render/still-dome';
import type { Walker } from './render/temporal';
import { Warmer } from './render/warm';
import { Tour } from './tour/tour';
import type { CharacterId, Ground, Mode, NpcSpec, Portal, QualityChoice, Stop, TimeOfDay, Vec3 } from './types';
import type { MapState } from './ui/map-view';
import { StatsPanel } from './ui/stats-panel';
import { Ui } from './ui/ui';
import { Campus, type CampusAssets, UNDERGROUND } from './world/campus';
import { Environment } from './world/environment';
import { Rain, skyTable } from './world/rain';
import { SmallLife } from './world/small-life';
import { gustAt, setWind } from './world/wind';
import { SHADOW_ONLY, WAITING, WAITING_SHADOW } from './world/shadow-reach';

const FOV = 50;
const MAX_FRAME = 0.1;
const STAGE_FRAME_HEIGHT = 2.3;
const HANDOVER_SECONDS = 1.1;
const TIMES: TimeOfDay[] = ['morning', 'golden', 'night'];
const isBoolean = (v: unknown): v is boolean => typeof v === 'boolean';

const isVolume = (v: unknown): v is number => typeof v === 'number' && v >= 0 && v <= 1;

/** The quality that suited a graphics chip at the last visit. */
interface Found {
  chip: string;
  tuning: Tuning;
}
const isFound = (v: unknown): v is Found | null => typeof (v as Partial<Found> | null)?.chip === 'string' && typeof (v as Partial<Found>).tuning === 'object' && (v as Partial<Found>).tuning !== null;

/** Runs the walkthrough: owns the parts, moves between start, walk and tour, and draws each frame. */
export class App {
  mode: Mode = 'start';
  paused = false;
  /** All parts of the campus are there. */
  complete = false;
  /** Their pictures are in their final form as well. */
  packed = false;
  readonly mover: Mover;
  readonly pipeline: Pipeline;
  readonly camera = new PerspectiveCamera(FOV, 1, 0.15, 1600);
  readonly environment: Environment;
  readonly campus: Campus;
  readonly tour: Tour;
  readonly npcs: NpcCrowd;
  readonly events: EventCrowd;
  readonly still: StillDome;
  fps = 0;

  private readonly scene = new Scene();
  private readonly ui: Ui;
  private readonly input: Input;
  private readonly joystick: Joystick;
  private readonly follow: FollowCamera;
  private readonly stage: CharacterStage;
  private readonly discovery: Discovery;
  private readonly spawn: Vector3;
  private readonly reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  private readonly coarse = window.matchMedia('(pointer: coarse)');
  private readonly abort = new AbortController();

  private character: Character;
  private crowd: CharacterAsset[] = [];
  private hair: FineHair | null = null;
  private readonly closeFaces: CloseFaces;
  /** Numbers of the students who walk about already. */
  private readonly walkers = new Set<number>();
  private readonly warmer: Warmer;
  private disposed = false;
  private characterId: CharacterId;
  private quality: QualityChoice;
  private ground: Ground = PARAMS.ground ?? load('ground', 'dry', isOneOf('dry', 'wet', 'rain'));
  private readonly rain: Rain;
  private readonly openSky = skyTable();
  /** How wet the ground is, 0 to 1. */
  private wet = 0;
  private traffic: Traffic | null = null;
  private readonly smallLife: SmallLife;
  private readonly foot = new Vector3();
  private readonly lampsAround = (place: Vector3, count: number): Vector3[] => this.campus.lights.around(place, count);
  private readonly sound: Soundscape;
  private soundOn = load('sound', true, isBoolean);
  private volume = load('volume', 0.6, isVolume);
  private musicOn = load('music', true, isBoolean);
  private musicVolume = load('music-volume', 0.4, isVolume);
  /** Turned off with the button on the screen, for this visit only. */
  private muted = false;
  private cover: 'umbrella' | 'tent' | null = null;
  private wantedTime: TimeOfDay | null = null;
  /** Parts of the campus are still on their way. */
  private arriving = false;
  private readonly auto: AutoQuality;
  private applied: QualitySettings | null = null;
  private readonly endings = new Endings();
  private stats: StatsPanel | null = null;
  private showSpeed = PARAMS.stats || load('speed', false, isBoolean);
  private flight: Flight | null = null;
  private handover: { position: Vector3; rotation: Quaternion; t: number } | null = null;
  private readonly shift = { x: 0, y: 0 };
  /** Where the tour camera looks: the stop's view, a slow pan, and what the visitor adds by dragging. */
  private readonly glance = { yaw: 0, pitch: 0, pan: 0, own: false };
  private stills: boolean;
  private currentStop: Stop | null = null;
  private currentPortal: Portal | null = null;
  private stageDistance = 0;
  private stageReach = 0;
  private stageYaw = 0;
  private walked = 0;
  private hudTimer = 0;
  private clock = 0;
  private roof: { map: unknown; center: Vector3; up: Vector3 } | null = null;
  private lastFrame = 0;
  private readonly focus = new Vector3();
  private readonly chest = new Vector3();
  private readonly ahead = new Vector3();

  constructor(
    renderer: WebGLRenderer,
    private readonly uiRoot: HTMLElement,
    private readonly assets: CampusAssets,
  ) {
    const { data } = assets;
    const canvas = renderer.domElement;
    this.pipeline = new Pipeline(renderer, this.scene, this.camera);
    this.pipeline.calm(this.reducedMotion.matches);
    this.campus = new Campus(assets, Math.min(8, renderer.capabilities.getMaxAnisotropy()));
    this.scene.add(this.campus.root);

    this.spawn = new Vector3(...data.spawn.position);
    this.mover = new Mover(this.campus.collision, this.spawn, () => this.ui.hud.say('Back on solid ground'));
    this.spawn.copy(this.mover.position);
    this.follow = new FollowCamera(this.camera, this.campus.collision);
    this.environment = new Environment(renderer, this.scene, assets.skies, Math.min(this.spawn.y, 0) - 6);
    this.environment.setTime(firstTime(), true);

    // A phone shows people smaller and has less room: its ordinary faces are 512 points wide, its finer ones 1024.
    this.closeFaces = new CloseFaces(assets.fineFace, (face) => this.warmer.warm(new Object3D(), Object.values(face)), smallMemory() ? 2 : 4, smallScreen() ? 512 : 1024);
    this.npcs = new NpcCrowd(this.campus.collision, (mesh) => assets.light.stand(mesh, true));
    this.scene.add(this.npcs.root);
    this.events = new EventCrowd(data.events, (mesh) => assets.light.stand(mesh, true), assets.props.scene.getObjectByName('volleyball') ?? null);
    this.scene.add(this.events.root);
    for (const asset of assets.people) {
      this.crowd.push(asset);
      this.events.add(asset);
    }
    for (const [i, spec] of this.missing(data.crowd.length === 0)) this.npcs.add([spec], () => this.person(spec), i);
    this.warmer = new Warmer(renderer, this.camera, this.scene);
    this.rain = new Rain(this.campus.collision, this.openSky);
    this.rain.calm = this.reducedMotion.matches;
    this.rain.onLightning = (metres) => this.sound.thunder(metres);
    this.rain.target = this.rain.share = this.ground === 'rain' ? 1 : 0;
    this.wet = this.ground === 'dry' ? 0 : 1;
    this.scene.add(this.rain.root);
    this.smallLife = new SmallLife(this.campus.collision, data.instances, (mesh) => assets.light.stand(mesh));
    this.sound = new Soundscape(assets.base, data);
    this.campus.onFittings = (places) => this.sound.setFittings(places);
    this.applySound();
    this.characterId = load('character', 'student_f', isOneOf('student_f', 'student_m'));
    this.stage = new CharacterStage(assets.characters, this.spawn, data.spawn.yaw, this.campus.collision, this.characterId);
    this.scene.add(this.stage.root);
    for (const c of Object.values(this.stage.characters)) c.eachMesh((mesh) => assets.light.stand(mesh));
    this.character = this.stage.characters[this.characterId];

    this.still = new StillDome(assets.base);
    this.scene.add(this.still.mesh);

    this.discovery = new Discovery(data.stops);
    this.tour = new Tour(data.stops, {
      onTravel: () => this.travelTour(),
      onChange: () => this.showTourPanel(),
      onEnd: () => this.exitTour(),
    });

    this.input = new Input(canvas, (action) => this.act(action), () => this.dialogOpen);
    this.input.runToggle = load('run', false, isBoolean);
    this.input.pointerLock = load('lock', false, isBoolean);
    this.joystick = new Joystick(this.input.stick);
    this.stills = load('stills', true, isBoolean);
    this.ui = this.createUi(uiRoot);
    this.ui.hud.setTime(this.environment.time);
    this.ui.hud.setRun(this.input.runToggle);
    this.ui.hud.setSound(this.audible);

    const chip = graphicsChip(renderer);
    const small = smallMemory();
    // Where the last visit broke off, this one starts plainly and stays modest.
    const careful = small && this.endings.broken > 0;
    this.quality = PARAMS.quality ?? (careful ? 'auto' : load('quality', 'auto', isOneOf('auto', 'low', 'medium', 'high')));
    const steps = stepsFor(window.devicePixelRatio);
    const guess = firstStep({ gpu: chip, touch: this.coarse.matches, strong: isStrongInHand(renderer) && !careful }, steps);
    // What the last visit found out on this graphics chip is better than a guess.
    const known = load<Found | null>('found', null, isFound);
    this.auto = new AutoQuality(known?.chip === chip && !careful && steps.some((step) => sameTuning(step, known.tuning)) ? known.tuning : guess, careful ? 'careful' : small ? 'small' : 'large', steps);
    this.setStats(this.showSpeed);
    this.applyQuality();
    // Read the ground now, before its picture is gone.
    if (dropsCopies()) this.openSky(0, 0);
    this.listen(canvas);
    this.resize();
  }

  get tuning(): Tuning {
    return this.quality === 'auto' ? this.auto.tuning : { level: this.quality, scale: 1 };
  }
  private get settings(): QualitySettings {
    return settingsOf(this.tuning, smallMemory());
  }
  get discovered(): string[] {
    return [...this.discovery.found];
  }
  private get dialogOpen(): boolean {
    return this.ui.map.isOpen || this.ui.settings.isOpen || this.ui.help.isOpen || (this.ui.film?.isOpen ?? false);
  }
  get cameraDistance(): number {
    return this.follow.distance;
  }

  /** Hands the campus to the graphics card and draws once behind the loading screen, so the first steps do not stutter. */
  async warmUp(): Promise<void> {
    this.enterStart();
    this.advance(1 / 60);
    await Promise.race([
      slices.hurry(this.warmer.warm(this.scene)),
      new Promise((resolve) => window.setTimeout(resolve, 6000)),
    ]);
    this.draw();
  }

  /** After the page had to start again by itself, the walk goes on where it was. */
  async resume(): Promise<void> {
    const place = takePlace();
    if (!place) return;
    this.enterWalk();
    this.teleport(...place);
    await this.placeReady();
  }

  /** Brings in what the first download left out: the rest of the campus, more people, and finer pictures. */
  async loadRest(): Promise<void> {
    this.arriving = true;
    this.sound.prepare();
    try {
      const steps = this.stepsToCome().map((s) => ({ ...s, failed: (error: unknown) => this.missed(s, error) }));
      await runSteps(steps, () => this.disposed);
      if (this.disposed) return;
      this.complete = true;
      this.prepareNext();
    } finally {
      this.arriving = false;
      this.auto.hold();
    }
    // Beside the walk, which takes a while on a slow machine.
    await this.assets.settle(this.scene);
    if (!this.disposed) this.assets.finish();
    this.packed = true;
  }

  private missed(part: Step, error: unknown): void {
    part.failed(error);
    if (!(error instanceof AssetError && error.outdated)) return;
    // A new version was published during the visit, and the files of this one are gone.
    if (this.mode === 'start') void renewPage();
    else this.ui.hud.say('There is a new version of this page. Load it again to see all of the campus.');
  }

  private readonly warm = async (part: Object3D, pictures: Texture[] = []): Promise<void> => {
    await this.warmer.warm(part, pictures);
    this.auto.hold();
  };

  /**
   * What is still to come, and when. First what stands out at the start: the tall houses behind the trees, for which some materials are
   * needed, and sharp ground. Then the buildings, the nearest to the visitor first, more people, the traffic, and the rest of the city.
   * Last what is only seen from close by.
   */
  private stepsToCome(): Step[] {
    const { data } = this.assets;
    const { crowd, later, traffic } = data;
    const steps = this.assets.refine({ nearPictures: 0, materials: -2, light: 3, skies: 6, pictures: 8, close: 9, hair: -2.5, squeeze: 0.5 }, { ...this.campus.arrivals(this.warm), hair: (hair) => this.groom(hair) }, () => slices.next());
    // The first of them are here already, the next bring everybody else who walks about.
    crowd.forEach((file, i) => i >= this.assets.people.length && steps.push(this.people(file, i, i === crowd.length - 1)));
    if (data.light) steps.push(this.campus.wear(() => -3), this.campus.lampLight(() => 1), this.campus.roomLight(() => 0.5), this.campus.smallThings(() => 4.5, this.warm));
    this.assets.tall.forEach((part) => steps.push(this.campus.part(part, () => -1, this.warm)));
    later.forEach((part, i) => steps.push(this.campus.part(part, () => 4 + this.partRank(part.model, i), this.warm)));
    if (traffic) steps.push(this.roads(traffic));
    steps.push(step({
      rank: () => 5.6,
      load: async () => undefined,
      use: async () => {
        await this.warm(this.smallLife.root);
        if (!this.disposed) this.scene.add(this.smallLife.root);
      },
      failed: () => undefined,
    }));
    if (this.assets.rooms.length > 0) steps.push(step({ rank: () => 7, load: async () => this.campus.loadRooms(this.warm), use: () => undefined, failed: () => undefined }));
    return steps;
  }

  /** 0 to 1 for buildings by their distance, more for what surrounds the campus. Without boxes the order of the list counts. */
  private partRank(model: string, index: number): number {
    const box = this.assets.boxOf(model);
    if (!box) return index / 100;
    const [minX, minZ, maxX, maxZ] = box;
    if (maxX - minX > 500) return 1.1 + index / 100;
    const { x, z } = this.mode === 'tour' ? this.camera.position : this.mover.position;
    return Math.min(1, Math.hypot(Math.max(minX - x, 0, x - maxX), Math.max(minZ - z, 0, z - maxZ)) / 1000);
  }

  /** Resolves when the room around the visitor is there. Null when nothing is missing, as nearly always. */
  private placeReady(): Promise<unknown> | null {
    const { y } = this.mode === 'tour' ? this.camera.position : this.mover.position;
    const coming = y < UNDERGROUND ? this.campus.loadRooms(this.warm) : null;
    return coming && slices.hurry(coming);
  }

  /** Sets the traffic going. Without its file the roads stay empty. */
  private roads(traffic: NonNullable<CampusAssets['data']['traffic']>): Step {
    return step({
      rank: () => 5.5,
      load: () => this.assets.loadPart({ model: traffic.model, maps: [] }),
      use: async ({ scene }) => {
        await slices.run(prepareTraffic(traffic, scene));
        const cars = new Traffic(traffic, scene, (mesh) => this.assets.light.stand(mesh), this.coarse.matches ? 0.6 : 1);
        if (dropsCopies()) freeCopies(cars.root);
        cars.detail = this.settings.propDetail;
        cars.update(0, this.camera, 0, null); // Puts everybody in place, which decides what shaders are needed.
        await this.warm(cars.root);
        if (this.disposed) return cars.dispose();
        this.scene.add(cars.root);
        this.traffic = cars;
      },
      failed: (error) => console.warn('The roads stay empty.', error),
    });
  }

  /** Hair in single strands for everybody who comes close. */
  private async groom(hair: FineHair): Promise<void> {
    this.hair = hair;
    const { light } = this.assets;
    for (const character of Object.values(this.stage.characters)) {
      const mesh = character.groom(hair, (made) => light.stand(made));
      if (mesh) await this.warm(mesh);
    }
    this.npcs.groom(hair);
    await this.addWaiting(() => this.events.groom(hair));
  }

  /** What `add` puts among the people of the events stays out of sight until the graphics card has it. */
  private async addWaiting(add: () => void): Promise<void> {
    const { children } = this.events.root;
    const before = children.length;
    add();
    const held = children.slice(before).map((mesh) => ({ mesh, mask: mesh.layers.mask }));
    for (const { mesh } of held) mesh.layers.set(mesh.layers.isEnabled(SHADOW_ONLY) ? WAITING_SHADOW : WAITING);
    for (const { mesh } of held) await this.warm(mesh);
    for (const { mesh, mask } of held) mesh.layers.mask = mask;
  }

  /** `last`: nobody else is coming after this file. */
  private people(file: string, index: number, last: boolean): Step {
    return step({
      rank: () => 4.9 + index / 100,
      load: () => this.assets.loadPeople(file),
      use: async (asset) => {
        this.crowd.push(asset);
        await slices.run(asset.poses().bake);
        await this.addWaiting(() => this.events.add(asset));
        await this.fillCampus(last);
      },
      failed: async (error) => {
        console.warn(`${file} did not load, so some people are missing.`, error);
        if (last) await this.fillCampus(true);
      },
    });
  }

  /** Puts those students on the campus whose looks are here. */
  private async fillCampus(last: boolean): Promise<void> {
    for (const [i, spec] of this.missing(last)) {
      await slices.rest();
      const person = this.person(spec);
      await this.warm(person.root);
      if (this.disposed) return person.dispose();
      this.npcs.add([spec], () => person, i);
    }
  }

  /** Students who do not walk about yet, but can. Who follows somebody comes after that one. `last`: also those whose looks nobody brings any more. */
  private *missing(last: boolean): Generator<[number, NpcSpec]> {
    for (const [i, spec] of this.assets.data.npcs.entries()) {
      if (this.walkers.has(i) || (spec.with && !this.walkers.has(spec.with.index))) continue;
      if (!last && !this.crowd.some((asset) => asset.has(spec.model))) continue;
      this.walkers.add(i);
      yield [i, spec];
    }
  }

  /** Without a crowd file for this look one of the two main students stands in. */
  private person({ model, tint: given }: NpcSpec): Character {
    const { characters, light } = this.assets;
    const tint = clamp(given, 0.02, 1);
    const crowd = this.crowd.find((asset) => asset.has(model));
    const person = crowd ? crowd.create(tint, model) : characters[/(^|_)m/.test(model) ? 'student_m' : 'student_f'].create(tint);
    person.eachMesh((mesh) => light.stand(mesh));
    return person;
  }

  /** Draws the campus from any point, to compare it with photographs and with Blender. `fov` is the vertical angle in degrees. */
  photograph(position: Vector3, target: Vector3, fov: number): void {
    this.camera.clearViewOffset();
    this.camera.position.copy(position);
    this.camera.lookAt(target);
    this.camera.fov = fov;
    this.camera.updateProjectionMatrix();
    this.chest.copy(position);
    this.focusAhead(position, 0.6);
    this.focus.y = position.y - 1.6;
    for (let i = 0; i < 40; i++) this.updateWorld(0.1);
    // The picture is gathered from several frames, as while walking.
    this.pipeline.cut();
    for (let i = 0; i < 12; i++) {
      this.updateWorld(0);
      this.draw();
    }
  }

  run(): void {
    this.lastFrame = performance.now();
    this.pipeline.renderer.setAnimationLoop((now) => this.frame(now));
  }

  stop(): void {
    this.pipeline.renderer.setAnimationLoop(null);
  }

  /** Moves the simulation on by `dt` seconds without drawing. */
  advance(dt: number): void {
    this.clock += dt;
    faceTime.value = this.clock;
    setWind(this.clock, this.reducedMotion.matches ? 0 : 1 + 0.4 * this.rain.share); // A shower brings wind.
    if (this.mode === 'start') this.updateStart(dt);
    else if (this.mode === 'walk') this.updateWalk(dt);
    else this.updateTour(dt);
    this.updateShift(dt);
    this.updateWorld(dt);
  }

  draw(): void {
    const { interiors } = this.campus;
    const { state } = this.environment;
    const indoors = interiors.blend;
    this.pipeline.air = {
      sun: this.environment.sun, mist: this.environment.fog.color, ground: this.focus.y,
      density: state.mist * (1 + 0.8 * this.wet) * (1 - 0.75 * indoors) + 0.0007 * this.rain.share * (1 - indoors),
    };
    this.pipeline.moving = { player: this.mode === 'walk' ? this.mover.position : null, vehicles: this.traffic?.drivers.vehicles ?? [], people: this.walkersNear() };
    this.scene.environmentIntensity = lerp(state.envIntensity, interiors.envIntensity, interiors.blend);
    // Under rain clouds the picture stays a little dark, as it feels.
    const gloom = 1 - 0.24 * this.rain.share * (1 - indoors) * (1 - state.night);
    this.pipeline.render(lerp(state.exposure * gloom, interiors.exposure, interiors.blend), state.night, this.still.opacity, indoors);
  }

  /** Everybody with bones of their own who is close enough to be seen moving. */
  private *around(reach: number): Generator<{ character: Character; range: number }> {
    const { position } = this.camera;
    const own = this.mode === 'start' ? Object.values(this.stage.characters) : this.mode === 'walk' ? [this.character] : [];
    for (const character of own) {
      const { x, y, z } = character.root.position;
      const range = Math.hypot(x - position.x, y + 1.5 - position.y, z - position.z);
      if (character.root.visible && range < reach) yield { character, range };
    }
    yield* this.npcs.near(position, reach);
  }

  private walkersNear(): Walker[] {
    const out: Walker[] = [];
    for (const { character } of this.around(9)) if (character.bones) out.push(character.bones);
    return out;
  }

  private *facesNear(): Generator<Seen> {
    const reach = 7;
    for (const { character, range } of this.around(reach)) if (character.face) yield { ...character.face, range };
    yield* this.events.faces(this.camera.position, reach);
  }

  setTime(time: TimeOfDay, instant = false): void {
    this.wantedTime = time;
    if (time === this.environment.time && !instant) return;
    const coming = this.assets.loadSky(time);
    if (coming) {
      const follow = (): void => {
        if (this.wantedTime === time && !this.disposed) this.setTime(time, instant);
      };
      coming.then(follow, () => this.ui.hud.say('This time of day could not be loaded'));
      return;
    }
    this.environment.setTime(time, instant);
    save('time', time);
    this.ui.hud.setTime(time);
    this.auto.hold();
    this.showStill();
  }

  /** Dry, as it looks after rain, or in a shower. */
  setGround(ground: Ground): void {
    this.ground = ground;
    save('ground', ground);
    this.rain.target = ground === 'rain' ? 1 : 0;
    this.auto.hold();
    this.showStill();
  }

  setQuality(quality: QualityChoice): void {
    this.quality = quality;
    save('quality', quality);
    this.applyQuality();
  }

  /** Numbers about the speed in the corner, for a picture of the screen. */
  private setStats(on: boolean): void {
    this.showSpeed = on;
    this.stats?.element.remove();
    this.stats = null;
    if (!on) return;
    const { renderer } = this.pipeline;
    this.stats = new StatsPanel(renderer, this.scene, graphicsChip(renderer), () => ({
      tuning: this.tuning, automatic: this.quality === 'auto', loading: this.arriving, size: this.pipeline.size, broken: this.endings.broken,
      place: `${this.mode} ${this.camera.position.toArray().map((v) => v.toFixed(0)).join(' ')} ${this.environment.time}`,
    }));
    this.uiRoot.append(this.stats.element);
  }

  chooseCharacter(id: CharacterId): void {
    this.characterId = id;
    save('character', id);
    this.stage.choose(id, true);
  }

  teleport(x: number, y: number, z: number, yaw = this.mover.yaw): void {
    this.mover.teleport(new Vector3(x, y, z), yaw);
    this.follow.reset(yaw);
    this.character.root.rotation.y = yaw;
    this.handover = null;
    this.pipeline.cut();
  }

  /** Fades out, moves the player to a stop and fades in. */
  travelTo(stop: Stop): void {
    if (this.mode === 'tour') {
      this.tour.go(this.assets.data.stops.indexOf(stop));
      return;
    }
    void this.ui.curtain.through(() => {
      this.placeAtStop(stop);
      this.auto.hold();
      return this.placeReady();
    });
  }

  dispose(): void {
    this.traffic?.dispose();
    this.sound.dispose();
    this.disposed = true;
    this.stop();
    this.abort.abort();
    this.input.dispose();
    this.npcs.dispose();
    this.closeFaces.dispose();
    this.events.dispose();
    this.stage.dispose();
    this.campus.dispose();
    for (const c of Object.values(this.assets.characters)) c.dispose();
    for (const c of this.crowd) c.dispose();
    this.hair?.dispose();
    this.still.dispose();
    this.rain.dispose();
    this.smallLife.dispose();
    this.environment.dispose();
    this.warmer.dispose();
    this.pipeline.dispose();
  }

  /* Modes ----------------------------------------------------------------- */

  enterStart(): void {
    // On arrival nothing has focus yet, and taking it would skip the page's heading for screen readers.
    const returning = this.mode !== 'start';
    this.leaveTour();
    this.mode = 'start';
    this.closePanel();
    this.ui.hud.show(false);
    this.handover = null;
    this.stage.reset();
    this.stage.choose(this.characterId, false);
    this.ui.start.show(this.characterId, returning);
    this.input.release();
  }

  enterWalk(): void {
    const { yaw } = this.assets.data.spawn;
    this.mode = 'walk';
    this.ui.start.hide();
    this.character = this.stage.take();
    this.mover.teleport(this.character.root.position, yaw);
    this.follow.reset(yaw);
    this.handOver();
    this.showWalkHud();
  }

  enterTour(): void {
    if (this.assets.data.stops.length === 0) return;
    this.closePanel();
    this.mode = 'tour';
    this.ui.start.hide();
    this.character = this.stage.take();
    this.character.root.visible = false;
    this.handover = null;
    this.ui.hud.show(true);
    this.ui.hud.setTour(true);
    this.joystick.reset();
    this.tour.start();
    this.ui.panel.focusControls();
  }

  exitTour(): void {
    if (this.mode !== 'tour') return;
    const { stop } = this.tour;
    this.leaveTour();
    this.mode = 'walk';
    this.ui.panel.hide();
    this.placeAtStop(stop);
    this.handOver();
    this.showWalkHud();
  }

  private leaveTour(): void {
    this.flight = null;
    this.still.hide();
    this.ui.curtain.cancel();
    this.ui.hud.setTour(false);
  }

  private showWalkHud(): void {
    this.ui.hud.show(true);
    this.ui.hud.setTour(false);
    this.hudTimer = 0;
    document.getElementById('view')?.focus({ preventScroll: true });
  }

  private placeAtStop(stop: Stop): void {
    const [x, y, z] = stop.position;
    const [tx, , tz] = stop.camera.target;
    this.teleport(x, y, z, yawOf(tx - x, tz - z));
    this.character.root.visible = true;
    this.hudTimer = 0;
  }

  /** Eases the camera from where it is to the follow view, instead of jumping there. */
  private handOver(): void {
    if (this.reducedMotion.matches) return;
    this.handover = { position: this.camera.position.clone(), rotation: this.camera.quaternion.clone(), t: 0 };
  }

  /* Per frame ------------------------------------------------------------- */

  private frame(now: number): void {
    const elapsed = now - this.lastFrame;
    this.lastFrame = now;
    if (elapsed <= 0) return;
    this.fps += (1000 / elapsed - this.fps) * 0.1;
    if (this.quality === 'auto' && this.auto.sample(elapsed, this.arriving)) {
      this.applyQuality();
      save('found', { chip: graphicsChip(this.pipeline.renderer), tuning: this.auto.tuning } satisfies Found);
    }
    const began = performance.now();
    this.advance(Math.min(elapsed / 1000, MAX_FRAME));
    this.draw();
    this.stats?.frame(began, elapsed);
  }

  private updateStart(dt: number): void {
    this.input.takeLook(dt);
    this.stage.update(dt);
    // Frame both students from head to foot in the part of the view the panel leaves free.
    const free = this.freeArea();
    const tan = Math.tan((FOV * Math.PI) / 360);
    const byHeight = STAGE_FRAME_HEIGHT / (2 * tan * free.height);
    const byWidth = 1.9 / (2 * tan * this.camera.aspect * free.width);
    const wanted = clamp(Math.max(byHeight, byWidth), 2.6, 8) + 0.35;
    if (Math.abs(wanted - this.stageDistance) > 0.05) this.aimStage(wanted);
    this.stageEye(this.stageYaw, this.stageReach, this.camera.position);
    this.camera.lookAt(this.spawn.x, this.spawn.y + 0.92, this.spawn.z);
    this.focus.copy(this.spawn);
    this.chest.copy(this.spawn).setY(this.spawn.y + 1);
  }

  private stageEye(yaw: number, distance: number, out: Vector3): Vector3 {
    this.ahead.set(-Math.sin(yaw), 0.04, -Math.cos(yaw)).normalize();
    return out.set(this.spawn.x, this.spawn.y + 1.25, this.spawn.z).addScaledVector(this.ahead, distance);
  }

  /**
   * Finds room for the camera that looks at the students. It prefers the view along the spawn
   * direction, and turns away from it only as far as walls require.
   */
  private aimStage(wanted: number): void {
    this.stageDistance = wanted;
    this.stageReach = 0;
    const from = new Vector3(this.spawn.x, this.spawn.y + 1.25, this.spawn.z);
    for (let i = 0; i < 18; i++) {
      const yaw = this.assets.data.spawn.yaw + Math.ceil(i / 2) * (i % 2 ? 1 : -1) * (Math.PI / 9);
      this.stageEye(yaw, 0, this.chest);
      const reach = Math.min(wanted, this.campus.collision.distance(from, this.ahead, wanted + 0.3) - 0.3);
      if (reach <= this.stageReach + 0.01) continue;
      this.stageReach = reach;
      this.stageYaw = yaw;
      if (reach >= wanted - 0.01) break;
    }
    this.stage.face(this.stageYaw);
  }

  private updateWalk(dt: number): void {
    const { mover, follow, character } = this;
    const look = this.input.takeLook(dt);
    follow.look(look.x, look.y);
    follow.zoomBy(look.zoom);
    const wish = this.input.move();
    const sin = Math.sin(follow.yaw);
    const cos = Math.cos(follow.yaw);
    mover.update(dt, sin * wish.y - cos * wish.x, cos * wish.y + sin * wish.x, wish.run);
    this.events.makeRoom(mover.position);
    this.traffic?.makeRoom(mover.position);
    if (!this.reducedMotion.matches) follow.trail(dt, mover.yaw, mover.speed);

    const { root } = character;
    root.position.set(mover.position.x, mover.visualY, mover.position.z);
    root.rotation.y = turnToward(root.rotation.y, mover.yaw, 24, 12, dt);
    character.update(dt, mover.speed);
    follow.update(dt, root.position, this.campus.interiors.blend);
    root.visible = follow.distance > HIDE_CHARACTER_DISTANCE;
    this.blendHandover(dt);

    this.walked += mover.speed * dt;
    if (this.walked > 4) this.ui.hud.hideHint();
    this.chest.copy(root.position).setY(root.position.y + 1);
    this.focusAhead(root.position, 0.4);
    this.updatePlaces();
    this.hudTimer -= dt;
    if (this.hudTimer <= 0) {
      this.hudTimer = 0.08;
      this.updateHud();
    }
  }

  private updateTour(dt: number): void {
    const look = this.input.takeLook(dt);
    if (!this.tour.travelling) this.lookAround(dt, look.x, look.y);
    else if (this.flight && !this.tour.paused) {
      if (this.flight.update(dt, this.camera)) {
        this.flight = null;
        this.arriveTour();
      }
    }
    if (!this.dialogOpen) this.tour.update(dt);
    this.ui.panel.setProgress(this.tour.progress);
    this.chest.copy(this.camera.position);
    this.focusAhead(this.camera.position, 0.6);
  }

  private lookAround(dt: number, x: number, y: number): void {
    const g = this.glance;
    const sway = (): number => 0.09 * Math.sin(g.pan * 0.2);
    if (x !== 0 || y !== 0) {
      if (!g.own) g.yaw += sway();
      g.own = true;
      g.yaw -= x;
      g.pitch = clamp(g.pitch - y, -1.3, 1.3);
      this.tour.linger(10);
    } else if (!this.tour.paused && !this.reducedMotion.matches) {
      g.pan += dt;
    }
    // Somebody holds this camera as well. `pan` stays 0 for people who ask for less motion.
    const [dip, turn, roll] = swayAt(g.pan, 0, 0.45 * Math.min(1, g.pan), 0);
    this.camera.rotation.set(g.pitch + dip, (g.own ? g.yaw : g.yaw + sway()) + turn, roll, 'YXZ');
  }

  private updateWorld(dt: number): void {
    const { campus, environment, camera } = this;
    this.still.update(dt, camera.position);
    campus.interiors.update(dt, this.chest);
    const { shadowSize, shadowRange } = this.settings;
    // Tour views look across the campus, so their shadows reach further and are a little softer.
    this.weather(dt);
    environment.setShadow(shadowSize, this.mode === 'tour' ? shadowRange * 1.35 : shadowRange);
    environment.update(dt, this.focus, camera.position);
    this.restShadows(environment.center, environment.up);
    environment.reach.follow(camera, environment.right, environment.up);
    campus.update(dt, this.chest, camera, environment, environment.state.night, environment.fog.color, this.mode === 'walk' ? this.mover.position : null);
    const player = this.mode === 'walk' ? this.mover.position : null;
    this.npcs.update(dt, player, camera.position, environment.reach);
    this.events.update(dt, camera, environment, player);
    this.closeFaces.update(dt, camera, this.pipeline.drawnHeight, () => this.facesNear());
    this.traffic?.update(dt, camera, environment.state.night, player, this.npcs.root.children);
    this.smallLife.update(dt, {
      camera, visitor: this.mode === 'walk' ? this.mover.position : this.foot.copy(camera.position).setY(camera.position.y - 1.6), people: this.npcs.root.children, vehicles: this.traffic?.drivers.vehicles ?? [],
      lamps: this.lampsAround, night: environment.state.night, rain: this.rain.share, indoors: campus.interiors.current !== null, pixels: this.pipeline.renderer.domElement.height,
    });
    if (this.mode !== 'start') this.hear(dt);
  }

  /** Far below the campus no sun gets in, so the shadow of the roof that keeps it out is drawn only once for each place. */
  private restShadows(center: Vector3, up: Vector3): void {
    const { shadowMap } = this.pipeline.renderer;
    const { map } = this.environment.sun.shadow;
    const deep = this.camera.position.y < UNDERGROUND && this.arriving === false;
    if (!deep || this.roof?.map !== map || this.roof.center.distanceTo(center) > 1 || this.roof.up.distanceTo(up) > 1e-3) shadowMap.needsUpdate = true;
    shadowMap.autoUpdate = !deep;
    if (deep && shadowMap.needsUpdate) this.roof = { map, center: center.clone(), up: up.clone() };
    if (!deep) this.roof = null;
  }

  /** Clouds move in before the first drops fall, and the ground takes a while to get wet and longer to dry. */
  private weather(dt: number): void {
    const { rain, environment, camera } = this;
    const aim = this.ground === 'dry' ? 0 : 1;
    this.wet += Math.max(-dt / 9, Math.min(dt / 5, aim - this.wet));
    this.campus.materials.setWet(this.wet, rain.share, this.clock);
    rain.update(dt, camera, environment.fog.color);
    environment.setStorm(rain.share, rain.flash);
    const raining = rain.share > 0.3 ? this.openSky : null;
    this.npcs.raining = this.events.raining = raining;
    const { x, z } = this.mover.position;
    const inside = this.campus.interiors.current !== null;
    const wet = !inside && (raining?.(x, z) ?? false);
    this.cover = this.mode !== 'walk' || inside || !raining ? null : wet ? 'umbrella' : 'tent';
    if (this.mode === 'walk') this.character.shelter(wet, (mesh) => this.assets.light.stand(mesh, true));
    this.sound.setRain(rain.share);
  }

  private hear(dt: number): void {
    const walking = this.mode === 'walk';
    const { x, y, z } = walking ? this.mover.position : this.camera.position;
    this.camera.getWorldDirection(this.ahead);
    this.sound.update(dt, {
      position: { x, y: walking ? y : y - 1.6, z },
      yaw: yawOf(this.ahead.x, this.ahead.z),
      speed: walking ? this.mover.speed : 0,
      grounded: this.mover.grounded,
      night: this.environment.state.night,
      inside: this.campus.interiors.current?.name ?? null,
      stride: this.character.stride,
      vehicles: this.traffic?.drivers.vehicles,
      clock: (id) => this.events.clock(id),
      gust: gustAt(x, z, this.clock),
      birds: this.smallLife.flock,
      takeOff: this.smallLife.takeOff,
      wet: this.wet,
      cover: this.cover,
      walkers: this.npcs.walkers,
    });
    this.ui.hud.setWaiting(this.sound.waiting);
  }

  /** Shadows are worth most in front of the camera, so the shadow area is centred there. */
  private focusAhead(from: Vector3, share: number): void {
    this.camera.getWorldDirection(this.ahead).setY(0);
    if (this.ahead.lengthSq() > 1e-6) this.ahead.normalize();
    this.focus.copy(from).addScaledVector(this.ahead, this.settings.shadowRange * share);
    this.focus.y = this.mover.position.y;
  }

  private blendHandover(dt: number): void {
    const h = this.handover;
    if (!h) return;
    h.t += dt / HANDOVER_SECONDS;
    const t = smootherstep(h.t);
    this.camera.position.lerpVectors(h.position, this.camera.position, t);
    this.camera.quaternion.slerpQuaternions(h.rotation, this.camera.quaternion, t);
    if (h.t >= 1) this.handover = null;
  }

  /* Places ---------------------------------------------------------------- */

  private updatePlaces(): void {
    const { x, y, z } = this.mover.position;
    this.currentPortal = this.assets.data.portals.find(({ position: [px, py, pz], radius }) => Math.hypot(px - x, pz - z) < radius && Math.abs(py - y) < 2) ?? null;
    // A margin on the way out stops the prompt from flickering at the edge of a stop.
    const stays = this.currentStop && this.discovery.stopAt(x, y, z, 1.5) === this.currentStop;
    const stop = stays ? this.currentStop : this.discovery.stopAt(x, y, z);
    if (stop === this.currentStop) return;
    this.currentStop = stop;
    this.hudTimer = 0;
    if (!stop) {
      this.closePanel();
      return;
    }
    if (this.ui.panel.isOpen) this.ui.panel.showStop(stop, false);
    const isNew = this.discovery.add(stop.id);
    const count = `${this.discovery.found.size} of ${this.assets.data.stops.length} visited`;
    if (isNew) this.ui.hud.say(count);
    this.ui.announce(`You have reached ${stop.title}.${isNew ? ` ${count}.` : ''} Press E to read about it.`);
  }

  private updateHud(): void {
    const { x, z } = this.mover.position;
    const { hud, panel, minimap } = this.ui;
    const target = this.currentStop ?? this.discovery.next(x, z);
    if (target) {
      const [tx, , tz] = this.wayTo(target);
      const dx = tx - x;
      const dz = tz - z;
      const bearing = this.currentStop ? null : -angleDelta(this.follow.yaw, yawOf(dx, dz));
      hud.setSign(target.title, Math.hypot(dx, dz), bearing);
    } else {
      hud.setSign(null, 0, null);
    }
    if (this.currentPortal) hud.setPrompt(this.currentPortal.label);
    else if (this.currentStop && !panel.isOpen) hud.setPrompt(`Read about ${this.currentStop.title}`);
    else if (!this.currentStop && this.somebodyNear && !this.character.isWaving) hud.setPrompt('Wave hello');
    else hud.setPrompt(null);
    minimap.draw(this.mapState());
  }

  /** Where to walk for a stop: the stop itself, the stairs to its floor, or first the way out of the room. */
  private wayTo(stop: Stop): Vec3 {
    const { portals } = this.assets.data;
    const apart = ([x, y, z]: Vec3, [a, b, c]: Vec3): number => Math.hypot(x - a, (y - b) * 3, z - c);
    const here = this.mover.position.toArray();
    if (apart(here, stop.position) < 40) return stop.position;
    if (this.campus.interiors.current) return portals.find((p) => apart(here, p.position) < 40)?.position ?? stop.position;
    return portals.find((p) => apart(p.to.position, stop.position) < 16)?.position ?? stop.position;
  }

  private mapState(): MapState {
    const inTour = this.mode === 'tour';
    const { x, z } = inTour ? this.camera.position : this.mover.position;
    this.camera.getWorldDirection(this.ahead);
    return {
      x,
      z,
      yaw: inTour ? yawOf(this.ahead.x, this.ahead.z) : this.mover.yaw,
      discovered: this.discovery.found,
      active: inTour ? this.tour.stop.id : (this.currentStop ?? this.discovery.next(x, z))?.id ?? null,
    };
  }

  private interact(): void {
    if (this.mode !== 'walk') return;
    const { currentPortal } = this;
    if (currentPortal) {
      const { position, yaw } = currentPortal.to;
      this.sound.pass(currentPortal.label);
      void this.ui.curtain.through(() => {
        this.teleport(...position, yaw);
        this.auto.hold();
        return this.placeReady();
      });
      return;
    }
    if (this.ui.panel.isOpen) return this.closePanel();
    if (this.currentStop) {
      this.ui.panel.showStop(this.currentStop, true);
      this.updateHud();
      return;
    }
    if (!this.somebodyNear) return;
    this.npcs.greet(this.npcs.nearestTo(this.mover.position));
    this.events.greet(this.mover.position);
    this.character.wave();
  }

  private get somebodyNear(): boolean {
    return this.npcs.nearestTo(this.mover.position) >= 0 || this.events.isNear(this.mover.position);
  }

  private closePanel(): void {
    if (!this.ui.panel.isOpen) return;
    const hadFocus = this.ui.panel.element.contains(document.activeElement);
    this.ui.panel.hide();
    this.hudTimer = 0;
    if (hadFocus) document.getElementById('view')?.focus({ preventScroll: true });
  }

  /* Tour ------------------------------------------------------------------ */

  private travelTour(): void {
    const { stop } = this.tour;
    const view = viewFrom(stop.camera);
    this.flight = null;
    this.still.hide();
    if (this.stills && stop.render) void this.still.preload(stop.render).catch(() => undefined);
    this.ui.curtain.cancel();
    this.ui.announce(`Stop ${this.tour.index + 1} of ${this.assets.data.stops.length}: ${stop.title}. ${stop.body}`);
    if (!this.reducedMotion.matches) {
      const from = { position: this.camera.position.clone(), rotation: this.camera.quaternion.clone() };
      this.flight = Flight.plan(from, view, this.campus.collision);
    }
    if (!this.flight) {
      void this.ui.curtain.through(() => {
        if (this.mode !== 'tour' || this.tour.stop !== stop) return;
        this.camera.position.copy(view.position);
        this.camera.quaternion.copy(view.rotation);
        this.pipeline.cut();
        const ready = this.placeReady();
        if (!ready) return this.arriveTour();
        // The time at the stop counts from when there is something to see.
        return ready.then(() => {
          if (this.mode === 'tour' && this.tour.stop === stop) this.arriveTour();
        });
      });
    }
  }

  private arriveTour(): void {
    this.discovery.add(this.tour.stop.id);
    this.tour.arrived();
    this.auto.hold();
    const { x, y } = new Euler().setFromQuaternion(this.camera.quaternion, 'YXZ');
    Object.assign(this.glance, { yaw: y, pitch: x, pan: 0, own: false });
    this.showStill();
  }

  /** Puts the traced picture of the stop over the live scene. The pictures were made in morning light. */
  private showStill(): void {
    if (this.mode !== 'tour' || this.tour.travelling) return;
    const { render, camera } = this.tour.stop;
    if (render && this.stills && this.environment.time === 'morning' && this.ground === 'dry') this.still.show(render, viewFrom(camera).rotation);
    else this.still.hide();
  }

  private setStills(on: boolean): void {
    this.stills = on;
    save('stills', on);
    this.showStill();
    this.showTourPanel();
  }

  private showTourPanel(): void {
    if (this.mode !== 'tour') return;
    this.ui.panel.showTour(this.tour.stop, this.tour.index, this.assets.data.stops.length, this.tour.paused, this.stills);
  }

  /* View framing ---------------------------------------------------------- */

  /** The share of the view that no panel covers, and the centre of that part in CSS pixels. */
  private freeArea(): { width: number; height: number; x: number; y: number } {
    const w = window.innerWidth;
    const hh = window.innerHeight;
    const panel = this.mode === 'start' ? this.ui.start.element.firstElementChild : this.ui.panel.element;
    const box = panel?.getBoundingClientRect();
    if (!box || box.width === 0) return { width: 1, height: 1, x: 0, y: 0 };
    if (box.width > w * 0.9) return { width: 1, height: box.top / hh, x: 0, y: (box.top - hh) / 2 };
    if (box.height > hh * 0.9) return { width: (w - box.right) / w, height: 1, x: box.right / 2, y: 0 };
    // The tour sign covers one corner, so its views move over by part of the sign's width.
    return { width: 1, height: 1, x: this.mode === 'tour' ? box.right * 0.3 : 0, y: 0 };
  }

  /** Slides the picture so its subject sits in the middle of the free area. */
  private updateShift(dt: number): void {
    const free = this.freeArea();
    const k = this.mode === 'start' || this.reducedMotion.matches ? 1 : damp(4, dt);
    this.shift.x += (free.x - this.shift.x) * k;
    this.shift.y += (free.y - this.shift.y) * k;
    const { x, y } = this.shift;
    if (Math.abs(x) < 0.5 && Math.abs(y) < 0.5) {
      if (this.camera.view?.enabled) this.camera.clearViewOffset();
      return;
    }
    const w = window.innerWidth;
    const hh = window.innerHeight;
    this.camera.setViewOffset(w, hh, -x, -y, w, hh);
  }

  /* Setup ----------------------------------------------------------------- */

  private act(action: Action): void {
    if (this.mode === 'start') return;
    if (action === 'map') this.ui.map.open();
    else if (action === 'help') this.ui.help.open();
    else if (action === 'time') this.cycleTime();
    else if (action === 'interact') this.interact();
    else if (action === 'wave' && this.mode === 'walk') this.character.wave();
    else if (action === 'close') {
      if (this.mode === 'tour') this.exitTour();
      else this.closePanel();
    }
  }

  private cycleTime(): void {
    const next = TIMES[(TIMES.indexOf(this.environment.time) + 1) % TIMES.length];
    this.setTime(next);
    this.ui.announce(`Time of day: ${{ morning: 'morning', golden: 'golden hour', night: 'night' }[next]}`);
  }

  private setAlwaysRun(on: boolean): void {
    this.input.runToggle = on;
    this.ui.hud.setRun(on);
    save('run', on);
  }

  private applyQuality(): void {
    const { level, scale } = this.tuning;
    const { settings } = this;
    this.pipeline.configure(settings, scale);
    if (this.applied === settings) {
      // Only the sharpness is another.
      this.auto.hold();
      this.syncSettings();
      if (this.complete) this.prepareNext();
      return;
    }
    this.applied = settings;
    this.campus.lights.setCount(settings.lampLights);
    this.campus.grass.configure(settings.grassDensity, settings.grassRadius);
    this.campus.litter.configure(settings.litterReach);
    this.campus.materials.setQuality(level);
    skinFine.value = level === 'low' ? 0 : 1;
    this.rain.setQuality(level);
    this.campus.props.detail = settings.propDetail;
    this.campus.parts.detail = 0.3 + 0.7 * settings.propDetail;
    this.npcs.setRange(settings.crowdRange, settings.crowdShadows);
    this.events.range = settings.crowdRange;
    this.events.fullRange = settings.crowdFull;
    this.events.shadows = settings.crowdShadows > 0;
    if (this.traffic) this.traffic.detail = settings.propDetail;
    this.auto.hold();
    this.syncSettings();
    if (this.complete) this.prepareNext();
  }

  /** Builds what the next better quality needs, in a quiet moment. */
  private prepareNext(): void {
    const next = this.quality === 'auto' ? this.auto.next : null;
    if (next) window.setTimeout(() => !this.disposed && void this.pipeline.prepare(settingsOf(next, smallMemory())), 1500);
  }

  private syncSettings(): void {
    this.ui.settings.set(
      { time: this.environment.time, ground: this.ground, quality: this.quality, alwaysRun: this.input.runToggle, pointerLock: this.input.pointerLock, sound: this.soundOn, volume: this.volume, music: this.musicOn, musicVolume: this.musicVolume, speed: this.showSpeed },
      this.tuning.level,
    );
  }

  /** Something can be heard, as far as the settings go. */
  private get audible(): boolean {
    return !this.muted && (this.soundOn || this.musicOn);
  }

  private applySound(): void {
    this.sound.setVolume(!this.muted && this.soundOn ? this.volume : 0);
    this.sound.setMusic(!this.muted && this.musicOn ? this.musicVolume : 0);
  }

  /** Whoever turns something up in the settings wants to hear it. */
  private unmute(on: boolean): void {
    if (on) this.muted = false;
    this.applySound();
    this.ui.hud.setSound(this.audible);
  }

  /** The loudspeaker button. */
  private toggleSound(): void {
    if (this.audible) this.muted = true;
    else {
      this.muted = false;
      if (!this.soundOn && !this.musicOn) {
        // Both were off in the settings. The button brings back the campus.
        this.soundOn = true;
        save('sound', true);
      }
    }
    this.applySound();
    this.ui.hud.setSound(this.audible);
    this.ui.hud.say(this.audible ? 'Sound on' : 'Sound off');
    if (this.audible) this.sound.greet();
  }

  private createUi(root: HTMLElement): Ui {
    return new Ui(root, this.assets.data, this.assets.base, this.joystick.element, {
      mapState: () => this.mapState(),
      onCharacter: (id) => this.chooseCharacter(id),
      onWalk: () => this.enterWalk(),
      onTour: () => this.enterTour(),
      onTravel: (stop) => this.travelTo(stop),
      onPanelClose: () => (this.mode === 'tour' ? this.exitTour() : this.closePanel()),
      onPrevious: () => this.tour.previous(),
      onNext: () => this.tour.next(),
      onPause: () => this.tour.togglePause(),
      onStills: () => this.setStills(!this.stills),
      onTime: () => this.cycleTime(),
      onSetTime: (time) => this.setTime(time),
      onGround: (ground) => this.setGround(ground),
      onQuality: (quality) => this.setQuality(quality),
      onMute: () => this.toggleSound(),
      onSound: (on) => {
        this.soundOn = on;
        save('sound', on);
        this.unmute(on);
      },
      onVolume: (volume) => {
        this.volume = volume;
        save('volume', volume);
        this.unmute(this.soundOn);
      },
      onMusic: (on) => {
        this.musicOn = on;
        save('music', on);
        this.unmute(on);
      },
      onMusicVolume: (volume) => {
        this.musicVolume = volume;
        save('music-volume', volume);
        this.unmute(this.musicOn);
      },
      onSpeed: (on) => {
        this.setStats(on);
        save('speed', on);
      },
      onAlwaysRun: (on) => this.setAlwaysRun(on),
      onWave: () => this.mode === 'walk' && this.character.wave(),
      onRunToggle: () => this.setAlwaysRun(!this.input.runToggle),
      onPointerLock: (on) => {
        this.input.pointerLock = on;
        save('lock', on);
      },
      onPrompt: () => this.interact(),
      onChangeCharacter: () => this.enterStart(),
      onOpenSettings: () => {
        this.syncSettings();
        this.ui.settings.open();
      },
      onDialog: () => {
        this.sound.hush(this.ui.film?.isOpen ?? false);
        this.input.release();
        this.joystick.reset();
      },
    });
  }

  private listen(canvas: HTMLCanvasElement): void {
    const { signal } = this.abort;
    window.addEventListener('resize', () => this.resize(), { signal });
    document.addEventListener(
      'visibilitychange',
      () => {
        this.paused = document.hidden;
        this.endings.inSight(!document.hidden);
        if (document.hidden) {
          this.stop();
          this.input.release();
          this.joystick.reset();
        } else {
          this.auto.hold();
          this.run();
        }
      },
      { signal },
    );
    window.addEventListener('pagehide', () => this.endings.inSight(false), { signal });
    window.addEventListener('pageshow', () => this.endings.inSight(true), { signal });
    const useTouch = (): void => document.body.classList.add('has-touch');
    if (this.coarse.matches) useTouch();
    window.addEventListener('pointerdown', (e) => e.pointerType === 'touch' && useTouch(), { signal, capture: true });
    canvas.addEventListener('webglcontextrestored', () => {
      // There are no copies of what the graphics card held, so the page starts again and takes the visitor back to the same place.
      const { x, y, z } = this.mover.position;
      if (this.mode === 'walk') leavePlace([x, y, z, this.mover.yaw]);
      location.reload();
    }, { signal });
    canvas.addEventListener('webglcontextlost', () => {
      this.endings.lost();
      this.stop();
    }, { signal });
  }

  private resize(): void {
    const w = window.innerWidth;
    const hh = window.innerHeight;
    // A narrow portrait window keeps a usable width of view by widening the vertical angle.
    this.camera.fov = FOV + clamp((0.75 - w / hh) * 28, 0, 9) * (this.mode === 'start' ? 0 : 1);
    this.camera.aspect = w / hh;
    this.camera.updateProjectionMatrix();
    this.pipeline.resize(w, hh);
    this.hudTimer = 0;
    this.ui.map.refresh();
  }
}
