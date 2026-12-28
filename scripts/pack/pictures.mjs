/*
 * A KTX2 picture ends with its largest size, which is three quarters of the file. splitPicture() takes that off, so that the page can show
 * the picture at half its size first and put the whole one together when the rest has come. src/core/pictures.ts joins them again, byte for byte.
 */
const DESCRIPTION = 20;
const offset = (file, at) => Number(file.readBigUInt64LE(at));

/** Returns null for pictures that cannot be split: other formats, and sizes that graphics cards do not take. */
export function splitPicture(bytes) {
  const file = Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (file.length < 104 || file.toString('latin1', 1, 7) !== 'KTX 20') return null;
  const [width, height, depth, layers, faces, levels, scheme] = [20, 24, 28, 32, 36, 40, 44].map((at) => file.readUInt32LE(at));
  if (scheme !== 1 || depth > 0 || layers > 1 || faces !== 1 || levels < 2 || (width / 2) % 4 !== 0 || (height / 2) % 4 !== 0) return null;
  const list = Array.from({ length: levels }, (_, i) => ({ at: offset(file, 80 + i * 24), length: offset(file, 88 + i * 24), whole: file.readBigUInt64LE(96 + i * 24) }));
  const [dfd, dfdLength, kvd, kvdLength] = [48, 52, 56, 60].map((at) => file.readUInt32LE(at));
  const [sgd, sgdLength] = [offset(file, 64), offset(file, 72)];
  // The common part: what describes the pictures of all sizes, and all sizes but the largest.
  const common = sgd + DESCRIPTION + levels * DESCRIPTION;
  const top = list[0];
  if (list.some((l, i) => i > 0 && (l.at + l.length > top.at || l.at < sgd + sgdLength)) || top.at + top.length !== file.length || top.at < sgd + sgdLength) return null;

  const head = Buffer.alloc(80 + (levels - 1) * 24);
  file.copy(head, 0, 0, 80);
  let at = head.length;
  const parts = [head];
  const add = (from, length, align) => {
    const gap = -at & (align - 1);
    parts.push(Buffer.alloc(gap), file.subarray(from, from + length));
    at += gap + length;
    return at - length;
  };
  head.writeUInt32LE(width / 2, 20);
  head.writeUInt32LE(height / 2, 24);
  head.writeUInt32LE(levels - 1, 40);
  head.writeUInt32LE(add(dfd, dfdLength, 4), 48);
  head.writeUInt32LE(kvdLength > 0 ? add(kvd, kvdLength, 4) : 0, 56);
  head.writeBigUInt64LE(BigInt(add(sgd, DESCRIPTION, 8)), 64);
  head.writeBigUInt64LE(BigInt(sgdLength - DESCRIPTION), 72);
  add(sgd + 2 * DESCRIPTION, (levels - 1) * DESCRIPTION, 1);
  const from = add(common, top.at - common, 1);
  list.slice(1).forEach((l, i) => {
    head.writeBigUInt64LE(BigInt(l.at - common + from), 80 + i * 24);
    head.writeBigUInt64LE(BigInt(l.length), 88 + i * 24);
    head.writeBigUInt64LE(l.whole, 96 + i * 24);
  });
  const base = Buffer.concat(parts);
  const rest = { from, head: file.subarray(0, common), top: file.subarray(top.at) };
  if (!Buffer.concat([rest.head, base.subarray(from), rest.top]).equals(file)) return null;
  return { width, base, rest };
}

/** Takes the largest size out of every picture of a model that is at least `least` pixels wide. Returns what it took, by the number of the image. */
export function splitPictures(model, least) {
  const taken = [];
  (model.json.images ?? []).forEach((image, index) => {
    if (image.mimeType !== 'image/ktx2' || image.bufferView === undefined) return;
    const split = splitPicture(model.views[image.bufferView]);
    if (!split || split.width < least) return;
    model.views[image.bufferView] = split.base;
    taken.push({ image: index, width: split.width, ...split.rest });
  });
  return taken;
}

/** One file with the largest sizes of several pictures. */
export function writeTops(list) {
  const text = Buffer.from(JSON.stringify(list.map(({ image, from, head, top }) => ({ image, from, head: head.length, top: top.length }))));
  const size = Buffer.alloc(4);
  size.writeUInt32LE(text.length);
  return Buffer.concat([size, text, ...list.flatMap(({ head, top }) => [head, top])]);
}
