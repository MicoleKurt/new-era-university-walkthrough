const { chromium } = require('playwright'); const fs = require('fs'); const r = require('./page_request.json'); fs.mkdirSync('shots', { recursive: true }); const log = [], say = (...a) => { console.log(...a); log.push(a.join(' ')); fs.writeFileSync('shots/log.txt', log.join('\n')); };
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const size of r.size.split(',')) for (const q of r.quality) {
    const [width, height] = size.split('x').map(Number), p = await b.newPage({ viewport: { width, height } }); await p.addInitScript(() => { const L = (window.TEXLOG = {}), P = WebGL2RenderingContext.prototype; const add = (k, bytes) => { const e = (L[k] ??= [0, 0]); e[0]++; e[1] += bytes; };
      const st = P.texStorage2D; P.texStorage2D = function (t, l, f, w, h) { add(`storage ${w}x${h} f${f.toString(16)}`, w * h); return st.apply(this, arguments); };
      const ti = P.texImage2D; P.texImage2D = function (t, l, f, w, h) { if (l === 0 && arguments.length > 6) add(`image ${w}x${h} f${f.toString(16)}`, w * h); return ti.apply(this, arguments); }; const s3 = P.texStorage3D; P.texStorage3D = function (t, l, f, w, h, d) { add(`storage3 ${w}x${h}x${d}`, w * h * d); return s3.apply(this, arguments); }; }); p.on('pageerror', (e) => say('page error', String(e.stack).slice(0, 300))); p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) say(m.type(), m.text().slice(0, 240)); });
    const t0 = Date.now(); await p.goto(`http://localhost:4190/?quality=${q}`, { timeout: 120000 }); await p.waitForFunction('window.__walk', null, { timeout: 300000 }); say(q, size, 'started after', Date.now() - t0, 'ms');
    if (r.shots.includes('start')) { await p.waitForTimeout(9000); await p.screenshot({ path: `shots/start_${q}_${width}.png`, timeout: 240000 }); say('start screen'); r.shots = r.shots.filter((x) => x !== 'start'); }
    await p.evaluate(async () => { window.STOPS = (await (await fetch('./data/campus.json')).json()).stops; __walk.freeze(true); document.getElementById('ui').style.display = 'none'; }); await p.waitForFunction(() => window.__walk?.complete, null, { timeout: 300000 }); say('complete after', Date.now() - t0, 'ms');
    for (const time of r.time) { await p.evaluate((t) => __walk.setTime(t, true), time);
      for (const [i, s] of r.shots.entries()) try {
        const info = await p.evaluate((v) => { if (typeof v === 'string') { const c = window.STOPS.find((q) => q.id === v).camera; const fov = (2 * Math.atan(Math.tan((94 * Math.PI) / 360) * innerHeight / innerWidth) * 180) / Math.PI; __walk.photograph(...c.position, ...c.target, fov); } else __walk.photograph(...v); return JSON.stringify(__walk.info ?? {}); }, s.includes(',') ? s.split(',').map(Number) : s);
        const f = `${time}_${q}${r.size.includes(',') ? '_' + size : ''}_${s.includes(',') ? 'v' + i : s}.png`; await p.screenshot({ path: 'shots/' + f, timeout: 240000 }); say(f, info);
      } catch (e) { say('failed', s, String(e).slice(0, 200)); } }
    say('textures', JSON.stringify(await p.evaluate(() => Object.entries(TEXLOG).sort((a, b) => b[1][0] - a[1][0]).slice(0, 25)))); say('memory MB', await p.evaluate(() => Math.round((performance.memory?.usedJSHeapSize ?? 0) / 1e6))); await p.close();
  }
  await b.close();
})().catch((e) => { say('stopped', String(e).slice(0, 500)); process.exit(1); });
