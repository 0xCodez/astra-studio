// Pipeline smoke test: which tools exist, and does a 5 s clip make it through every engine?
// Usage: node tools/smoke.mjs [--port 5299] [--fps 30] [--skip threejs,blender]
//
// Three.js (always): Vite → 5 s render of threejs/_template → clay-pass frame → synth sound → mux → probe.
// Blender (if found on PATH, $BLENDER or a known install path): Workbench clay of a demo scene,
//   5 s at 24 fps, 320×180 → MP4 → probe.
// Unreal (detect only): engine path and version, whether an editor is running. Never launched.
// Writes renders/_smoke/REPORT.md (+ the clips). Exit 1 if a test that could run failed.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { findPython, mediaInfo, fmt } from './lib/media.mjs';

const OUT = 'renders/_smoke';
const CLIP_SECONDS = 5;
const BLENDER_FPS = 24;
const args = process.argv.slice(2);
const takeOption = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const port = Number(takeOption('--port', 5299));
const fps = Number(takeOption('--fps', 30));
const skip = new Set(takeOption('--skip', '').split(',').filter(Boolean));
const isWindows = process.platform === 'win32';
const require = createRequire(import.meta.url);

// ---------- detection ----------
const firstLine = text => String(text ?? '').trim().split('\n')[0].trim();
function version(command, versionArgs = ['--version']) {
  const result = spawnSync(command, versionArgs, { encoding: 'utf8', shell: isWindows && !command.includes('\\') && !command.includes('/') });
  if (result.error || result.status !== 0) return null;
  return firstLine(result.stdout || result.stderr);
}

function globDirs(parent, pattern) {
  try { return readdirSync(parent).filter(name => pattern.test(name)).map(name => join(parent, name)); } catch { return []; }
}

function findBlender() {
  const candidates = [process.env.BLENDER, 'blender'];
  if (process.platform === 'darwin') candidates.push('/Applications/Blender.app/Contents/MacOS/Blender');
  if (isWindows) {
    for (const root of ['C:\\Program Files\\Blender Foundation', 'D:\\Program Files\\Blender Foundation', 'D:\\Blender Foundation']) {
      candidates.push(...globDirs(root, /^Blender/).sort().reverse().map(dir => join(dir, 'blender.exe')));
    }
    candidates.push(...globDirs('D:\\', /^Blender/i).map(dir => join(dir, 'blender.exe')));
  }
  for (const candidate of candidates.filter(Boolean)) {
    if (candidate !== 'blender' && !existsSync(candidate)) continue;
    const found = version(candidate);
    if (found) return { path: candidate, version: found };
  }
  return null;
}

function findUnreal() {
  const roots = [process.env.UE_ROOT].filter(Boolean);
  if (process.platform === 'darwin') roots.push(...globDirs('/Users/Shared/Epic Games', /^UE_/));
  if (isWindows) {
    for (const parent of ['C:\\Program Files\\Epic Games', 'D:\\Program Files\\Epic Games', 'D:\\Epic Games', 'D:\\']) roots.push(...globDirs(parent, /^UE_/));
  }
  const engines = [];
  for (const root of roots) {
    const editor = isWindows ? join(root, 'Engine', 'Binaries', 'Win64', 'UnrealEditor.exe')
      : join(root, 'Engine', 'Binaries', 'Mac', 'UnrealEditor.app', 'Contents', 'MacOS', 'UnrealEditor');
    if (!existsSync(editor)) continue;
    let build = '?';
    try {
      const data = JSON.parse(readFileSync(join(root, 'Engine', 'Build', 'Build.version'), 'utf8'));
      build = `${data.MajorVersion}.${data.MinorVersion}.${data.PatchVersion}`;
    } catch { /* version file missing */ }
    engines.push({ root, editor, version: build });
  }
  return engines;
}

function unrealRunning() {
  if (isWindows) {
    const list = spawnSync('tasklist', ['/FO', 'CSV', '/NH'], { encoding: 'utf8' }).stdout ?? '';
    return /UnrealEditor/i.test(list);
  }
  const list = spawnSync('ps', ['-axo', 'comm'], { encoding: 'utf8' }).stdout ?? '';
  return /UnrealEditor/.test(list);
}

// Read node_modules/<name>/package.json directly: some packages (three) do not export it.
function packageVersion(name) {
  try { return JSON.parse(readFileSync(join('node_modules', name, 'package.json'), 'utf8')).version; } catch { return null; }
}

function chromiumStatus() {
  try {
    const { chromium } = require('playwright');
    const path = chromium.executablePath();
    return existsSync(path) ? `ok (${path.split(/[\\/]/).slice(-4, -1).join('/')})` : 'missing: run `npx playwright install chromium`';
  } catch (error) { return `playwright not installed (${error.message.split('\n')[0]})`; }
}

