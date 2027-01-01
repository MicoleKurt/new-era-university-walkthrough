// Films shots inside the walkthrough, one frame after the other, with time moving by exactly 1/30 s for each.
//   node scripts/story/film.mjs OUT '{"shots":["hero"],"size":[1080,1920],"fps":30,"look":"film"}'
// look "ends": one picture of the start, the middle and the end of each shot. look "film": all frames, and with "encode" a clip.
// "slice":[a,b] draws only the frames a to b-1. PORT is where `npm run dev` listens.
import { execFileSync } from 'node:child_process';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SHOTS, VIEWS } from './shots.mjs';

const [out, given] = process.argv.slice(2);
const job = { size: [1080, 1920], fps: 30, look: 'film', quality: 'high', jpeg: 0.97, encode: true, ...JSON.parse(given) };
const PORT = process.env.PORT ?? 4221;
const [width, height] = job.size;
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'] });
const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('ERROR', e.message));
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/ReadPix|KHR_para/.test(m.text()) && console.log('LOG', m.text().slice(0, 400)));
// Chance comes out the same in every run, so a shot can be filmed again, or in parts.
await page.addInitScript(() => {
  let s = 20270101;
  Math.random = () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  window.__seed = (n) => (s = n);
});
await page.goto(`http://localhost:${PORT}/?quality=${job.quality}`, { timeout: 120000 });
await page.waitForFunction(() => window.__walk && !document.querySelector('.screen.loading'), null, { timeout: 400000 });
await page.evaluate(() => {
  window.__walk.freeze(true);
  document.getElementById('ui').style.display = 'none';
});
await page.waitForFunction(() => window.__walk.complete, null, { timeout: 900000, polling: 1000 });
console.log('loaded', Math.round(performance.now() / 1000), 's');

await page.evaluate(async () => {
  const [{ setWind }, { faceTime }] = await Promise.all([import('/src/world/wind.ts'), import('/src/actors/face.ts')]);
  const app = window.__app;
  let now = performance.now();
  performance.now = () => now; // The picture's own clock: exposure and smear follow the film's time and not that of the slow machine.
  const mix = (a, b, t) => a + (b - a) * t;
  const ease = (shot, t) => {
    const e = Math.min(1, Math.max(0, t));
    const soft = e * e * (3 - 2 * e);
    const s = shot.soft ?? 0.6;
    return soft * s + t * (1 - s); // Never quite still, so a cut always falls into a movement.
  };
  const along = (keys, u) => {
    if (keys.length === 1) return keys[0];
    if (keys.length === 2) return keys[0].map((a, i) => mix(a, keys[1][i], u));
    const n = keys.length - 1, p = Math.min(n - 1, Math.max(0, Math.floor(u * n))), t = u * n - p;
    const [a, b, c, d] = [keys[Math.max(0, p - 1)], keys[p], keys[p + 1], keys[Math.min(n, p + 2)]];
    return b.map((q, i) => 0.5 * (2 * q + (c[i] - a[i]) * t + (2 * a[i] - 5 * q + 4 * c[i] - d[i]) * t * t + (3 * q - a[i] - 3 * c[i] + d[i]) * t ** 3));
  };
  const aim = (shot, seconds) => {
    const u = ease(shot, seconds / shot.seconds);
    const [x, y, z, tx, ty, tz, fov] = along(shot.camera, u);
    const k = shot.hand ?? 0.35, c = app.camera;
    const s = (f, p) => Math.sin(seconds * f + p);
    // A steady hand: some millimetres of drift, a tenth of a degree, and the small lift of steps in a walking shot.
    const step = shot.walk ? Math.abs(s(shot.walk * Math.PI, 0.4)) * 0.022 : 0;
    c.clearViewOffset();
    c.position.set(x + k * 0.012 * (s(0.9, 1) + s(2.1, 2)), y + step + k * 0.01 * (s(1.1, 3) + s(2.6, 0.5)), z + k * 0.012 * (s(0.8, 4) + s(1.9, 5)));
    c.lookAt(tx, ty, tz);
    c.rotation.reorder('YXZ');
    c.rotation.x += k * 0.0022 * (s(1.3, 0.3) + 0.6 * s(3.1, 2.2));
    c.rotation.y += k * 0.0026 * (s(1.0, 1.7) + 0.6 * s(2.7, 0.9));
    c.rotation.z += k * 0.0012 * s(0.9, 2.4);
    c.fov = fov;
    c.updateProjectionMatrix();
    app.chest.copy(c.position);
    app.focusAhead(c.position, shot.reach ?? 0.6);
    app.focus.y = shot.floor ?? c.position.y - 1.6;
  };
  const move = (dt) => {
    app.clock += dt;
    faceTime.value = app.clock;
    setWind(app.clock, 1 + 0.4 * app.rain.share);
    app.updateWorld(dt);
    app.rain.uniforms.uLight.value.multiplyScalar(drops);
  };
  let drops = 1;
  const scene = (id) => app.events.scenes.find((s) => s.event.id === id);
  window.__film = {
    /** Gets everything to where it is when the shot begins. */
    async start(shot, dt, drawn) {
      window.__seed(shot.seed ?? 7);
      app.stage.root.visible = false;
      drops = shot.drops ?? 1;
      await app.assets.loadSky(shot.time);
      app.setTime(shot.time, true);
      const g = shot.ground ?? 'dry';
      app.setGround(g);
      app.rain.share = g === 'rain' ? 1 : 0;
      app.wet = g === 'dry' ? 0 : 1;
      app.rain.storm = 1e6; // No lightning.
      aim(shot, 0);
      if (app.camera.position.y < -40) await app.campus.loadRooms(app.warm);
      const c = app.camera, v = c.position.clone(), d = c.getWorldDirection(c.position.clone());
      window.__walk.photograph(v.x, v.y, v.z, v.x + d.x * 10, v.y + d.y * 10, v.z + d.z * 10, c.fov);
      app.clock = shot.clock ?? 40;
      for (const [id, at] of Object.entries(shot.events ?? {})) scene(id).clock = (at - (shot.before ?? 4) + 2 * scene(id).event.period) % scene(id).event.period;
      for (const [i, at] of Object.entries(shot.walkers ?? {})) {
        const n = app.npcs.npcs[i];
        n.along = (at - n.walkSpeed * (shot.before ?? 4) + n.path.length) % n.path.length;
      }
      const led = app.campus.led;
      if (led) led.time.value = shot.led ?? 1;
      // Lets people settle into their stride, then a second of film that nobody sees.
      for (let k = 0; k < (shot.before ?? 4) / dt; k++) {
        const t = -((shot.before ?? 4) - k * dt);
        if (led) led.time.value = shot.led ?? 1;
        now += dt * 1000;
        aim(shot, t < -1 ? -1 : t);
        move(dt);
        if (t >= -drawn * dt) app.draw();
      }
      app.pipeline.renderer.getContext().finish();
    },
    /** Lets time pass without a picture. */
    skip(shot, from, to, fps) {
      for (let i = from; i < to; i++) this.frame(shot, i, fps, false);
    },
    /** With `q` the picture comes back as a JPEG of that quality. It has to be taken at once, before the browser shows it and forgets it. */
    frame(shot, i, fps, draw = true, q = 0) {
      now += 1000 / fps;
      aim(shot, i / fps);
      move(1 / fps);
      if (draw) app.draw();
      return q ? app.pipeline.renderer.domElement.toDataURL('image/jpeg', q).split(',')[1] : null;
    },
    people() {
      const c = app.camera.position, near = (p) => Math.hypot(p.x - c.x, p.z - c.z);
      let m = 99;
      for (const n of app.npcs.npcs) if (n.character.root.visible && Math.abs(n.character.root.position.y - c.y) < 3) m = Math.min(m, near(n.character.root.position));
      for (const s of app.events.scenes) for (const p of s.people) if (Math.abs(p.position[1] - c.y) < 3) m = Math.min(m, Math.hypot(p.position[0] - c.x, p.position[2] - c.z));
      let v = 99;
      for (const o of app.traffic?.drivers.vehicles ?? []) if (Math.abs(o.y - c.y) < 4) v = Math.min(v, near(o));
      return [m, v];
    },
  };
});

