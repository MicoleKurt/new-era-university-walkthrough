export interface Model {
  // The file's JSON, as in the glTF specification.
  json: any;
  views: Uint8Array[];
}
export const ready: Promise<unknown>;
export function readGlb(file: Buffer, name?: string): Model;
export function writeGlb(model: Model): Buffer;
export function prune(model: Model): Model;
export function readAccessor(model: Model, index: number): Float64Array;
