import {
  ACESFilmicToneMapping,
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
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import type { QualitySettings } from '../core/quality';
import { GtaoPass } from './gtao';

/** Owns the WebGL renderer and the post-processing chain for the current quality. */
export class Pipeline {
  readonly renderer: WebGLRenderer;
  private composer: EffectComposer | null = null;
  private bloom: UnrealBloomPass | null = null;
  private settings: QualitySettings | null = null;
  private scale = 1;
  private width = 1;
  private height = 1;

  constructor(
    canvas: HTMLCanvasElement,
    private readonly scene: Scene,
    private readonly camera: PerspectiveCamera,
  ) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.toneMapping = ACESFilmicToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    // Post-processing renders several times per frame. Count them together.
    this.renderer.info.autoReset = false;
  }

  configure(settings: QualitySettings, scale: number): void {
    this.settings = settings;
    this.scale = scale;
    this.rebuild();
  }

  resize(width: number, height: number): void {
    this.width = Math.max(1, width);
    this.height = Math.max(1, height);
    this.applySize();
  }

  render(exposure: number, night: number): void {
    this.renderer.info.reset();
    this.renderer.toneMappingExposure = exposure;
    if (this.bloom) this.bloom.strength = 0.045 + night * 0.22;
    if (this.composer) this.composer.render();
    else this.renderer.render(this.scene, this.camera);
  }

  rebuild(): void {
    const s = this.settings;
    if (!s) return;
    this.disposeComposer();
    if (s.composer) {
      const target = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4 });
      if (s.ao) target.depthTexture = new DepthTexture(1, 1, UnsignedIntType);
      const composer = new EffectComposer(this.renderer, target);
      composer.addPass(new RenderPass(this.scene, this.camera));
      if (s.ao) composer.addPass(new GtaoPass(this.camera));
      if (s.bloom) {
        this.bloom = new UnrealBloomPass(new Vector2(256, 256), 0.1, 0.45, 1.6);
        composer.addPass(this.bloom);
      }
      composer.addPass(new OutputPass());
      this.composer = composer;
    }
    this.applySize();
  }

  dispose(): void {
    this.disposeComposer();
    this.renderer.dispose();
  }

  private applySize(): void {
    if (!this.settings) return;
    const ratio = Math.min(window.devicePixelRatio || 1, this.settings.pixelRatio) * this.scale;
    this.renderer.setPixelRatio(ratio);
    this.renderer.setSize(this.width, this.height, false);
    this.composer?.setPixelRatio(ratio);
    this.composer?.setSize(this.width, this.height);
  }

  private disposeComposer(): void {
    for (const pass of this.composer?.passes ?? []) pass.dispose();
    this.composer?.dispose();
    this.composer = null;
    this.bloom = null;
  }
}
