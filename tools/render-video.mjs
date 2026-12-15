// Render a deterministic ?t= scene to MP4, frame by frame.
// Usage: node tools/render-video.mjs <url> <out.mp4> [duration=5] [fps=30]
import { chromium } from 'playwright';
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';

const [url, out, duration = '5', fps = '30'] = process.argv.slice(2);
if (!url || !out) { console.error('usage: render-video.mjs <url> <out.mp4> [duration] [fps]'); process.exit(2); }
mkdirSync(dirname(out), { recursive: true });
const total = Math.round(Number(duration) * Number(fps));
const dir = mkdtempSync(join(tmpdir(), 'astra-frames-'));

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message));

for (let i = 0; i < total; i++) {
  const u = new URL(url); u.searchParams.set('t', (i / Number(fps)).toFixed(4));
  await page.goto(u.href);
  await page.waitForFunction(() => window.__frameReady === true, null, { timeout: 30000 });
  await page.screenshot({ path: join(dir, `f${String(i).padStart(4, '0')}.png`) });
  if (i % 15 === 0) console.log(`frame ${i}/${total}`);
}
await browser.close();
if (errors.length) { console.error('page errors:\n' + errors.join('\n')); process.exit(1); }

execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', fps, '-i', join(dir, 'f%04d.png'),
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-movflags', '+faststart', out]);
rmSync(dir, { recursive: true, force: true });
console.log('saved', out);