const all = { ...VIEWS, ...Object.fromEntries(SHOTS.map((s) => [s.id, s])) };
for (const id of job.shots) {
  const shot = { seconds: 2, ...all[id] };
  const total = Math.round(shot.seconds * job.fps);
  const save = (name, picture) => writeFileSync(`${out}/${name}.jpg`, Buffer.from(picture, 'base64'));
  const ends = job.look === 'ends';
  let begun = Date.now();
  await page.evaluate(([s, dt, drawn]) => window.__film.start(s, dt, drawn), [shot, 1 / job.fps, ends ? 6 : Math.min(job.fps, 24)]);
  console.log(id, 'started in', Date.now() - begun, 'ms');
  begun = Date.now();
  if (ends) {
    const wanted = shot.camera.length > 1 ? (job.at ?? [0, 1]).map((u) => Math.round(u * (total - 1))) : [0];
    let from = 0;
    for (const [k, i] of wanted.entries()) {
      const settle = Math.max(from, i - 6), t = Date.now();
      save(`${id}_${k}`, await page.evaluate(([s, a, c, b, fps, q]) => {
        window.__film.skip(s, a, c, fps);
        for (let n = c; n < b; n++) window.__film.frame(s, n, fps);
        return window.__film.frame(s, b, fps, true, q);
      }, [shot, from, settle, i, job.fps, job.jpeg]));
      console.log(id, k, 'nearest person', (await page.evaluate(() => window.__film.people())).map((v) => v.toFixed(1)).join(' m, vehicle '), 'm,', i - settle + 1, 'frames in', Date.now() - t, 'ms');
      from = i + 1;
    }
    continue;
  }
  const [a, b] = job.slice ?? [0, total];
  const dir = `${out}/${id}`;
  mkdirSync(dir, { recursive: true });
  if (a > 0) await page.evaluate(([s, n, settle, fps]) => {
    window.__film.skip(s, 0, settle, fps);
    for (let i = settle; i < n; i++) window.__film.frame(s, i, fps);
  }, [shot, a, Math.max(0, a - 24), job.fps]);
  let nearest = [99, 99];
  for (let i = a; i < b; i++) {
    save(`${id}/${String(i - a).padStart(4, '0')}`, await page.evaluate(([s, n, fps, q]) => window.__film.frame(s, n, fps, true, q), [shot, i, job.fps, job.jpeg]));
    (await page.evaluate(() => window.__film.people())).forEach((v, k) => (nearest[k] = Math.min(nearest[k], v)));
    if (i % 15 === 0) console.log(id, i, Math.round((Date.now() - begun) / (i - a + 1)), 'ms a frame');
  }
  console.log(id, 'nearest person', nearest.map((v) => v.toFixed(1)).join(' m, vehicle '), 'm');
  if (job.encode) {
    const name = job.slice ? `${id}_${String(a).padStart(4, '0')}` : id;
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-framerate', String(job.fps), '-i', `${dir}/%04d.jpg`, '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', String(job.crf ?? 11), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', `${out}/${name}.mp4`]);
    rmSync(dir, { recursive: true });
  }
}
await browser.close();
