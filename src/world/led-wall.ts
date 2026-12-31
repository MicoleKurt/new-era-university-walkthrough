import { BufferGeometry, CanvasTexture, Float32BufferAttribute, type Mesh, MeshBasicMaterial, type Object3D, SRGBColorSpace, Vector3 } from 'three';
import { isMesh } from './scene-utils';

/*
 * The LED wall at the gate. Its slides are drawn once into one picture; the shader changes between them, so nothing is sent to the
 * graphics card while it runs. Photographs show the wall switched off only, so the slides are this program's own.
 */

const COLUMNS = 2;
const ROWS = 3;
/** Seconds for which a slide stays, and for which the next one wipes over it. */
const HOLD = 7;
const WIPE = 0.9;
/** The last two slides are the greetings, by day and by night. */
const SLIDES = 5;

/** Which slide shows, which one comes, and how far it has come. */
export function slideAt(seconds: number, night: boolean): { now: number; next: number; wipe: number } {
  const step = Math.floor(seconds / HOLD);
  const pick = (k: number): number => (k % SLIDES === SLIDES - 1 && night ? SLIDES : k % SLIDES);
  const rest = seconds - step * HOLD;
  const t = Math.max(0, (rest - (HOLD - WIPE)) / WIPE);
  return { now: pick(step), next: pick(step + 1), wipe: t * t * (3 - 2 * t) };
}

export class LedWall {
  readonly mesh: Mesh;
  private readonly material: MeshBasicMaterial;
  private readonly show = { value: new Vector3() };
  private readonly time = { value: 0 };

  /** Takes the screen out of the model, or gives null where there is none. */
  static from(root: Object3D, small: boolean): LedWall | null {
    if (typeof document === 'undefined') return null;
    let screen: Mesh | null = null;
    root.traverse((o) => {
      if (isMesh(o) && !Array.isArray(o.material) && o.material.name === 'led_screen') screen = o;
    });
    const picture = screen && drawSlides(small ? 448 : 704);
    return screen && picture ? new LedWall(screen, picture) : null;
  }

  private constructor(mesh: Mesh, picture: HTMLCanvasElement) {
    this.mesh = mesh;
    const geometry = screenOf(mesh);
    mesh.geometry.dispose();
    mesh.geometry = geometry;
    mesh.removeFromParent();
    mesh.position.set(0, 0, 0);
    mesh.quaternion.identity();
    mesh.scale.set(1, 1, 1);
    mesh.updateMatrix();
    const map = new CanvasTexture(picture);
    map.colorSpace = SRGBColorSpace;
    map.anisotropy = 4;
    this.material = new MeshBasicMaterial({ map, name: 'led_wall' });
    this.material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { uShow: this.show, uLedTime: this.time });
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <map_pars_fragment>', `#include <map_pars_fragment>\nuniform vec3 uShow;\nuniform float uLedTime;\n${SLIDE}`)
        .replace('#include <map_fragment>', PICTURE);
    };
    mesh.material = this.material;
    mesh.castShadow = false;
  }

  update(dt: number, night: number): void {
    this.time.value = (this.time.value + dt) % (HOLD * SLIDES * 20);
    const { now, next, wipe } = slideAt(this.time.value, night > 0.5);
    this.show.value.set(now, next, wipe);
    // By day it has to hold its own against the sun, at night it is turned down.
    this.material.color.setScalar(1.15 + (0.26 - 1.15) * night);
  }

  dispose(): void {
    this.material.map?.dispose();
    this.material.dispose();
    this.mesh.geometry.dispose();
  }
}

/**
 * The screen in metres, with the picture laid over the whole of it. The file keeps places as whole numbers and its own coordinates
 * for the picture, so both are worked out anew.
 */