// ---------- helpers ----------
function node(script, scriptArgs) {
  const started = Date.now();
  const result = spawnSync(process.execPath, [script, ...scriptArgs], { encoding: 'utf8', maxBuffer: 1 << 26 });
  const output = `${result.stdout ?? ''}${result.stderr ?? ''}`.trim();
  if (result.status !== 0) throw new Error(`${script} failed:\n${output.split('\n').slice(-6).join('\n')}`);
  return { seconds: (Date.now() - started) / 1000, output };
}

function probeLine(file) {
  const info = mediaInfo(file);
  const v = info.video;
  const a = info.audio ? `${info.audio.codec} ${info.audio.sampleRate} Hz ${info.audio.channels} ch` : 'no audio';
  return `${v.width}x${v.height}, ${fmt(v.fps, 2)} fps, ${v.frames} frames, ${fmt(v.duration, 2)} s, ${a}`;
}

async function waitForServer(url, child, timeoutMs = 20000) {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    if (child.exitCode !== null) throw new Error(`vite exited with code ${child.exitCode} (port ${port} busy?)`);
    try { const response = await fetch(url); if (response.ok) return; } catch { /* not up yet */ }
    await new Promise(r => setTimeout(r, 250));
  }
  throw new Error(`vite did not answer on ${url}`);
}

// ---------- tests ----------
async function testThree(python) {
  const dir = join(OUT, 'threejs');
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const vite = spawn(process.execPath, [join('node_modules', 'vite', 'bin', 'vite.js'), 'threejs', '--port', String(port), '--strictPort', '--bypass-lock'],
    { stdio: ['ignore', 'pipe', 'pipe'] });
  const steps = [];
  try {
    const url = `http://localhost:${port}/_template/`;
    await waitForServer(url, vite);
    const video = join(dir, 'clip.mp4');
    const render = node('tools/render-video.mjs', [url, video, String(CLIP_SECONDS), String(fps)]);
    steps.push(`render ${CLIP_SECONDS} s @ ${fps} fps: ${fmt(render.seconds, 1)} s wall (${fmt((render.seconds * 1000) / (CLIP_SECONDS * fps), 0)} ms/frame)`);
    const pass = node('tools/screenshot.mjs', [`${url}?pass=clay`, join(dir, 'clay'), '2.5']);
    steps.push(`clay pass frame: ${fmt(pass.seconds, 1)} s → ${join(dir, 'clay-t2.5.png')}`);
    let final = video;
    if (python?.numpy) {
      const cues = join(dir, 'cues.json');
      writeFileSync(cues, JSON.stringify({ duration: CLIP_SECONDS, cues: [
        { t: 0, preset: 'drone', dur: CLIP_SECONDS, gain: -16, fade_in: 0.5, fade_out: 0.5 },
        { t: 1.5, preset: 'riser', dur: 1.5, align: 'end', gain: -8 },
        { t: 1.5, preset: 'hit', gain: -3 },
      ] }, null, 2));
      const wav = join(dir, 'mix.wav');
      const mix = spawnSync(python.command, [...python.prefix, 'tools/sound/mix.py', cues, '--out', wav], { encoding: 'utf8' });
      if (mix.status !== 0) throw new Error(`mix.py failed: ${mix.stderr.trim().split('\n').slice(-3).join(' ')}`);
      steps.push(`sound: ${firstLine(mix.stdout.split('\n').slice(-2).join('\n'))}`);
      final = join(dir, 'clip-sound.mp4');
      node('tools/mux.mjs', [video, wav, final]);
      steps.push(`mux → ${final}`);
    } else steps.push('sound: skipped (python with numpy not found)');
    const probe = node('tools/probe.mjs', [final, '--expect-dur', String(CLIP_SECONDS), '--expect-fps', String(fps)]);
    steps.push(`probe: ${probeLine(final)} — ${probe.output.trim().split('\n').pop()}`);
    return { status: 'PASS', steps, output: final };
  } finally {
    vite.kill();
  }
}

function testBlender(blender) {
  const dir = join(OUT, 'blender');
  rmSync(dir, { recursive: true, force: true });
  const started = Date.now();
  const frames = CLIP_SECONDS * BLENDER_FPS;
  const result = spawnSync(blender.path, ['-b', '--factory-startup', '-P', 'tools/breakdown/blender_passes.py', '--',
    '--demo', '--pass', 'clay', '--out', resolve(dir), '--res', '320x180', '--start', '1', '--end', String(frames), '--video'],
  { encoding: 'utf8', maxBuffer: 1 << 26 });
  const seconds = (Date.now() - started) / 1000;
  const video = join(dir, 'clay.mp4');
  if (result.status !== 0 || !existsSync(video)) {
    throw new Error(`blender failed (${result.status}): ${String(result.stderr || result.stdout).trim().split('\n').slice(-4).join(' ')}`);
  }
  const probe = node('tools/probe.mjs', [video, '--expect-dur', String(CLIP_SECONDS), '--expect-fps', String(BLENDER_FPS)]);
  return { status: 'PASS', output: video, steps: [
    `workbench clay, ${frames} frames 320×180: ${fmt(seconds, 1)} s wall incl. startup (${fmt((seconds * 1000) / frames, 0)} ms/frame)`,
    `probe: ${probeLine(video)} — ${probe.output.trim().split('\n').pop()}`,
  ] };
}

