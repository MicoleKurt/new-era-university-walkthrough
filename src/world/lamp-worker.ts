import { lampField, readLamps } from './lamp-field';

self.onmessage = ({ data }: MessageEvent<{ bytes: ArrayBuffer; cell: number }>): void => {
  const field = lampField(readLamps(data.bytes), data.cell);
  (self as unknown as Worker).postMessage(field, [field.texels.buffer]);
};
