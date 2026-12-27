import { AssetError } from './campus-data';

const STALL_MS = 30_000;

export interface DownloadProgress {
  /** 0 to 1 over all files. */
  fraction: number;
  loadedBytes: number;
}

/**
 * Fetches files in parallel and reports progress from the bytes received. A file whose size the
 * server does not state counts as `ASSUMED` bytes until it is complete. `use` gets each file as soon as it is there.
 */
export async function downloadAll<T = ArrayBuffer>(
  urls: string[],
  onProgress: (p: DownloadProgress) => void,
  use: (buffer: ArrayBuffer, index: number) => T | Promise<T> = (buffer) => buffer as T,
): Promise<T[]> {
  const ASSUMED = 4_000_000;
  const state = urls.map(() => ({ loaded: 0, total: ASSUMED, done: false }));
  const report = (): void => {
    let loaded = 0;
    let total = 0;
    for (const s of state) {
      total += s.done ? s.loaded : Math.max(s.total, s.loaded);
      loaded += s.loaded;
    }
    onProgress({ fraction: total > 0 ? loaded / total : 0, loadedBytes: loaded });
  };
  const abort = new AbortController();
  try {
    return await Promise.all(
      urls.map((url, i) =>
        downloadOne(url, abort.signal, (loaded, total) => {
          state[i].loaded = loaded;
          if (total !== null) state[i].total = total;
          report();
        }).then((buffer) => {
          state[i].done = true;
          report();
          return use(buffer, i);
        }),
      ),
    );
  } catch (error) {
    abort.abort();
    throw error;
  }
}

async function downloadOne(
  url: string,
  signal: AbortSignal,
  onBytes: (loaded: number, total: number | null) => void,
): Promise<ArrayBuffer> {
  const name = url.split('/').pop() ?? url;
  const stall = new AbortController();
  let timer = 0;
  const arm = (): void => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => stall.abort(), STALL_MS);
  };
  arm();
  try {
    const response = await fetch(url, { signal: AbortSignal.any([signal, stall.signal]) });
    // Static hosts and dev servers often answer a missing file with their HTML page.
    const isHtml = response.headers.get('content-type')?.includes('text/html') ?? false;
    if (!response.ok || isHtml) throw new AssetError(name, `The file ${name} is missing from this site.`);
    // With content-encoding the length describes the compressed bytes, which are not what we count.
    const length = response.headers.get('content-encoding') ? null : Number(response.headers.get('content-length')) || null;
    onBytes(0, length);
    if (!response.body) return await response.arrayBuffer();

    const chunks: Uint8Array[] = [];
    let loaded = 0;
    const reader = response.body.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      arm();
      chunks.push(value);
      loaded += value.byteLength;
      onBytes(loaded, length);
    }
    const out = new Uint8Array(loaded);
    let offset = 0;
    for (const chunk of chunks) {
      out.set(chunk, offset);
      offset += chunk.byteLength;
    }
    return out.buffer;
  } catch (error) {
    if (error instanceof AssetError || signal.aborted) throw error;
    throw new AssetError(
      name,
      stall.signal.aborted
        ? `The download of ${name} stopped responding.`
        : `The file ${name} could not be downloaded. Check your connection.`,
    );
  } finally {
    window.clearTimeout(timer);
  }
}
