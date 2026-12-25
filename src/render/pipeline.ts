import {
  AgXToneMapping,
  DepthTexture,
  HalfFloatType,
  PCFShadowMap,
  type PerspectiveCamera,
  type Scene,
  SRGBColorSpace,
  UnsignedIntType,
  Vector2,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import type { QualitySettings } from '../core/quality';
import { GradePass } from './grade';
import { GtaoPass } from './gtao';

export const createRenderer = (canvas: HTMLCanvasElement): WebGLRenderer =>
  new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });

/** Name of the graphics chip, as far as the browser tells it. */
export function graphicsChip(renderer: WebGLRenderer): string {
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  return String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '');
}

/** Owns the WebGL renderer and the post-processing chain for the current quality. */
export class Pipeline {
  private composer: EffectComposer | null = null;
  private bloom: UnrealBloomPass | null = null;
  private grade: GradePass | null = null;
  private occlusion: GtaoPass | null = null;
  private stillGrain = false;
  private settings: QualitySettings | null = null;
  private scale = 1;
  private width = 1;
  private height = 1;

  constructor(
    readonly renderer: WebGLRenderer,
    private readonly scene: Scene,
    private readonly camera: PerspectiveCamera,
  ) {
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.toneMapping = AgXToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    // Post-processing renders several times per frame. Count them together.
    this.renderer.info.autoReset = false;
  }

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
    this.renderer.info.reset();
    if (this.occlusion) this.occlusion.enabled = still < 0.5;
    this.renderer.toneMappingExposure = exposure;
    if (this.bloom) this.bloom.strength = 0.07 + night * 0.3;
    if (this.composer) this.composer.render();
    else this.renderer.render(this.scene, this.camera);
  }

  /** Sets the exposure for a new place at once instead of easing to it. */
  cut(): void {
    this.grade?.meter.snap();
  }

  /** Stops the film grain from moving, for people who ask for less motion. */
  calm(still: boolean): void {
    this.stillGrain = still;
    if (this.grade) this.grade.still = still;
  }

  rebuild(): void {
    const s = this.settings;
    if (!s) return;
    this.disposeComposer();
    const target = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4 });
    if (s.ao) target.depthTexture = new DepthTexture(1, 1, UnsignedIntType);
    const composer = new EffectComposer(this.renderer, target);
    composer.addPass(new RenderPass(this.scene, this.camera));
    if (s.ao) {
      this.occlusion = new GtaoPass(this.camera);
      composer.addPass(this.occlusion);
    }
    if (s.bloom) {
      this.bloom = new UnrealBloomPass(new Vector2(256, 256), 0.1, 0.55, 2.4);
      // One tiny reflection of the sun must not fill half the picture with glare.
      this.bloom.materialHighPassFilter.fragmentShader = this.bloom.materialHighPassFilter.fragmentShader.replace('65504.0', '12.0');
      composer.addPass(this.bloom);
    }
    this.grade = new GradePass();
    this.grade.still = this.stillGrain;
    composer.addPass(this.grade);
    this.composer = composer;
    this.applySize();
  }

  dispose(): void {
    this.disposeComposer();
    this.renderer.dispose();
  }

  private applySize(): void {
    if (!this.settings) return;
    // The canvas has the screen's own resolution. The scene may be drawn smaller, and the last pass scales it up.
    const screen = Math.min(window.devicePixelRatio || 1, 2);
    this.renderer.setPixelRatio(screen);
    this.renderer.setSize(this.width, this.height, false);
    this.composer?.setPixelRatio(Math.min(screen, this.settings.pixelRatio) * this.scale);
    this.composer?.setSize(this.width, this.height);
  }

  private disposeComposer(): void {
    for (const pass of this.composer?.passes ?? []) pass.dispose();
    this.composer?.dispose();
    this.composer = null;
    this.bloom = null;
    this.grade = null;
    this.occlusion = null;
  }
}
