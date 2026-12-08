// Renderiza las cortinillas: node render.mjs [--only 1-blanco,3-rosa] [--frames 0,10] [--out DIR]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const logo = JSON.parse(fs.readFileSync(path.join(root, 'assets/somos_paths.json'), 'utf8'));
const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, arr) => (v.startsWith('--') ? [...a, [v.slice(2), arr[i + 1]]] : a), []));
const DUR = 3.0, FPS = 30;
let jobs = [];
const [v0, v1] = (args.variants ?? '1-12').split('-').map(Number);
for (let v = v0; v <= v1; v++) for (const bg of ['blanco', 'rosa']) jobs.push({ variant: v, bg });
if (args.only) { const o = args.only.split(','); jobs = jobs.filter(j => o.includes(`${j.variant}-${j.bg}`)); }
const frames = args.frames ? args.frames.split(',').map(Number) : Array.from({ length: Math.round(DUR * FPS) }, (_, i) => i);
const outBase = path.resolve(args.out ?? path.join(root, 'build/frames'));

async function run(list) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2160, height: 3840 } });
  page.on('pageerror', e => console.error('pageerror', e));
  for (const j of list) {
    await page.goto('file://' + path.join(here, 'index.html'));
    await page.evaluate(([l, c]) => window.init(l, c), [logo, j]);
    const dir = path.join(outBase, `${j.variant}-${j.bg}`);
    fs.mkdirSync(dir, { recursive: true });
    for (const f of frames) {
      await page.evaluate(f => window.renderFrame(f), f);
      await page.screenshot({ path: path.join(dir, String(f).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 97 });
    }
    console.log('ok', j.variant, j.bg);
  }
  await browser.close();
}
const W = Number(args.workers ?? 4);
await Promise.all(Array.from({ length: W }, (_, i) => run(jobs.filter((_, k) => k % W === i))));
