import {
  DepthTexture,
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
import type { QualitySettings } from '../core/quality';
import { Areas } from './areas';
import { Finish } from './finish';
import { Glare } from './glare';
import { Grade } from './grade';
import { Occlusion } from './gtao';
import { type Air, Layers } from './layers';
import { LightMeter } from './meter';
import { Motion, type Moving } from './motion';
import { buffer } from './screen';
import { Temporal } from './temporal';

/** The canvas only shows the finished picture. Samples and depth belong to the target that the scene is drawn into. */
export const createRenderer = (canvas: HTMLCanvasElement): WebGLRenderer =>
  new WebGLRenderer({ canvas, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });

/** Name of the graphics chip, as far as the browser tells it. */
export function graphicsChip(renderer: WebGLRenderer): string {
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  return String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '');
}

/**
 * Owns the WebGL renderer and works like a camera: the scene's light, contact shadows, stray light in the lens, a light meter, the
 * development into a picture, and last its way onto the canvas, scaled up where the scene was drawn smaller.
 */
export class Pipeline {
  private parts: ReturnType<Pipeline['build']> | null = null;
  private settings: QualitySettings | null = null;
  private stillGrain = false;
  private scale = 1;
  private width = 1;
  private height = 1;
  private last = 0;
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
    if (same) this.applySize();
    else this.rebuild();
  }

  resize(width: number, height: number): void {
    this.width = Math.max(1, width);
    this.height = Math.max(1, height);
    this.applySize();
  }

  /** `still`: how far a finished picture covers the scene, 0 to 1. Contact shadows are already in it. */
  render(exposure: number, night: number, still = 0): void {
    const { parts: p, renderer, camera } = this;
    if (!p) return;
    const now = performance.now();
    const dt = Math.min(0.1, (now - this.last) / 1000);
    this.last = now;
    renderer.info.reset();
    // The matrices the camera has now belong to this frame: three.js would refresh them only while drawing.
    camera.updateMatrixWorld();
    p.temporal?.shake(camera, p.view.width, p.view.height);
    renderer.setRenderTarget(p.view);
    renderer.render(this.scene, camera);
    const contact = p.occlusion && p.view.depthTexture && still < 0.5 ? p.occlusion : null;
    if (contact) contact.render(renderer, p.view.depthTexture!, camera);
    let scene = p.view.texture;
    if (p.layers && p.view.depthTexture && this.air && still < 0.99) {
      p.layers.render(renderer, scene, p.view.depthTexture, camera, this.air, 1 - still);
      scene = p.layers.target.texture;
    }
    p.glare.render(renderer, scene, p.view.width, p.view.height);
    p.areas.render(renderer, p.glare.small);
    p.meter.measure(renderer, p.glare.small, dt);
    p.grade.render(
      renderer, p.picture, { scene, meter: p.meter.texture, glare: p.glare.texture, areas: p.areas.texture }, exposure, night,
      contact && { texture: contact.texture, depth: p.view.depthTexture!, size: contact.size, range: [camera.near, camera.far], strength: 0.8 },
    );
    if (p.temporal && p.view.depthTexture) {
      p.temporal.steady(camera);
      p.temporal.render(renderer, p.picture, p.view.depthTexture, camera, still >= 0.5);
    }
    let shown = p.temporal?.target ?? p.picture;
    if (p.motion && p.view.depthTexture) {
      if (still > 0 || this.stillGrain) p.motion.cut();
      else shown = p.motion.render(renderer, shown, p.view.depthTexture, camera, dt, this.moving.player, this.moving.vehicles);
    }
    p.finish.render(renderer, shown, p.large, dt, p.temporal !== null);
  }

  /** Sets the exposure for a new place at once instead of easing to it. */
  cut(): void {
    this.parts?.meter.snap();
    this.parts?.temporal?.cut();
    this.parts?.motion?.cut();
  }

  /** Stops the film grain from moving and the picture from smearing, for people who ask for less motion. */
  calm(still: boolean): void {
    this.stillGrain = still;
    if (this.parts) this.parts.finish.still = still;
  }

  rebuild(): void {
    if (!this.settings) return;
    this.release();
    this.parts = this.build(this.settings);
    this.parts.finish.still = this.stillGrain;
    this.applySize();
  }

  dispose(): void {
    this.release();
    this.renderer.dispose();
  }

  private build(settings: QualitySettings) {
    const view = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4, generateMipmaps: false });
    // Weak devices keep the plain way: 4 samples in a pixel and scaling along edges.
    const temporal = settings.bloom ? new Temporal() : null;
    if (settings.ao || temporal) view.depthTexture = new DepthTexture(1, 1, UnsignedIntType);
    return {
      view,
      picture: buffer(UnsignedByteType),
      large: buffer(UnsignedByteType),
      occlusion: settings.ao ? new Occlusion() : null,
      glare: new Glare(),
      areas: new Areas(),
      meter: new LightMeter(),
      grade: new Grade(),
      temporal,
      layers: settings.layers ? new Layers() : null,
      motion: temporal ? new Motion() : null,
      finish: new Finish(),
    };
  }

  private applySize(): void {
    const { settings, parts: p } = this;
    if (!settings) return;
    // The canvas has the screen's own resolution. The scene may be drawn smaller.
    const screen = Math.min(window.devicePixelRatio || 1, 2);
    this.renderer.setPixelRatio(screen);
    this.renderer.setSize(this.width, this.height, false);
    if (!p) return;
    const { width, height } = this.renderer.domElement;
    const share = Math.min(1, settings.pixelRatio / screen) * this.scale;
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
    for (const part of Object.values(this.parts ?? {})) part?.dispose();
    this.parts = null;
  }
}
