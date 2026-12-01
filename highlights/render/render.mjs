// Renderiza cuadros 4K con Chromium headless.
// node render.mjs [--frames a,b,c] [--from N --to M] [--workers K] [--out DIR]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const edl = JSON.parse(fs.readFileSync(path.join(root, 'edl.json'), 'utf8'));
const logo = JSON.parse(fs.readFileSync(path.join(root, 'assets/brand/somos_paths.json'), 'utf8'));
for (const s of edl.shots) {
  if (s.kind === 'video') s.frames = fs.readdirSync(path.join(root, 'build/frames', s.id)).filter(f => f.endsWith('.jpg')).length;
}
const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, arr) => (v.startsWith('--') ? [...a, [v.slice(2), arr[i + 1]]] : a), []));
const total = Math.round(edl.total * edl.fps);
let frames = args.frames ? args.frames.split(',').map(Number)
  : Array.from({ length: (Number(args.to ?? total - 1) - Number(args.from ?? 0)) + 1 }, (_, i) => i + Number(args.from ?? 0));
const out = path.resolve(args.out ?? path.join(root, 'build/out'));
fs.mkdirSync(out, { recursive: true });
const workers = Number(args.workers ?? 3);
const quality = Number(args.quality ?? 97);

async function worker(list, id) {
  const browser = await chromium.launch({ args: ['--disable-gpu-vsync', '--force-color-profile=srgb'] });
  const page = await browser.newPage({ viewport: { width: edl.width, height: edl.height }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('pageerror', e));
  page.on('console', m => { if (m.type() === 'error') console.error('console', m.text()); });
  await page.goto('file://' + path.join(here, 'index.html'));
  await page.evaluate(([e, l]) => window.init(e, l), [edl, logo]);
  const t0 = Date.now();
  for (const [k, f] of list.entries()) {
    await page.evaluate(f => window.renderFrame(f), f);
    await page.screenshot({ path: path.join(out, String(f).padStart(5, '0') + '.jpg'), type: 'jpeg', quality });
    if (k % 25 === 0) console.log(`w${id} ${k + 1}/${list.length} f${f} ${((Date.now() - t0) / (k + 1) / 1000).toFixed(2)}s/f`);
  }
  await browser.close();
}
const chunks = Array.from({ length: workers }, () => []);
frames.forEach((f, i) => chunks[Math.floor(i * workers / frames.length)].push(f));
await Promise.all(chunks.filter(c => c.length).map((c, i) => worker(c, i)));
console.log('done', frames.length);
