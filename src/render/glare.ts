import type { Texture, WebGLRenderer } from 'three';
import { buffer, Screen } from './screen';

/** Share of the stray light that comes from each size of blur, from narrow to wide. */
const WEIGHTS = [0.06, 0.3, 0.14, 0.2, 0.15, 0.15];

const SHRINK = /* glsl */ `
uniform sampler2D tFrom;
uniform vec2 uStep;
// One point with a colour below nothing would spread as a dark or yellow disc.
vec3 at( vec2 uv ) { return clamp( texture( tFrom, uv ).rgb, 0.0, 12.0 ); }
void main() {
  vec3 c = at( vUv + uStep ) + at( vUv - uStep ) + at( vUv + vec2( uStep.x, - uStep.y ) ) + at( vUv + vec2( - uStep.x, uStep.y ) );
  outColor = vec4( c * 0.25, 1.0 );
}`;

const GROW = /* glsl */ `
uniform sampler2D tOwn, tWide;
uniform vec2 uStep;
uniform float uOwn, uWide;
void main() {
  vec3 c = texture( tWide, vUv ).rgb * 4.0;
  c += ( texture( tWide, vUv + vec2( uStep.x, 0.0 ) ).rgb + texture( tWide, vUv - vec2( uStep.x, 0.0 ) ).rgb + texture( tWide, vUv + vec2( 0.0, uStep.y ) ).rgb + texture( tWide, vUv - vec2( 0.0, uStep.y ) ).rgb ) * 2.0;
  c += texture( tWide, vUv + uStep ).rgb + texture( tWide, vUv - uStep ).rgb + texture( tWide, vUv + vec2( uStep.x, - uStep.y ) ).rgb + texture( tWide, vUv + vec2( - uStep.x, uStep.y ) ).rgb;
  outColor = vec4( texture( tOwn, vUv ).rgb * uOwn + c * uWide / 16.0, 1.0 );
}`;

/** Light that strays in the lens: the picture blurred over six sizes. Its smaller sizes also feed the light meter. */
export class Glare {
  private readonly down = WEIGHTS.map(() => buffer());
  private readonly up = WEIGHTS.slice(1).map(() => buffer());
  private readonly shrink = new Screen('glare-shrink', SHRINK, { tFrom: null, uStep: [0, 0] });
  private readonly grow = new Screen('glare-grow', GROW, { tOwn: null, tWide: null, uStep: [0, 0], uOwn: 1, uWide: 1 });

  /** The picture at a quarter of its width and height. */
  get small(): Texture {
    return this.down[0].texture;
  }

  /** Sum of all sizes. */
  get texture(): Texture {
    return this.up[0].texture;
  }

  setSize(width: number, height: number): void {
    this.down.forEach((t, i) => t.setSize(Math.max(2, Math.ceil(width / 4 / 2 ** i)), Math.max(2, Math.ceil(height / 4 / 2 ** i))));
    this.up.forEach((t, i) => t.setSize(this.down[i].width, this.down[i].height));
  }

  render(renderer: WebGLRenderer, scene: Texture, width: number, height: number): void {
    const s = this.shrink.uniforms;
    let [from, w, h] = [scene, width, height];
    this.down.forEach((to, i) => {
      s.tFrom.value = from;
      // The first step skips a size: four smooth reads cover four by four pixels.
      s.uStep.value = [(i === 0 ? 1 : 0.5) / w, (i === 0 ? 1 : 0.5) / h];
      this.shrink.draw(renderer, to);
      [from, w, h] = [to.texture, to.width, to.height];
    });
    const g = this.grow.uniforms;
    for (let i = this.up.length - 1; i >= 0; i--) {
      const last = i === this.up.length - 1;
      const wide = last ? this.down[i + 1] : this.up[i + 1];
      g.tOwn.value = this.down[i].texture;
      g.tWide.value = wide.texture;
      g.uStep.value = [1 / wide.width, 1 / wide.height];
      g.uOwn.value = WEIGHTS[i];
      g.uWide.value = last ? WEIGHTS[i + 1] : 1;
      this.grow.draw(renderer, this.up[i]);
    }
  }

  dispose(): void {
    [...this.down, ...this.up].forEach((t) => t.dispose());
    this.shrink.dispose();
    this.grow.dispose();
  }
}
