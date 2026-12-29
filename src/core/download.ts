import { AssetError } from './campus-data';
import { forget, recall, remember } from './keep';

const STALL_MS = 30_000;

export interface DownloadProgress {
  /** 0 to 1 over all files. */
  fraction: number;
  loadedBytes: number;
  /** Null while the size of some file is not known. */
  totalBytes: number | null;
}

export interface Item {
  /** For messages. */
  name: string;
  url: string;
  /** Bytes of a packed file, which are checked. Null for an ordinary one. */
  size: number | null;
}

/**
 * Fetches files in parallel and reports progress from the bytes received. A file whose size neither the
 * list nor the server states counts as `ASSUMED` bytes until it is complete. `use` gets each file as soon as it is there.
 */
export async function downloadAll<T = ArrayBuffer>(
  items: Item[],
  onProgress: (p: DownloadProgress) => void,
  use: (buffer: ArrayBuffer, index: number) => T | Promise<T> = (buffer) => buffer as T,
): Promise<T[]> {
  const ASSUMED = 4_000_000;
  const state = items.map(({ size }) => ({ loaded: 0, total: size ?? ASSUMED, known: size !== null }));
  const report = (): void => {
    let loaded = 0;
    let total = 0;
    for (const s of state) {
      total += Math.max(s.total, s.loaded);
      loaded += s.loaded;
    }
    onProgress({ fraction: total > 0 ? loaded / total : 0, loadedBytes: loaded, totalBytes: state.every((s) => s.known) ? total : null });
  };
  const abort = new AbortController();
  try {
    return await Promise.all(
      items.map((item, i) =>
        fetchOne(item, abort.signal, (loaded, total) => {
          state[i].loaded = loaded;
          if (total !== null) Object.assign(state[i], { total, known: true });
          report();
        }).then(async (buffer) => {
          Object.assign(state[i], { total: state[i].loaded, known: true });
          report();
          try {
            return await use(await unzip(buffer), i);
          } catch (error) {
            // A copy that went bad on the disk must not come back at the next try.
            if (item.size !== null) await forget((kept) => kept === new URL(item.url, location.href).href);
            throw error;
          }
        }),
      ),
    );
  } catch (error) {
    abort.abort();
    throw error;
  }
}

type OnBytes = (loaded: number, total: number | null) => void;

/** Packed files are kept for the next visit. */
async function fetchOne(item: Item, signal: AbortSignal, onBytes: OnBytes): Promise<ArrayBuffer> {
  const { url, size } = item;
  if (size === null) return downloadOne(item, signal, onBytes);
  const known = await recall(url, size);
  if (known) {
    onBytes(size, size);
    return known;
  }
  const buffer = await downloadOne(item, signal, onBytes);
  if (buffer.byteLength !== size) throw new AssetError(item.name, `The file ${item.name} did not arrive complete. Check your connection.`);
  return buffer;
}

/** Undoes gzip, which packed files that gain from it carry inside. The server knows nothing about it. */
export async function unzip(buffer: ArrayBuffer): Promise<ArrayBuffer> {
  const [a, b] = new Uint8Array(buffer, 0, Math.min(2, buffer.byteLength));
  if (a !== 0x1f || b !== 0x8b) return buffer;
  if (typeof DecompressionStream === 'function') return new Response(new Blob([buffer]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  // Browsers from before 2023.
  const { gunzipSync } = await import('three/addons/libs/fflate.module.js');
  return gunzipSync(new Uint8Array(buffer)).buffer as ArrayBuffer;
}

async function downloadOne({ name, url, size }: Item, signal: AbortSignal, onBytes: OnBytes): Promise<ArrayBuffer> {
  const stall = new AbortController();
  let timer = 0;
  const arm = (): void => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => stall.abort(), STALL_MS);
  };
  arm();
  // One signal for both reasons. AbortSignal.any() came to Safari only in 2024.
  const quit = (): void => stall.abort();
  signal.addEventListener('abort', quit);
  if (signal.aborted) quit();
  try {
    // Packed files are kept by remember(), and one copy on the disk is enough.
    const keep = size !== null && 'caches' in window;
    const response = await fetch(url, { signal: stall.signal, cache: keep ? 'no-store' : 'default' });
    // Static hosts and dev servers often answer a missing file with their HTML page.
    const isHtml = response.headers.get('content-type')?.includes('text/html') ?? false;
    if (!response.ok || isHtml) throw new AssetError(name, `The file ${name} is missing from this site.`, size !== null && (isHtml || response.status === 404));
    if (keep) void remember(url, response.clone());
    // With content-encoding the length describes the compressed bytes, which are not what we count.
    const length = size ?? (response.headers.get('content-encoding') ? null : Number(response.headers.get('content-length')) || null);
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
    signal.removeEventListener('abort', quit);
    window.clearTimeout(timer);
  }
}
