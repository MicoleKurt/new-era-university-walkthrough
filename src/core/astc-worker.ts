import { packLevels } from './astc';

self.onmessage = ({ data }: MessageEvent<{ id: number; pixels: Uint8Array; width: number; height: number; light: boolean }>): void => {
  const levels = packLevels(data.pixels, data.width, data.height, data.light);
  (self as unknown as Worker).postMessage({ id: data.id, levels }, levels.map((l) => l.data.buffer as ArrayBuffer));
};