export function screenOf(mesh: Mesh): BufferGeometry {
  mesh.updateWorldMatrix(true, false);
  const { position, normal } = mesh.geometry.attributes;
  const n = new Vector3().fromBufferAttribute(normal, 0).transformDirection(mesh.matrixWorld);
  const right = new Vector3(0, 1, 0).cross(n).normalize();
  const points = Array.from({ length: position.count }, (_, i) => new Vector3().fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld));
  const share = (list: number[]): number[] => {
    const [low, high] = [Math.min(...list), Math.max(...list)];
    return list.map((x) => (x - low) / (high - low));
  };
  const u = share(points.map((p) => p.dot(right)));
  const v = share(points.map((p) => p.y));
  const out = new BufferGeometry().setFromPoints(points).setIndex(mesh.geometry.index?.clone() ?? null);
  out.setAttribute('normal', new Float32BufferAttribute(points.flatMap(() => n.toArray()), 3));
  out.setAttribute('uv', new Float32BufferAttribute(u.flatMap((x, i) => [x, v[i]]), 2));
  return out;
}

const SLIDE = /* glsl */ `
vec3 ledSlide( vec2 at, float slide ) {
  vec2 cell = vec2( mod( slide, ${COLUMNS}.0 ), ${ROWS - 1}.0 - floor( slide / ${COLUMNS}.0 ) );
  return texture2D( map, ( cell + clamp( at, 0.004, 0.996 ) ) / vec2( ${COLUMNS}.0, ${ROWS}.0 ) ).rgb;
}`;

const PICTURE = /* glsl */ `
{
  vec2 at = vMapUv;
  float slow = 0.5 + 0.5 * sin( uLedTime * 0.22 );
  vec2 near = ( at - 0.5 ) * ( 1.0 - 0.025 * slow ) + 0.5;
  float edge = at.x * 0.8 + at.y * 0.2;
  float come = smoothstep( edge - 0.04, edge + 0.04, uShow.z * 1.12 - 0.06 );
  vec3 led = mix( ledSlide( near, uShow.x ), ledSlide( near, uShow.y ), come );
  // A soft gleam that crosses the picture now and then.
  float gleam = fract( uLedTime * 0.09 ) * 3.0 - 1.0;
  led += led * 0.22 * exp( - pow( ( edge - gleam ) * 7.0, 2.0 ) );
  // Joints between the cabinets, and single lamps for whoever stands close.
  vec2 cabinet = abs( fract( at * vec2( 12.0, 8.0 ) + 0.5 ) - 0.5 );
  vec2 wide = fwidth( at * vec2( 12.0, 8.0 ) );
  vec2 joint = 1.0 - smoothstep( vec2( 0.006 ), vec2( 0.006 ) + wide * 1.2, cabinet );
  led *= 1.0 - 0.16 * max( joint.x, joint.y );
  vec2 lamp = at * vec2( 600.0, 392.0 );
  float close = 1.0 - smoothstep( 0.18, 0.45, max( fwidth( lamp.x ), fwidth( lamp.y ) ) );
  float dot_ = 1.0 - smoothstep( 0.22, 0.46, length( fract( lamp ) - 0.5 ) );
  led *= mix( 1.0, 0.25 + 2.0 * dot_, close );
  diffuseColor.rgb *= led + vec3( 0.004, 0.005, 0.008 );
}`;

const RED = '#c5281c';
const CREAM = '#fff6e2';
const GOLD = '#ffc93c';

function drawSlides(w: number): HTMLCanvasElement | null {
  const h = Math.round(w * 0.652);
  const canvas = document.createElement('canvas');
  canvas.width = w * COLUMNS;
  canvas.height = h * ROWS;
  const g = canvas.getContext('2d');
  if (!g) return null;
  [welcome, week, card, clean, greeting(false), greeting(true)].forEach((draw, i) => {
    g.save();
    g.translate((i % COLUMNS) * w, Math.floor(i / COLUMNS) * h);
    g.scale(w / 1000, h / 652);
    g.beginPath();
    g.rect(0, 0, 1000, 652);
    g.clip();
    g.textAlign = 'center';
    draw(g);
    g.restore();
  });
  return canvas;
}