// ---------- run ----------
mkdirSync(OUT, { recursive: true });
const started = new Date();
const python = findPython();
const blender = findBlender();
const unreal = findUnreal();
const ueRunning = unreal.length ? unrealRunning() : false;
const tools = [
  ['node', process.version, process.execPath],
  ['npm', version('npm', ['-v']), ''],
  ['ffmpeg', version('ffmpeg', ['-hide_banner', '-version'])?.replace(/^ffmpeg version /, '').split(' ')[0], ''],
  ['ffprobe', version('ffprobe', ['-hide_banner', '-version'])?.replace(/^ffprobe version /, '').split(' ')[0], ''],
  ['python', python ? `${python.version}${python.numpy ? `, numpy ${python.numpy}` : ', **no numpy**'}` : null, python ? [python.command, ...python.prefix].join(' ') : ''],
  ['three', packageVersion('three'), ''],
  ['vite', packageVersion('vite'), ''],
  ['playwright', packageVersion('playwright'), chromiumStatus()],
  ['blender', blender?.version, blender?.path ?? ''],
  ...(unreal.length ? unreal.map(e => ['unreal', e.version, e.editor]) : [['unreal', null, '']]),
  ['git', version('git')?.replace('git version ', ''), ''],
];

const results = [];
async function attempt(name, available, fn, reason) {
  if (skip.has(name)) { results.push({ name, status: 'SKIP', steps: ['--skip'] }); return; }
  if (!available) { results.push({ name, status: 'N/A', steps: [reason] }); return; }
  const t0 = Date.now();
  try {
    const result = await fn();
    results.push({ name, ...result, seconds: (Date.now() - t0) / 1000 });
  } catch (error) {
    results.push({ name, status: 'FAIL', steps: [error.message], seconds: (Date.now() - t0) / 1000 });
  }
  const last = results.at(-1);
  console.log(`${name}: ${last.status}${last.seconds ? ` (${fmt(last.seconds, 1)} s)` : ''}`);
}

await attempt('threejs', true, () => testThree(python));
await attempt('blender', !!blender, () => testBlender(blender), 'blender not found (PATH, $BLENDER, known install paths)');
results.push({
  name: 'unreal', status: unreal.length ? 'DETECTED' : 'N/A',
  steps: unreal.length
    ? [`${unreal.map(e => `UE ${e.version} at ${e.root}`).join('; ')}`, ueRunning ? 'UnrealEditor is running: not touched' : 'editor not running; smoke never launches UE (render with the project scripts)']
    : ['no engine at $UE_ROOT or known install paths'],
});
console.log(`unreal: ${results.at(-1).status}${ueRunning ? ' (editor running)' : ''}`);

const lines = [
  '# Pipeline smoke report', '',
  `- date: ${started.toISOString()}`,
  `- host: ${process.platform} ${process.arch}, node ${process.version}`,
  `- command: \`npm run smoke${process.argv.length > 2 ? ' -- ' + process.argv.slice(2).join(' ') : ''}\``, '',
  '## Tools', '', '| tool | version | where / note |', '|---|---|---|',
  ...tools.map(([name, ver, where]) => `| ${name} | ${ver ?? '**not found**'} | ${where ?? ''} |`), '',
  '## Engines (5 s test each)', '', '| engine | status | time | output |', '|---|---|---|---|',
  ...results.map(r => `| ${r.name} | ${r.status} | ${r.seconds ? fmt(r.seconds, 1) + ' s' : ''} | ${r.output ?? ''} |`), '',
  ...results.flatMap(r => [`### ${r.name}`, '', ...r.steps.map(s => `- ${s.replaceAll('\n', ' ')}`), '']),
  '## Measured vs not', '',
  '- measured: wall time per test, ms/frame, ffprobe of every clip (duration, frames, fps, audio).',
  '- not checked here: picture quality (open the clips), UE rendering (detect only).', '',
];
writeFileSync(join(OUT, 'REPORT.md'), lines.join('\n'));
console.log(`saved ${join(OUT, 'REPORT.md')}`);
process.exit(results.some(r => r.status === 'FAIL') ? 1 : 0);
