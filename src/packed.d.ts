/** Made by vite.config.ts: what scripts/pack found, for each folder of assets. Empty while developing, where the page reads the ordinary files. */
declare module 'virtual:packed' {
  const packed: Record<string, import('./core/files').Manifest | undefined>;
  export default packed;
}
