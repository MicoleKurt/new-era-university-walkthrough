import { HalfFloatType, RGFormat, type Texture, type WebGLRenderer } from 'three';
import { buffer, Screen } from './screen';

const WIDTH = 160;

const READ = /* glsl */ `
uniform sampler2D tFrom;
uniform vec2 uStep;
float stops( vec2 at ) { return log2( max( dot( texture( tFrom, at ).rgb, vec3( 0.2126, 0.7152, 0.0722 ) ), 1e-4 ) ); }
void main() {
  vec4 l = vec4( stops( vUv + uStep ), stops( vUv - uStep ), stops( vUv + vec2( uStep.x, - uStep.y ) ), stops( vUv + vec2( - uStep.x, uStep.y ) ) );
  outColor = vec4( dot( l, vec4( 0.25 ) ), dot( l, l ) * 0.25, 0.0, 1.0 );
}`;

const SPREAD = /* glsl */ `
uniform sampler2D tFrom;
uniform vec2 uStep;
void main() {
  vec2 sum = vec2( 0.0 );
  for ( int i = -5; i <= 5; i ++ ) {
    vec2 q = texture( tFrom, vUv + uStep * float( i ) ).rg;
    #ifdef FIT
      float spread = max( q.y - q.x * q.x, 0.0 );
      float a = spread / ( spread + 0.35 );
      q = vec2( a, q.x * ( 1.0 - a ) );
    #endif
    sum += q;
  }
  outColor = vec4( sum / 11.0, 0.0, 1.0 );
}`;

/**
 * How bright whole areas are, without the detail in them. Phones lift areas in the shade by themselves. This finds the areas with a guided
 * filter (He and Sun 2015): brightness of the area = x * brightness of the pixel + y, both in stops, so there are no halos at edges.
 */
export class Areas {
  private readonly targets = [buffer(HalfFloatType, RGFormat), buffer(HalfFloatType, RGFormat)];
  private readonly read = new Screen('areas-read', READ, { tFrom: null, uStep: [0, 0] });
  private readonly spread = new Screen('areas-spread', SPREAD, { tFrom: null, uStep: [0, 0] });
  private readonly fit = new Screen('areas-fit', SPREAD, { tFrom: null, uStep: [0, 0] }, { FIT: 1 });

  get texture(): Texture {
    return this.targets[0].texture;
  }

  setSize(width: number, height: number): void {
    for (const t of this.targets) t.setSize(WIDTH, Math.max(8, Math.round((WIDTH * height) / width)));
  }

  render(renderer: WebGLRenderer, small: Texture): void {
    const [a, b] = this.targets;
    const x = [1 / a.width, 0];
    const y = [0, 1 / a.height];
    this.read.uniforms.tFrom.value = small;
    this.read.uniforms.uStep.value = [0.25 / a.width, 0.25 / a.height];
    this.read.draw(renderer, a);
    for (const [step, direction, from, to] of [[this.spread, x, a, b], [this.spread, y, b, a], [this.fit, x, a, b], [this.spread, y, b, a]] as const) {
      step.uniforms.tFrom.value = from.texture;
      step.uniforms.uStep.value = direction;
      step.draw(renderer, to);
    }
  }

  dispose(): void {
    this.targets.forEach((t) => t.dispose());
    [this.read, this.spread, this.fit].forEach((s) => s.dispose());
  }
}
