import type { Manifest } from '../../src/core/files';

interface Packed {
  /** By their new names. */
  files: Map<string, Buffer>;
  manifest: Manifest;
}
export function pack(publicDir: string, log?: (line: string) => void): Promise<Packed>;
export function packCached(publicDir: string, cache: string, log?: (line: string) => void): Promise<Packed>;
