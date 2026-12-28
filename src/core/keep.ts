/* Packed files stay in the browser's store. Their names stand for their content, so what is found there is never out of date. */
const STORE = 'campus';

/** A file from an earlier visit. */
export async function recall(url: string, size: number): Promise<ArrayBuffer | null> {
  try {
    const store = await caches.open(STORE);
    const found = await store.match(url);
    if (!found) return null;
    const buffer = await found.arrayBuffer();
    if (buffer.byteLength === size) return buffer;
    await store.delete(url);
  } catch {
    // Private windows and full disks keep nothing. Then every visit downloads.
  }
  return null;
}

export async function remember(url: string, response: Response): Promise<void> {
  try {
    await (await caches.open(STORE)).put(url, response);
  } catch {
    // See above.
  }
}

export async function forget(old: (url: string) => boolean): Promise<void> {
  try {
    const store = await caches.open(STORE);
    for (const { url } of await store.keys()) if (old(url)) await store.delete(url);
  } catch {
    // See above.
  }
}
