import type { Model } from './glb.mjs';

interface Taken {
  image: number;
  width: number;
  from: number;
  head: Buffer;
  top: Buffer;
}
export function splitPictures(model: Model, least: number): Taken[];
export function writeTops(list: Taken[]): Buffer;
