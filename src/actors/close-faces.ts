import type { MeshStandardMaterial, PerspectiveCamera, Texture } from 'three';
import { fadeOf } from './face';

/*
 * Finer pictures for the faces somebody stands right in front of: pores, single hairs of a brow, lines of the lips. They are fetched when a face
 * comes so near that the ordinary picture would show its own points, only for the nearest few, one after the other, and go away again with the face.
 */

export type Layer = 'map' | 'normalMap' | 'roughnessMap';
const LAYERS: Layer[] = ['map', 'normalMap', 'roughnessMap'];
export type FineFace = Record<Layer, Texture>;

/** A face that is in the picture now: whose it is, how far away, and what it is painted with. */
export interface Seen {
  look: string;
  range: number;
  material: MeshStandardMaterial;
}

/** Width of the picture of a head on the skin, in metres. */
const WIDTH = 0.606;
/** A picture of 1024 points is fetched once a pixel covers less than so many of its points, and given back after this many. */
const NEAR = 1.7;
const GONE = 2.9;
/** Seconds between two looks around, and for how long a face may be out of sight before its picture goes. */
const EVERY = 0.25;
const PATIENCE = 6;
/** Seconds in which a finer picture takes over. */
const FADE = 0.6;

interface Held {
  face: FineFace | null;
  /** When it was last needed. */
  last: number;
}

/** How many points of the ordinary picture one pixel of the screen covers on a face at this distance. */
export const pointsInPixel = (range: number, fov: number, pixels: number, size: number): number => ((2 * range * Math.tan((fov * Math.PI) / 360)) / pixels / WIDTH) * size;

export class CloseFaces {
  private readonly held = new Map<string, Held>();
  private readonly plain = new Map<MeshStandardMaterial, { look: string; face: FineFace }>();
  private wait = 0;
  private clock = 0;
  private loading = false;
  private disposed = false;

  /** `most`: so many faces at a time. `size`: width of the ordinary pictures. */
  constructor(
    private readonly load: (look: string) => Promise<FineFace | null>,
    private readonly ready: (face: FineFace) => Promise<unknown>,
    private readonly most: number,
    private readonly size: number,
  ) {}

  /** The looks that have a finer picture now. */
  get looks(): string[] {
    return [...this.held].filter(([, h]) => h.face).map(([look]) => look);
  }

  /** `pixels`: height of the picture that is really drawn. */
  update(dt: number, camera: PerspectiveCamera, pixels: number, faces: () => Iterable<Seen>): void {
    this.clock += dt;
    for (const material of this.plain.keys()) {
      const { share } = fadeOf(material);
      if (share.value > 0) share.value = Math.max(0, share.value - dt / FADE);
    }
    this.wait -= dt;
    if (this.wait > 0) return;
    this.wait = EVERY;
    const near = new Map<string, number>();
    const seen: Seen[] = [];
    for (const face of faces()) {
      const points = pointsInPixel(face.range, camera.fov, pixels, this.size);
      if (points > GONE) continue;
      seen.push(face);
      near.set(face.look, Math.min(near.get(face.look) ?? Infinity, points));
    }
    const wanted = [...near].sort((a, b) => a[1] - b[1]).slice(0, this.most);
    for (const [look] of wanted) {
      const held = this.held.get(look);
      if (held) held.last = this.clock;
    }
    const first = wanted.find(([look, points]) => points < NEAR && !this.held.has(look));
    // Somebody nearer takes the place of the one who was needed longest ago.
    for (const [look, held] of this.held) {
      const old = this.clock - held.last;
      if (old > PATIENCE || (first && old > 0 && this.held.size >= this.most)) this.drop(look);
    }
    if (first && !this.loading && this.held.size < this.most) void this.fetch(first[0]);
    for (const { look, material } of seen) {
      const face = this.held.get(look)?.face;
      if (face && this.plain.get(material)?.look !== look) this.put(material, look, face);
    }
  }

  dispose(): void {
    this.disposed = true;
    for (const look of [...this.held.keys()]) this.drop(look);
  }

  private async fetch(look: string): Promise<void> {
    this.loading = true;
    const held: Held = { face: null, last: this.clock };
    this.held.set(look, held);
    try {
      const face = await this.load(look);
      if (face) await this.ready(face);
      if (this.disposed || this.held.get(look) !== held) {
        if (face) free(face);
      } else held.face = face;
    } catch {
      // The ordinary picture will do. It is asked for again when this one comes back.
    } finally {
      this.loading = false;
    }
  }

  private put(material: MeshStandardMaterial, look: string, face: FineFace): void {
    const plain = {} as FineFace;
    for (const layer of LAYERS) {
      const old = material[layer];
      if (!old) return;
      plain[layer] = old;
    }
    this.plain.set(material, { look, face: plain });
    const fade = fadeOf(material);
    fade.map.value = plain.map;
    fade.share.value = 1;
    // Same kind of pictures in the same places, so the shader stays.
    for (const layer of LAYERS) material[layer] = face[layer];
    if (plain.roughnessMap === material.metalnessMap) material.metalnessMap = face.roughnessMap;
  }

  private drop(look: string): void {
    const held = this.held.get(look);
    this.held.delete(look);
    if (!held?.face) return;
    for (const [material, was] of this.plain) {
      if (was.look !== look) continue;
      if (material.metalnessMap === held.face.roughnessMap) material.metalnessMap = was.face.roughnessMap;
      Object.assign(material, was.face);
      fadeOf(material).share.value = 0;
      this.plain.delete(material);
    }
    free(held.face);
  }
}

const free = (face: FineFace): void => LAYERS.forEach((layer) => face[layer].dispose());
