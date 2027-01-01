import { type Form, packLevels } from './blocks';

self.onmessage = ({ data }: MessageEvent<{ id: number; pixels: Uint8Array; width: number; height: number; light: boolean; form: Form }>): void => {
  const levels = packLevels(data.pixels, data.width, data.height, data.light, data.form);
  (self as unknown as Worker).postMessage({ id: data.id, levels }, levels.map((l) => l.data.buffer as ArrayBuffer));
};
