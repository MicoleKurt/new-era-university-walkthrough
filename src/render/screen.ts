import { BufferGeometry, GLSL3, HalfFloatType, type IUniform, LinearFilter, Mesh, NoColorSpace, type PixelFormat, RawShaderMaterial, RGBAFormat, type TextureDataType, type WebGLRenderer, WebGLRenderTarget } from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const VERTEX = /* glsl */ `
in vec3 position;
in vec2 uv;
out vec2 vUv;
void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;

const HEAD = /* glsl */ `
precision highp float;
precision highp sampler2D;
in vec2 vUv;
layout(location = 0) out vec4 outColor;
`;

const NOTHING = new BufferGeometry();

/** One full-screen step of the camera: a fragment shader with its uniforms. */
export class Screen {
  readonly uniforms: Record<string, IUniform>;
  private readonly material: RawShaderMaterial;
  private readonly quad: FullScreenQuad;

  constructor(name: string, fragment: string, uniforms: Record<string, unknown>, defines: Record<string, string | number> = {}) {
    this.uniforms = Object.fromEntries(Object.entries(uniforms).map(([key, value]) => [key, { value }]));
    this.material = new RawShaderMaterial({
      name, defines, uniforms: this.uniforms, glslVersion: GLSL3, vertexShader: VERTEX, fragmentShader: HEAD + fragment, depthTest: false, depthWrite: false, toneMapped: false,
    });
    this.quad = new FullScreenQuad(this.material);
  }

  draw(renderer: WebGLRenderer, target: WebGLRenderTarget | null): void {
    renderer.setRenderTarget(target);
    this.quad.render(renderer);
  }

  /** Something to build the shader with ahead of time. */
  mesh(): Mesh {
    return new Mesh(NOTHING, this.material);
  }

  dispose(): void {
    this.material.dispose();
    this.quad.dispose();
  }
}

/** A plain picture between two steps: no depth, no samples, smooth reading. */
export const buffer = (type: TextureDataType = HalfFloatType, format: PixelFormat = RGBAFormat): WebGLRenderTarget =>
  new WebGLRenderTarget(1, 1, { type, format, colorSpace: NoColorSpace, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, generateMipmaps: false });
