// Usage: npm run shot -- [url] [out.png] [times...]
// Captures a contact sheet of frames so a reviewer agent can check motion.
import { chromium } from 'playwright';
import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const [url = 'http://localhost:5173/', out = 'renders/threejs', ...times] = process.argv.slice(2);
const frames = times.length ? times.map(Number) : [0, 1, 2, 3];
mkdirSync(dirname(out), { recursive: true });

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => m.type() === 'error' && errors.push(m.text()));

for (const t of frames) {
  const u = new URL(url); u.searchParams.set('t', String(t));
  await page.goto(u.href);
  await page.waitForFunction(() => window.__frameReady === true, null, { timeout: 15000 });
  const file = `${out}-t${t}.png`;
  await page.screenshot({ path: file });
  console.log('saved', file);
}
await browser.close();
if (errors.length) { console.error('page errors:\n' + errors.join('\n')); process.exit(1); }
