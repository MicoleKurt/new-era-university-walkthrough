import { readdirSync, readFileSync } from 'node:fs';
import { expect, it } from 'vitest';

/*
 * The fourth channel in the picture of a body tells which cloth takes the colour of the person who wears it. Without it arms and legs took the colour of a
 * jersey and were nearly black.
 */
it('every picture of a body tells cloth from skin', () => {
  const folder = 'public/models';
  const seen: string[] = [];
  for (const file of readdirSync(folder).filter((name) => /^people_.*\.glb$/.test(name))) {
    const bytes = readFileSync(`${folder}/${file}`);
    const length = bytes.readUInt32LE(12);
    const json = JSON.parse(bytes.toString('utf8', 20, 20 + length)) as { images: { name?: string; bufferView: number }[]; bufferViews: { byteOffset?: number }[] };
    for (const { name = '', bufferView } of json.images) {
      if (!name.endsWith('_body.webp')) continue;
      const at = 28 + length + (json.bufferViews[bufferView].byteOffset ?? 0);
      const extended = bytes.toString('latin1', at + 12, at + 16) === 'VP8X';
      // Bit 4 of the flags of an extended WebP: it has an alpha channel.
      if (!extended || (bytes[at + 20] & 0x10) === 0) throw new Error(`${name} in ${file} has lost its fourth channel`);
      seen.push(name);
    }
  }
  expect(seen).toHaveLength(22);
});
