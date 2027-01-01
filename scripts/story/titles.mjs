// Draws the words of the film as pictures with a clear background: node scripts/story/titles.mjs OUT
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { chromium } from 'playwright-core';

const out = process.argv[2];
mkdirSync(out, { recursive: true });
const require = createRequire(import.meta.url);
const font = (name, file) => `@font-face{font-family:${name};font-weight:200 900;src:url(data:font/woff2;base64,${readFileSync(require.resolve(file)).toString('base64')})}`;
const css = `${font('CampusSerif', '@fontsource-variable/source-serif-4/files/source-serif-4-latin-opsz-normal.woff2')}${font('CampusSans', '@fontsource-variable/overpass/files/overpass-latin-wght-normal.woff2')}
*{margin:0;box-sizing:border-box}body{width:1080px;height:1920px;position:relative;color:#fff;text-align:center;-webkit-font-smoothing:antialiased;text-shadow:0 2px 22px rgba(0,0,0,.38),0 1px 3px rgba(0,0,0,.35)}
div{position:absolute;left:90px;right:90px}.serif{font-family:CampusSerif;font-optical-sizing:auto}.sans{font-family:CampusSans}`;
const PAGES = {
  open: `<div style="left:0;right:0;top:0;height:900px;background:linear-gradient(rgba(8,20,40,.5),rgba(8,20,40,.34) 55%,rgba(8,20,40,0))"></div><div class="serif" style="top:330px;font-size:82px;font-weight:500;letter-spacing:.055em;line-height:1.16">NEW ERA<br>UNIVERSITY</div>
    <div style="top:541px;left:490px;right:490px;height:2px;background:#fff;opacity:.85"></div>
    <div class="sans" style="top:572px;font-size:35px;font-weight:420;letter-spacing:.2em;text-indent:.2em">Quezon City</div>`,
  end: `<div class="serif" style="top:285px;font-size:68px;font-weight:480;letter-spacing:.008em">Walk the campus online</div>
    <div style="top:388px;left:490px;right:490px;height:2px;background:#fff;opacity:.8"></div>
    <div class="sans" style="top:418px;font-size:39px;font-weight:480;letter-spacing:.012em;line-height:1.4">micolekurt.github.io/<br>new-era-university-walkthrough</div>`,
  honest: `<div style="left:0;right:0;top:1180px;height:740px;background:linear-gradient(rgba(6,8,14,0),rgba(6,8,14,.62) 48%,rgba(6,8,14,.66))"></div><div class="sans" style="top:1500px;font-size:33px;font-weight:500;letter-spacing:.03em">3D walkthrough made by a student</div>`,
};
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
for (const [name, body] of Object.entries(PAGES)) {
  await page.setContent(`<style>${css}</style>${body}`);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: `${out}/${name}.png`, omitBackground: true });
}
await browser.close();
