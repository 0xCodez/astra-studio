// ffprobe report + first/last frame check for a delivered video.
// Usage: node tools/probe.mjs <video> [--json] [--expect-fps N] [--expect-dur S] [--expect-size WxH]
// Writes <name>.first.jpg and <name>.last.jpg (long side ≤ 1000 px) next to the video.
// Exit code 1 when a check fails (missing video, odd size, VFR, frame count off, expectations).
import { ffmpeg, mediaInfo, sibling, capLongSide, fmt } from './lib/media.mjs';

const PREVIEW_MAX = 1000;
const args = process.argv.slice(2);
const takeSwitch = name => { const i = args.indexOf(name); if (i < 0) return false; args.splice(i, 1); return true; };
const takeOption = name => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1]; };
const asJson = takeSwitch('--json');
const expectFps = takeOption('--expect-fps');
const expectDur = takeOption('--expect-dur');
const expectSize = takeOption('--expect-size');
const [file] = args;
if (!file) { console.error('usage: probe.mjs <video> [--json] [--expect-fps N] [--expect-dur S] [--expect-size WxH]'); process.exit(2); }

try {
  const info = mediaInfo(file);
  const checks = [];
  const check = (ok, text) => checks.push({ ok, text });
  const v = info.video;
  check(!!v, 'has a video stream');
  if (v) {
    const expected = Math.round(v.duration * v.fps);
    check(Math.abs(expected - v.frames) <= 1, `frame count ${v.frames} ≈ duration × fps (${expected})`);
    check(v.width % 2 === 0 && v.height % 2 === 0, `even dimensions ${v.width}x${v.height}`);
    check(!v.rFps || Math.abs(v.rFps - v.fps) < 0.01, `constant frame rate (r ${fmt(v.rFps, 3)} / avg ${fmt(v.fps, 3)})`);
    if (v.pixFmt !== 'yuv420p' && v.codec === 'h264') check(false, `pix_fmt ${v.pixFmt} (yuv420p plays everywhere)`);
    if (expectFps) check(Math.abs(v.fps - Number(expectFps)) < 0.01, `fps ${fmt(v.fps, 3)} = ${expectFps}`);
    if (expectDur) check(Math.abs(v.duration - Number(expectDur)) <= 1 / v.fps, `duration ${fmt(v.duration)} = ${expectDur} s`);
    if (expectSize) check(`${v.width}x${v.height}` === expectSize, `size ${v.width}x${v.height} = ${expectSize}`);
    if (info.audio) check(Math.abs(info.audio.duration - v.duration) <= 1 / v.fps + 0.03, `audio length ${fmt(info.audio.duration)} ≈ video ${fmt(v.duration)}`);

    // First and last decoded frames as small JPEGs for a visual check.
    const first = sibling(file, 'first.jpg');
    const last = sibling(file, 'last.jpg');
    ffmpeg(['-i', file, '-frames:v', '1', '-vf', capLongSide(PREVIEW_MAX), '-q:v', '3', first]);
    // -sseof seeks near the end; -update 1 keeps overwriting so the file ends as the very last frame.
    ffmpeg(['-sseof', String(-Math.min(1, v.duration)), '-i', file, '-vf', capLongSide(PREVIEW_MAX), '-q:v', '3', '-update', '1', last]);
    info.previews = { first, last };
  }
  info.checks = checks;
  info.pass = checks.every(c => c.ok);

  if (asJson) console.log(JSON.stringify(info, null, 2));
  else {
    console.log(`# probe ${file}`);
    console.log(`container  ${info.format}, ${fmt(info.duration)} s, ${(info.size / 1e6).toFixed(2)} MB`);
    if (v) console.log(`video      ${v.codec} ${v.width}x${v.height} ${v.pixFmt}, ${fmt(v.fps, 3)} fps, ${v.frames} frames, ${fmt(v.duration)} s, ${(v.bitrate / 1e6).toFixed(2)} Mb/s`);
    console.log(`audio      ${info.audio ? `yes: ${info.audio.codec} ${info.audio.sampleRate} Hz ${info.audio.channels} ch (${info.audio.layout ?? '?'}), ${fmt(info.audio.duration)} s, ${Math.round(info.audio.bitrate / 1000)} kb/s` : 'no'}`);
    if (info.previews) console.log(`frames     ${info.previews.first}\n           ${info.previews.last}`);
    for (const c of checks) console.log(`${c.ok ? 'ok  ' : 'FAIL'}  ${c.text}`);
    console.log(info.pass ? 'PASS' : 'FAIL');
  }
  process.exit(info.pass ? 0 : 1);
} catch (error) { console.error(`probe: ${error.message}`); process.exit(1); }
