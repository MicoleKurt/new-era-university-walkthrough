// Takes the pictures of one machine: node shots/take.mjs OUT (job as JSON in $JOB: {name, loads:[{quality,time,size,dpr,phone,pictures:[{name,cam,draws,frames,step}]}]})
// The steps are those of shot.sh / vq.cjs: load, freeze, hide the buttons, set the time, wait for everything, photograph.
import { appendFileSync, mkdirSync } from 'node:fs';
import { chromium, devices } from '@playwright/test';

const out = process.argv[2];
const job = JSON.parse(process.env.JOB);
mkdirSync(out, { recursive: true });
const begun = Date.now();
const say = (line) => {
  const text = `[${job.name} ${String(Math.round((Date.now() - begun) / 1000)).padStart(3)}s] ${line}`;
  console.log(text);
  appendFileSync(`${out}/${job.name}.log`, text + '\n');
};
let failed = false;

/** Waits until the (slow, software) graphics have drawn all that was asked, so that the screenshot does not run out of time. */
const drawn = (page) =>
  page.evaluate(() => {
    const gl = window.__app.pipeline.renderer.getContext();
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  });

async function load(l, todo) {
  const args = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'];
  const browser = await chromium.launch({ args });
  try {
    const [width, height] = l.size;
    const page = await browser.newPage({ ...(l.phone ? devices['Pixel 7'] : {}), viewport: { width, height }, deviceScaleFactor: l.dpr });
    let now = 'load';
    page.on('console', (m) => {
      if (['error', 'warning'].includes(m.type()) && !/ReadPix|KHR_parallel/.test(m.text())) say(`${now}: ${m.type().toUpperCase()} ${m.text().replace(/\s+/g, " ").slice(0, 900)}`);
    });
    page.on('pageerror', (e) => say(`${now}: PAGE ERROR ${e.message}`));
    page.on('crash', () => say(`${now}: PAGE CRASHED`));
    await page.goto(`http://localhost:4300/?quality=${l.quality}`, { timeout: 120_000 });
    await page.waitForFunction(() => window.__walk && !document.querySelector('.screen.loading'), null, { timeout: 240_000 });
    await page.evaluate((t) => {
      window.__walk.freeze(true);
      document.getElementById('ui').style.display = 'none';
      window.__walk.setTime(t, true);
    }, l.time);
    await page.waitForFunction(() => window.__walk?.complete, null, { timeout: 300_000, polling: 500 });
    say((await import('node:os')).cpus()[0].model);
    say(`loaded quality=${l.quality} ${l.time} ${width}x${height}${l.phone ? ' phone' : ''}`);
    while (todo.length) {
      const p = todo[0];
      now = p.name;
      const t0 = Date.now();
      await page.evaluate(([v, draws]) => {
        // A picture is gathered from 12 drawings in which nothing moves, so the shadows are drawn once and kept: the same picture in 3/4 of the time.
        const app = window.__app, { shadowMap } = app.pipeline.renderer, draw = app.draw;
        let n = 0;
        app.draw = () => {
          if (n++) shadowMap.autoUpdate = shadowMap.needsUpdate = false;
          if (n <= draws) draw.call(app);
        };
        try {
          window.__walk.photograph(...v);
        } finally {
          delete app.draw;
          shadowMap.autoUpdate = shadowMap.needsUpdate = true;
        }
      }, [p.cam, p.draws]);
      await drawn(page);
      const [, stem, ext] = /^(.*?)(\.png|\.jpg)?$/.exec(p.name);
      for (let f = 0; f < p.frames; f++) {
        if (f) {
          await page.evaluate(async (step) => {
            // Same as App.advance, without moving the camera: 30 steps a second, the last ones drawn because a picture is gathered from several.
            const [{ setWind }, { faceTime }] = await Promise.all([import('/src/world/wind.ts'), import('/src/actors/face.ts')]);
            const app = window.__app, n = Math.max(1, Math.round(step * 30));
            for (let i = 0; i < n; i++) {
              app.clock += step / n;
              faceTime.value = app.clock;
              setWind(app.clock, 1 + 0.4 * app.rain.share);
              app.updateWorld(step / n);
              if (i >= n - 5) app.draw();
            }
          }, p.step);
          await drawn(page);
        }
        await page.waitForTimeout(300);
        const file = `${out}/${stem}${p.frames > 1 ? `_${f}` : ''}${ext ?? '.png'}`;
        await page.screenshot({ path: file, timeout: 400_000, ...(ext === '.jpg' ? { type: 'jpeg', quality: 95 } : {}) });
      }
      say(`took ${p.name} in ${Math.round((Date.now() - t0) / 1000)} s`);
      todo.shift();
    }
  } finally {
    await browser.close().catch(() => {});
  }
}

for (const l of job.loads) {
  const todo = [...l.pictures];
  for (let go = 1; todo.length && go <= 2; go++) await load(l, todo).catch((e) => say(`TRY ${go} FAILED at ${todo[0]?.name}: ${String(e).split("\n")[0].slice(0, 300)}`));
  if (todo.length) {
    failed = true;
    say(`NOT TAKEN: ${todo.map((p) => p.name).join(' ')}`);
  }
}
process.exit(failed ? 1 : 0);