type Pen = CanvasRenderingContext2D;

function fill(g: Pen, stops: string[], bottom = 652): void {
  const shade = g.createLinearGradient(0, 0, 0, bottom);
  stops.forEach((c, i) => shade.addColorStop(i / (stops.length - 1), c));
  g.fillStyle = shade;
  g.fillRect(0, 0, 1000, bottom);
}

function words(g: Pen, text: string, x: number, y: number, size: number, colour: string, most = 900, weight = 800): void {
  g.font = `${weight} ${size}px "Segoe UI", "Helvetica Neue", Arial, "DejaVu Sans", sans-serif`;
  g.fillStyle = colour;
  g.fillText(text, x, y, most);
}

function rays(g: Pen, x: number, y: number, colour: string): void {
  g.fillStyle = colour;
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + Math.cos(a - 0.055) * 1100, y + Math.sin(a - 0.055) * 1100);
    g.lineTo(x + Math.cos(a + 0.055) * 1100, y + Math.sin(a + 0.055) * 1100);
    g.fill();
  }
}

/** The Main Building from the front, in few shapes. */
function front(g: Pen, y: number, dark = false): void {
  const box = (c: string, x: number, top: number, w: number, h: number): void => {
    g.fillStyle = c;
    g.fillRect(x, y - top, w, h);
  };
  const [wall, glass, red, white] = dark ? ['#57506a', '#ffd98a', '#7d2130', '#a79fb4'] : ['#eadfcb', '#6f8fa6', RED, '#fffaf0'];
  for (const side of [0, 1]) {
    const x0 = side ? 645 : 0;
    box(wall, x0, 170, 355, 170);
    box(dark ? '#2f2438' : '#6b3a2c', x0, 180, 355, 14);
    for (let i = 0; i < 6; i++) for (let k = 0; k < 4; k++) box(glass, x0 + 12 + i * 57, 156 - k * 41, 42, 25);
  }
  box(wall, 355, 190, 290, 190);
  box(dark ? '#2a2036' : '#8a7a68', 410, 150, 180, 128);
  for (let i = 0; i < 6; i++) box(white, 414 + i * 32, 150, 11, 128);
  box(white, 398, 196, 204, 46);
  box(red, 355, 236, 46, 236);
  box(red, 599, 236, 46, 236);
  box(white, 348, 246, 60, 13);
  box(white, 592, 246, 60, 13);
  box(red, 398, 24, 204, 24);
}

function welcome(g: Pen): void {
  fill(g, ['#1766b5', '#58b0ea', '#d8f0ff']);
  rays(g, 500, 470, 'rgba(255,255,255,0.13)');
  words(g, 'WELCOME TO', 500, 108, 58, CREAM, 900, 600);
  words(g, 'NEW ERA UNIVERSITY', 500, 206, 90, '#ffffff', 920);
  g.fillStyle = GOLD;
  g.fillRect(380, 236, 240, 8);
  front(g, 578);
  g.fillStyle = '#4b9a3a';
  g.fillRect(0, 578, 1000, 74);
  words(g, 'Quezon City', 500, 630, 40, '#ffffff', 900, 600);
}

function week(g: Pen): void {
  fill(g, ['#07204f', '#0d3f8f', '#0a2a63']);
  rays(g, 500, 652, 'rgba(255,201,60,0.10)');
  words(g, 'FOUNDATION WEEK', 500, 138, 98, GOLD, 920);
  const rows = [
    ['PROGRAM', 'Open Field'],
    ['VOLLEYBALL', 'Covered Court'],
    ['FORUM', 'University Hall, 4th Floor'],
  ];
  rows.forEach(([what, where], i) => {
    const y = 206 + i * 122;
    g.fillStyle = i % 2 ? 'rgba(255,255,255,0.13)' : 'rgba(255,255,255,0.2)';
    g.fillRect(70, y, 860, 104);
    g.fillStyle = RED;
    g.fillRect(70, y, 16, 104);
    g.textAlign = 'left';
    words(g, what, 116, y + 68, 48, '#ffffff', 360);
    words(g, where, 470, y + 67, 42, CREAM, 440, 500);
    g.textAlign = 'center';
  });
  words(g, 'See you there!', 500, 626, 42, '#ffffff', 900, 600);
}

