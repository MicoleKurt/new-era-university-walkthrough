import packed from 'virtual:packed';
import { downloadAll, type DownloadProgress, type Item } from './download';
import { forget } from './keep';

interface PackedFile {
  url: string;
  size: number;
  /** A room far from the campus, which nobody sees from the start. */
  later?: boolean;
  /** Groups of meshes in it that read a light map. */
  maps?: string[];
  /** Least x and z, largest x and z, in metres. */
  box?: [number, number, number, number];
}
/** Written by scripts/pack. */
export interface Manifest {
  /** By the name of the ordinary file. */
  files: Record<string, PackedFile | undefined>;
  /** Largest sizes of the pictures in a model, one file for some of them each. `large`: phones do without. */
  tops: Record<string, { name: string; large: boolean }[] | undefined>;
}

/**
 * Finds the files of the campus by their ordinary names. In a finished build most of them come packed, under names made from their content,
 * and the browser keeps those for the next visit.
 */
export class Files {
  private readonly manifest: Manifest | undefined;

  constructor(readonly base: string) {
    this.manifest = packed[base];
  }

  get packed(): boolean {
    return this.manifest !== undefined;
  }
  /** Only for files that not every build has. */
  has(name: string): boolean {
    return this.manifest?.files[name] !== undefined;
  }
  info(name: string): PackedFile | undefined {
    return this.manifest?.files[name];
  }
  tops(model: string): { name: string; large: boolean }[] {
    return this.manifest?.tops[model] ?? [];
  }

  load<T = ArrayBuffer>(names: string[], onProgress: (p: DownloadProgress) => void = () => {}, use?: (buffer: ArrayBuffer, index: number) => T | Promise<T>): Promise<T[]> {
    return downloadAll(names.map((name) => this.item(name)), onProgress, use);
  }

  /** Forgets files of earlier versions of the campus. */
  async tidy(): Promise<void> {
    if (!this.manifest) return;
    const known = new Set(Object.values(this.manifest.files).map((f) => new URL(this.base + (f?.url ?? ''), location.href).href));
    await forget((url) => !known.has(url));
  }

  private item(name: string): Item {
    const file = this.manifest?.files[name];
    return { name: name.split('/').pop() ?? name, url: this.base + (file?.url ?? name), size: file?.size ?? null };
  }
}
