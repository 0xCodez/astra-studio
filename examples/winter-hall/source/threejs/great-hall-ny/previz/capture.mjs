// Offline shot capture. Use the same stage as ?t=, with one Chromium load.
// The URL, ANGLE backend and the sample count can be set per machine.
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdirSync, writeFileSync } from 'node:fs';
import { TIMELINE, FPS as previewFPS } from './main.js';
import { FPS as finalFPS } from '../../../unreal/GreatHallNY/Scripts/flight.mjs';

const out = 'renders/great-hall-ny/previz';
const samples = Number(process.env.SAMPLES ?? 24);
if (!Number.isInteger(samples) || samples<1 || samples>64 || (samples>1 && samples%2)) {
  throw new Error('Use one sample or an even count from 2 to 64');
}
const url = new URL(process.env.SHOT_URL ?? 'http://localhost:5201/great-hall-ny/previz/');
const FPS = url.searchParams.get('flight') === 'smooth' ? finalFPS : previewFPS;
url.searchParams.set('capture','hd');
url.searchParams.set('samples',samples);
url.searchParams.set('t','0');
const count = Math.round(TIMELINE.duration * FPS);
const extraStills = new Set([12, 36, 60, 84, 108, 156, 180, 189, 196, 207, 228, 248, 252, 277,
  296, 305, 318, 328, 390, 414, 427, 492, 516, 535, 545, 555, 563, 587, 595, 609,
  660, 671, 675, 678, 684, 708, 732, 741, 756, 780, 795, 800, 806, 820, 828, 852].map(index => index * FPS / previewFPS));
extraStills.add(count - 1);
const metal = process.platform === 'darwin' && !process.env.CPU;
const args = metal ? ['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist'] :
  ['--use-angle=swiftshader','--enable-unsafe-swiftshader'];
const browser = await chromium.launch({ args });
const errors = [];
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', error => errors.push(error.message));
page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
mkdirSync(out + '/capture', { recursive: true });
const encoder = spawn('ffmpeg', [
  '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-vcodec', 'png', '-i', '-',
  '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
  '-c:v', 'libx264', '-crf', '15', '-color_primaries','bt709','-colorspace','bt709',
  '-color_trc','bt709','-movflags', '+faststart', out + '/picture.mp4',
], { stdio: ['pipe', 'inherit', 'inherit'] });
const done = once(encoder, 'exit');
try {
  await page.goto(url.href);
  await page.waitForFunction(() => window.__frameReady,null,{timeout:90000});
  const gpu = await page.evaluate(() => {
    const gl=document.querySelector('canvas').getContext('webgl2');
    const ext=gl.getExtension('WEBGL_debug_renderer_info');
    return gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
  });
  console.log({gpu,samples});
  const start = performance.now();
  const times = [];
  for (let i = 0; i < count; i++) {
    const before = performance.now();
    const encoded = await page.evaluate(frame => {
      window.renderFrame(frame);
      return document.querySelector('canvas').toDataURL('image/png').split(',')[1];
    }, i);
    if (errors.length) throw new Error(errors.join('\n'));
    const frame = Buffer.from(encoded, 'base64');
    if (i % FPS === 0 || extraStills.has(i)) {
      writeFileSync(out + '/capture/F' + i + '.png', frame);
    }
    if (!encoder.stdin.write(frame)) await once(encoder.stdin, 'drain');
    times.push(performance.now() - before);
    if ((i + 1) % 48 === 0) console.log(i + 1, '/', count, Math.round((performance.now() - start) / (i + 1)), 'ms/frame');
  }
  const duration = performance.now() - start;
  times.sort((a, b) => a - b);
  const metrics = { gpu, samples, frames: count, total_ms: duration, mean_ms: duration / count,
    median_ms: times[Math.floor(count / 2)], p95_ms: times[Math.floor(count * 0.95)], max_ms: times.at(-1) };
  console.log(metrics);
  writeFileSync(out + '/capture.json', JSON.stringify(metrics, null, 2) + '\n');
} finally {
  encoder.stdin.end();
  await browser.close();
}
const [code] = await done;
if (code !== 0) throw new Error('FFmpeg exited ' + code);
