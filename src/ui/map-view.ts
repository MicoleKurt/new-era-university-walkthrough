import type { CampusMap, Stop } from '../types';

const COLOR = { lawn: '#0e4531', green: '#1b5a41', road: '#5f8571', walk: '#8fb09d', lot: '#4b715e', path: '#7fa48f', building: '#e9efe9', edge: '#0a3a29', ink: '#0a3a29', white: '#ffffff', red: '#d4212f' };

export interface MapState {
  x: number;
  z: number;
  yaw: number;
  discovered: ReadonlySet<string>;
  /** The stop to point out: the next one, or the one the visitor stands at. */
  active: string | null;
}

/**
 * Draws the campus map, north up. With `radius` it follows the player and shows that many metres
 * around them. Without it, the whole campus fits the canvas and stops carry their numbers.
 */
export class MapView {
  readonly canvas = document.createElement('canvas');
  private scale = 1;
  private offsetX = 0;
  private offsetY = 0;
  private size = 0;
  private height = 0;

  constructor(
    private readonly map: CampusMap,
    private readonly stops: Stop[],
    private readonly radius: number | null = null,
  ) {}

  /** Width divided by height that fits the campus without empty bands. */
  get aspect(): number {
    const [x0, z0, x1, z1] = this.map.bounds;
    return (x1 - x0) / (z1 - z0);
  }

  draw(state: MapState): void {
    const width = this.canvas.clientWidth;
    const height = this.canvas.clientHeight;
    if (width === 0 || height === 0) return;
    const dpr = Math.min(3, window.devicePixelRatio || 1);
    const w = Math.round(width * dpr);
    const hh = Math.round(height * dpr);
    if (this.canvas.width !== w || this.canvas.height !== hh) {
      this.canvas.width = w;
      this.canvas.height = hh;
    }
    this.size = width;
    this.height = height;
    this.fit(state);

    const c = this.canvas.getContext('2d');
    if (!c) return;
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.fillStyle = COLOR.lawn;
    c.fillRect(0, 0, width, height);
    this.drawAreas(c);
    this.drawPaths(c);
    this.drawBuildings(c);
    this.drawStops(c, state);
    this.drawPlayer(c, state);
  }

  /** The stop under a point given in CSS pixels from the canvas corner. */
  stopAt(x: number, y: number, reach = 16): Stop | null {
    let best: Stop | null = null;
    let bestDistance = reach;
    for (const stop of this.stops) {
      const [px, py] = this.toPixels(stop.position[0], stop.position[2]);
      const d = Math.hypot(px - x, py - y);
      if (d < bestDistance) {
        bestDistance = d;
        best = stop;
      }
    }
    return best;
  }

  private fit(state: MapState): void {
    if (this.radius !== null) {
      this.scale = Math.min(this.size, this.height) / (this.radius * 2);
      this.offsetX = this.size / 2 - state.x * this.scale;
      this.offsetY = this.height / 2 - state.z * this.scale;
      return;
    }
    const [x0, z0, x1, z1] = this.map.bounds;
    this.scale = Math.min(this.size / (x1 - x0), this.height / (z1 - z0));
    this.offsetX = (this.size - (x0 + x1) * this.scale) / 2;
    this.offsetY = (this.height - (z0 + z1) * this.scale) / 2;
  }

  private toPixels(x: number, z: number): [number, number] {
    return [x * this.scale + this.offsetX, z * this.scale + this.offsetY];
  }

  private drawAreas(c: CanvasRenderingContext2D): void {
    const fill = { lawn: COLOR.green, road: COLOR.road, walk: COLOR.walk, lot: COLOR.lot };
    for (const { kind, polygon, holes } of this.map.areas) {
      c.fillStyle = fill[kind];
      c.beginPath();
      for (const ring of [polygon, ...holes]) {
        ring.forEach(([x, z], i) => {
          const [px, py] = this.toPixels(x, z);
          if (i === 0) c.moveTo(px, py);
          else c.lineTo(px, py);
        });
        c.closePath();
      }
      c.fill('evenodd');
    }
  }

  private drawPaths(c: CanvasRenderingContext2D): void {
    c.strokeStyle = COLOR.path;
    c.lineWidth = Math.max(1.6, 5 * this.scale);
    c.lineCap = c.lineJoin = 'round';
    for (const path of this.map.paths) {
      c.beginPath();
      path.forEach(([x, z], i) => {
        const [px, py] = this.toPixels(x, z);
        if (i === 0) c.moveTo(px, py);
        else c.lineTo(px, py);
      });
      c.stroke();
    }
  }

  private drawBuildings(c: CanvasRenderingContext2D): void {
    c.fillStyle = COLOR.building;
    c.strokeStyle = COLOR.edge;
    c.lineWidth = 1;
    for (const { polygon } of this.map.buildings) {
      c.beginPath();
      polygon.forEach(([x, z], i) => {
        const [px, py] = this.toPixels(x, z);
        if (i === 0) c.moveTo(px, py);
        else c.lineTo(px, py);
      });
      c.closePath();
      c.fill();
      c.stroke();
    }
  }

  private drawStops(c: CanvasRenderingContext2D, state: MapState): void {
    const numbered = this.radius === null;
    const r = numbered ? 11 : 5;
    c.textAlign = 'center';
    c.textBaseline = 'middle';
    c.font = '700 12px "Overpass Variable", sans-serif';
    this.stops.forEach((stop, i) => {
      let [x, y] = this.toPixels(stop.position[0], stop.position[2]);
      const inside = x > r && y > r && x < this.size - r && y < this.height - r;
      if (!inside) {
        // Only the stop that is pointed out holds on to the edge of the small map.
        if (numbered || stop.id !== state.active) return;
        x = Math.min(this.size - r - 3, Math.max(r + 3, x));
        y = Math.min(this.height - r - 3, Math.max(r + 3, y));
      }
      const found = state.discovered.has(stop.id);
      c.beginPath();
      c.arc(x, y, r, 0, Math.PI * 2);
      c.fillStyle = found ? COLOR.white : COLOR.ink;
      c.fill();
      c.lineWidth = 2;
      c.strokeStyle = found ? COLOR.ink : COLOR.white;
      c.stroke();
      if (numbered) {
        c.fillStyle = found ? COLOR.ink : COLOR.white;
        c.fillText(String(i + 1), x, y + 1.5);
      }
    });
  }

  /** Red is kept for one meaning on every map and sign: you are here. */
  private drawPlayer(c: CanvasRenderingContext2D, state: MapState): void {
    const [x, y] = this.toPixels(state.x, state.z);
    c.save();
    c.translate(x, y);
    c.rotate(Math.PI - state.yaw);
    c.beginPath();
    c.moveTo(0, -10);
    c.lineTo(7, 7.5);
    c.lineTo(0, 4);
    c.lineTo(-7, 7.5);
    c.closePath();
    c.lineJoin = 'round';
    c.lineWidth = 4;
    c.strokeStyle = COLOR.white;
    c.stroke();
    c.fillStyle = COLOR.red;
    c.fill();
    c.restore();
  }
}
