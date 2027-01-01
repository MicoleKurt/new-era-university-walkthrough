import {
  DepthTexture,
  Group,
  HalfFloatType,
  LinearSRGBColorSpace,
  NoToneMapping,
  PCFShadowMap,
  type PerspectiveCamera,
  type Scene,
  UnsignedByteType,
  UnsignedIntType,
  type Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { kindOfDevice } from '../core/memory';
import { pictureBytes, type QualitySettings, sharpness } from '../core/quality';
import { windUniforms } from '../world/wind';
import { Areas } from './areas';
import { Finish } from './finish';
import { Glare } from './glare';
import { Grade } from './grade';
import { Occlusion } from './gtao';
import { type Air, Layers } from './layers';
import { LightMeter } from './meter';
import { Motion, type Moving } from './motion';
import { buffer, type Screen } from './screen';
import { Temporal } from './temporal';

/** The canvas only shows the finished picture. Samples and depth belong to the target that the scene is drawn into. */
export function createRenderer(canvas: HTMLCanvasElement): WebGLRenderer {
  const renderer = new WebGLRenderer({ canvas, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
  // Asking for the messages of a shader makes the page wait for the graphics card. Only somebody who writes shaders needs them.
  renderer.debug.checkShaderErrors = import.meta.env.DEV;
  return renderer;
}

/** Reads pictures of high contrast in the packed form of phones, as the chips of iPhones from 2019 on do. */
export function isStrongInHand(renderer: WebGLRenderer): boolean {
  const astc = renderer.getContext().getExtension('WEBGL_compressed_texture_astc') as { getSupportedProfiles?: () => string[] } | null;
  return astc?.getSupportedProfiles?.().includes('hdr') ?? false;
}

/** Name of the graphics chip, as far as the browser tells it. */
export function graphicsChip(renderer: WebGLRenderer): string {
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  return String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '');
}

/**
 * Walking through a door on a sunny day the exposure is wrong by about a quarter of these stops at most, half a second in, because the look
 * of a room fades in over that time. The light meter then takes back about half of it.
 */
const SURPRISE = 5;
/** Share of the way that the exposure catches up in a second, as a rate: two thirds after 0.7 seconds. */
const CATCH_UP = 1.5;

/** Everything that was ever built. */
interface Kept {
  picture?: WebGLRenderTarget;
  large?: WebGLRenderTarget;
  occlusion?: Occlusion;
  glare?: Glare;
  areas?: Areas;
  meter?: LightMeter;
  grade?: Grade;
  temporal?: Temporal;
  layers?: Layers;
  motion?: Motion;
  finish?: Finish;
}

/**
 * Owns the WebGL renderer and works like a camera: the scene's light, contact shadows, stray light in the lens, a light meter, the
 * development into a picture, and last its way onto the canvas, scaled up where the scene was drawn smaller.
 */
export class Pipeline {
  private parts: ReturnType<Pipeline['build']> | null = null;
  private view: WebGLRenderTarget | null = null;
  private kept: Kept = {};
  private settings: QualitySettings | null = null;
  private stillGrain = false;
  private scale = 1;
  private width = 1;
  private height = 1;
  private last = 0;
  private wind = 0;
  /** How far the camera has got used to being indoors, 0 to 1. Unknown after a cut. */
  private used: number | null = null;
  /** Haze and sun of the place, set before each frame. Without it the air is clear. */
  air: Air | null = null;
  /** Who walks with the camera, and what drives by. */
  moving: { player: Vector3 | null; vehicles: readonly Moving[] } = { player: null, vehicles: [] };

  constructor(
    readonly renderer: WebGLRenderer,
    private readonly scene: Scene,
    private readonly camera: PerspectiveCamera,
  ) {
    // The scene is drawn as plain light, and the grade turns it into colours of the screen.
    this.renderer.outputColorSpace = LinearSRGBColorSpace;
    this.renderer.toneMapping = NoToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    // Every frame draws several times. Count them together.
    this.renderer.info.autoReset = false;
  }

  /** A change of scale alone only changes the size of the targets. */
  configure(settings: QualitySettings, scale: number): void {
    const same = this.settings === settings;
    this.settings = settings;
    this.scale = scale;
    if (!same) this.parts = this.build(settings);
    this.applySize();
  }

  /** Builds the shaders of another quality in the background, so that changing to it does not hold up the picture. */
  async prepare(settings: QualitySettings): Promise<void> {
    const { kept } = this;
    const extra = new Group();
    const add = (screens: Screen[]): void => screens.forEach((s) => extra.add(s.mesh()));
    if (settings.ao && !kept.occlusion) {
      add((kept.occlusion = new Occlusion()).screens);
      add([(kept.grade ??= new Grade()).withContact]);
    }
    if (settings.layers && !kept.layers) add((kept.layers = new Layers()).screens);
    if (settings.bloom && !kept.temporal) add((kept.temporal = new Temporal()).screens);
    if (settings.bloom && !kept.motion) add((kept.motion = new Motion()).screens);
    if (extra.children.length > 0) await this.renderer.compileAsync(extra, this.camera);
  }

  resize(width: number, height: number): void {
    this.width = Math.max(1, width);
    this.height = Math.max(1, height);
    this.applySize();
  }

  /**
   * `still`: how far a finished picture covers the scene, 0 to 1. Contact shadows are already in it. `indoors`: how far the camera is in a
   * room, 0 to 1. Rooms are lit here almost as bright as the day outside. A phone comes in from the sun with the wrong exposure: the room
   * is dark for a moment, and on the way out everything is burnt, until it has caught up.
   */
  render(exposure: number, night: number, still = 0, indoors = 0): void {
    const { parts: p, renderer, camera } = this;
    if (!p) return;
    const now = performance.now();
    const dt = Math.min(0.1, (now - this.last) / 1000);
    this.last = now;
    this.used = this.used === null ? indoors : this.used + (indoors - this.used) * (1 - Math.exp(-dt * CATCH_UP));
    exposure *= 2 ** (SURPRISE * (1 - night) * (this.used - indoors));
    const wind = windUniforms.uWindTime.value;
    const blown = Math.min(0.2, Math.max(0, wind - this.wind)) * windUniforms.uWindStrength.value;
    this.wind = wind;
    renderer.info.reset();
    // The matrices the camera has now belong to this frame: three.js would refresh them only while drawing.
    camera.updateMatrixWorld();
    p.temporal?.shake(camera, p.view.width, p.view.height);
    renderer.setRenderTarget(p.view);
    renderer.render(this.scene, camera);
    const contact = p.occlusion && p.view.depthTexture && still < 0.5 ? p.occlusion : null;
    if (contact) contact.render(renderer, p.view.depthTexture!, camera, this.settings?.layers ?? false);
    let scene = p.view.texture;
    if (p.layers && p.view.depthTexture && this.air && still < 0.99) {
      p.layers.render(renderer, scene, p.view.depthTexture, camera, this.air, 1 - still, exposure);
      scene = p.layers.target.texture;
    }
    p.glare.render(renderer, scene, p.view.width, p.view.height);
    p.areas.render(renderer, p.glare.small);
    p.meter.measure(renderer, p.glare.small, dt);
    p.grade.render(
      renderer, p.picture, { scene, meter: p.meter.texture, glare: p.glare.texture, areas: p.areas.texture }, exposure, night,
      contact && { texture: contact.texture, depth: p.view.depthTexture!, size: contact.size, range: [camera.near, camera.far], strength: 0.95, pixel: 2 / (camera.projectionMatrix.elements[5] * p.view.height) },
    );
    if (p.temporal && p.view.depthTexture) {
      p.temporal.steady(camera);
      p.temporal.render(renderer, p.picture, p.view.depthTexture, camera, still >= 0.5, blown);
    }
    let shown = p.temporal?.target ?? p.picture;
    if (p.motion && p.view.depthTexture) {
      if (still > 0 || this.stillGrain) p.motion.cut();
      else shown = p.motion.render(renderer, shown, p.view.depthTexture, camera, dt, this.moving.player, this.moving.vehicles);
    }
    p.finish.render(renderer, shown, p.large, dt, p.temporal !== null);
  }

  /** Points of the canvas and of the scene, each way, and about how many bytes they and all that belongs to them take. */
  get size(): { canvas: [number, number]; scene: [number, number]; bytes: number } {
    const { width, height } = this.renderer.domElement;
    const scene: [number, number] = [this.view?.width ?? 0, this.view?.height ?? 0];
    return { canvas: [width, height], scene, bytes: this.settings ? pictureBytes(width * height, scene[0] * scene[1], this.settings) : 0 };
  }

  /** Sets the exposure for a new place at once instead of easing to it. */
  cut(): void {
    this.used = null;
    this.parts?.meter.snap();
    this.parts?.temporal?.cut();
    this.parts?.motion?.cut();
  }

  /** Stops the film grain from moving and the picture from smearing, for people who ask for less motion. */
  calm(still: boolean): void {
    this.stillGrain = still;
    if (this.parts) this.parts.finish.still = still;
  }

  /** Starts from nothing, after the graphics card has lost everything. */
  rebuild(): void {
    if (!this.settings) return;
    this.release();
    this.parts = this.build(this.settings);
    this.applySize();
  }

  dispose(): void {
    this.release();
    this.renderer.dispose();
  }

  /** Parts stay when the quality changes, or their shaders would have to be built again. What is not in use gives its pictures back. */
  private build(settings: QualitySettings) {
    const { kept } = this;
    this.view?.depthTexture?.dispose();
    this.view?.dispose();
    // Weak devices keep the plain way: 4 samples in a pixel and scaling along edges.
    const temporal = settings.bloom ? (kept.temporal ??= new Temporal()) : null;
    const deep = settings.ao || temporal !== null;
    const view = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4, generateMipmaps: false, resolveDepthBuffer: deep });
    if (deep) view.depthTexture = new DepthTexture(1, 1, UnsignedIntType);
    this.view = view;
    if (!temporal) kept.temporal?.rest();
    if (!temporal) kept.motion?.rest();
    if (!settings.ao) kept.occlusion?.rest();
    if (!settings.layers) kept.layers?.rest();
    const finish = (kept.finish ??= new Finish());
    finish.still = this.stillGrain;
    const parts = {
      view,
      picture: (kept.picture ??= buffer(UnsignedByteType)),
      large: (kept.large ??= buffer(UnsignedByteType)),
      occlusion: settings.ao ? (kept.occlusion ??= new Occlusion()) : null,
      glare: (kept.glare ??= new Glare()),
      areas: (kept.areas ??= new Areas()),
      meter: (kept.meter ??= new LightMeter()),
      grade: (kept.grade ??= new Grade()),
      temporal,
      layers: settings.layers ? (kept.layers ??= new Layers()) : null,
      motion: temporal ? (kept.motion ??= new Motion()) : null,
      finish,
    };
    temporal?.cut();
    parts.motion?.cut();
    return parts;
  }

  private applySize(): void {
    const { settings, parts: p } = this;
    if (!settings) return;
    // The canvas has the screen's own resolution. The scene may be drawn smaller.
    const { screen, share } = sharpness(this.width, this.height, window.devicePixelRatio, settings.pixelRatio, this.scale, kindOfDevice());
    this.renderer.setPixelRatio(screen);
    this.renderer.setSize(this.width, this.height, false);
    if (!p) return;
    const { width, height } = this.renderer.domElement;
    const [w, h] = [width, height].map((v) => Math.max(1, Math.round(v * share)));
    p.view.setSize(w, h);
    p.picture.setSize(w, h);
    p.large.setSize(width, height);
    p.temporal?.setSize(width, height);
    p.motion?.setSize(width, height);
    p.layers?.setSize(w, h);
    p.occlusion?.setSize(w, h);
    p.glare.setSize(w, h);
    p.areas.setSize(w, h);
  }

  private release(): void {
    for (const part of Object.values(this.kept)) part?.dispose();
    this.view?.depthTexture?.dispose();
    this.view?.dispose();
    this.kept = {};
    this.view = null;
    this.parts = null;
  }
}
