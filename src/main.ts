import './ui/styles.css';
import { App } from './app';
import { AssetError } from './core/campus-data';
import { firstTime, PARAMS } from './core/params';
import { renewPage } from './core/renew';
import { exposeDebug } from './debug';
import { createRenderer } from './render/pipeline';
import { errorScreen, LoadingScreen } from './ui/screens';
import { loadCampusAssets } from './world/campus';

const RESTORE_LIMIT = 8000;

const canvas = document.getElementById('view') as HTMLCanvasElement;
const root = document.getElementById('ui') as HTMLElement;
const reload = { label: 'Try again', run: () => location.reload() };

function hasWebGL2(): boolean {
  try {
    return document.createElement('canvas').getContext('webgl2') !== null;
  } catch {
    return false;
  }
}

/** Lets the browser paint before a long task, so the last loading message is visible. */
const nextPaint = (): Promise<void> => new Promise((resolve) => requestAnimationFrame(() => window.setTimeout(resolve)));

function watchContext(): void {
  let notice: HTMLElement | null = null;
  let timer = 0;
  const show = (el: HTMLElement): void => {
    notice?.remove();
    notice = el;
    root.append(el);
  };
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault(); // Without this the browser never restores the context.
    show(errorScreen('One moment', 'Your device took the graphics away from this page. Bringing the campus back.', null, null));
    timer = window.setTimeout(
      () => show(errorScreen('The 3D view stopped', 'Your device did not give the graphics back. Reload the page to continue. Visited stops are kept.', null, { ...reload, label: 'Reload' })),
      RESTORE_LIMIT,
    );
  });
  canvas.addEventListener('webglcontextrestored', () => {
    window.clearTimeout(timer);
    notice?.remove();
    notice = null;
  });
}

async function boot(): Promise<void> {
  if (!hasWebGL2()) {
    root.append(
      errorScreen(
        'This browser cannot show 3D',
        'The walkthrough needs WebGL 2. Try a current version of Chrome, Edge, Firefox or Safari, and check that hardware acceleration is turned on.',
        null,
        null,
      ),
    );
    return;
  }

  const loading = new LoadingScreen(`${PARAMS.assetBase}stills/loading.webp`);
  root.append(loading.element);
  try {
    const renderer = createRenderer(canvas);
    const assets = await loadCampusAssets(PARAMS.assetBase, renderer, firstTime(), (p, stage) =>
      loading.set(stage === 'download' ? p.fraction : null, p.loadedBytes, p.totalBytes),
    );
    loading.set(null);
    await nextPaint();
    const app = new App(renderer, root, assets);
    watchContext();
    root.append(loading.element); // Keep it above the interface until the first picture is ready.
    await app.warmUp();
    await app.resume();
    exposeDebug(app);
    app.run();
    loading.element.remove();
    void app.loadRest();
  } catch (error) {
    if (error instanceof AssetError && error.outdated && (await renewPage())) return;
    loading.element.remove();
    root.replaceChildren(
      error instanceof AssetError
        ? errorScreen('The campus could not load', error.message, null, reload)
        : errorScreen('Something went wrong', 'The walkthrough could not start.', error instanceof Error ? error.message : String(error), reload),
    );
    if (!(error instanceof AssetError)) console.error(error);
  }
}

void boot();