function card(g: Pen): void {
  fill(g, ['#fdf3df', '#ffe2a6']);
  g.fillStyle = RED;
  g.fillRect(0, 0, 1000, 26);
  g.fillRect(0, 626, 1000, 26);
  // A card on its band, with nobody's name on it.
  g.strokeStyle = '#12336e';
  g.lineWidth = 18;
  g.beginPath();
  g.moveTo(130, 26);
  g.lineTo(238, 210);
  g.lineTo(346, 26);
  g.stroke();
  g.fillStyle = '#ffffff';
  g.fillRect(118, 210, 240, 350);
  g.fillStyle = '#12336e';
  g.fillRect(118, 210, 240, 70);
  words(g, 'NEU', 238, 262, 46, '#ffffff', 200);
  g.fillStyle = '#c9d6e6';
  g.fillRect(168, 300, 140, 150);
  g.fillStyle = '#7f92ab';
  g.beginPath();
  g.arc(238, 356, 32, 0, Math.PI * 2);
  g.fill();
  g.beginPath();
  g.ellipse(238, 450, 58, 52, 0, Math.PI, 0);
  g.fill();
  g.fillStyle = '#b9c3d0';
  g.fillRect(148, 474, 180, 16);
  g.fillRect(168, 504, 140, 14);
  words(g, 'NO ID,', 680, 220, 112, RED, 540);
  words(g, 'NO ENTRY', 680, 336, 112, RED, 540);
  words(g, 'Please wear your', 680, 440, 54, '#28303c', 540, 600);
  words(g, 'school ID at all times', 680, 508, 54, '#28303c', 540, 600);
}

function clean(g: Pen): void {
  fill(g, ['#0d7a43', '#2fae5b', '#0a5c33']);
  rays(g, 500, 330, 'rgba(255,255,255,0.07)');
  for (let i = 0; i < 26; i++) {
    const [x, y] = [(i * 389) % 1000, i % 2 ? 24 + ((i * 53) % 60) : 570 + ((i * 53) % 60)];
    g.save();
    g.translate(x, y);
    g.rotate(i * 1.9);
    g.fillStyle = i % 3 ? '#8ee07e' : '#d5f59a';
    g.beginPath();
    g.ellipse(0, 0, 46, 17, 0, 0, Math.PI * 2);
    g.fill();
    g.restore();
  }
  words(g, 'KEEP OUR CAMPUS', 500, 268, 88, '#ffffff', 900);
  words(g, 'CLEAN & GREEN', 500, 380, 112, '#ffef8a', 900);
  words(g, 'Please throw your trash in the right bin', 500, 480, 44, '#ffffff', 880, 600);
}

const greeting =
  (night: boolean) =>
  (g: Pen): void => {
    fill(g, night ? ['#080b2a', '#1d1f5c', '#5a3470'] : ['#ff8a2a', '#ffc24a', '#fff0b8']);
    if (night) {
      g.fillStyle = '#ffffff';
      for (let i = 0; i < 60; i++) g.fillRect((i * 397) % 1000, (i * 151) % 330, 3 + (i % 3), 3 + (i % 3));
    } else rays(g, 500, 400, 'rgba(255,255,255,0.22)');
    words(g, night ? 'GOOD EVENING' : 'HAVE A GREAT DAY', 500, 172, 106, '#ffffff', 900);
    words(g, night ? 'Take care on your way home' : 'Study hard, dream big', 500, 254, 52, night ? CREAM : '#7a2412', 880, 600);
    front(g, 596, night);
    g.fillStyle = night ? '#151233' : '#4b9a3a';
    g.fillRect(0, 596, 1000, 56);
  };
