// Put a WAV (or any audio) under an MP4: video stream copied untouched, audio → AAC 192k 48 kHz.
// Usage: node tools/mux.mjs <video.mp4> <audio.wav> <out.mp4> [--offset S]
// Output length is always the video length: longer audio is cut, shorter audio is padded with silence.
import { mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { ffmpeg, mediaInfo, fmt } from './lib/media.mjs';

const args = process.argv.slice(2);
const offsetAt = args.indexOf('--offset');
const offset = offsetAt >= 0 ? Number(args.splice(offsetAt, 2)[1]) : 0;
const [video, audio, out] = args;
if (!video || !audio || !out) { console.error('usage: mux.mjs <video.mp4> <audio.wav> <out.mp4> [--offset S]'); process.exit(2); }
if (resolve(out) === resolve(video)) { console.error('out must differ from the input video'); process.exit(2); }

try {
  const source = mediaInfo(video);
  const sound = mediaInfo(audio);
  if (!source.video) throw new Error(`${video} has no video stream`);
  if (!sound.audio) throw new Error(`${audio} has no audio stream`);
  const length = source.video.duration || source.duration;

  // adelay/atrim place the audio; apad + -t make it exactly as long as the picture.
  const filters = [];
  if (offset > 0) filters.push(`adelay=${Math.round(offset * 1000)}:all=1`);
  if (offset < 0) filters.push(`atrim=start=${-offset}`, 'asetpts=PTS-STARTPTS');
  filters.push('apad', `atrim=0:${length}`);

  mkdirSync(dirname(resolve(out)), { recursive: true });
  ffmpeg(['-i', video, '-i', audio, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
    '-af', filters.join(','), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
    '-t', String(length), '-movflags', '+faststart', out]);

  const result = mediaInfo(out);
  const drift = Math.abs((result.audio?.duration ?? 0) - result.video.duration);
  console.log(`saved ${out}`);
  console.log(`  video ${source.video.width}x${source.video.height} ${fmt(source.video.fps, 2)} fps ${fmt(length)} s (stream copy)`);
  console.log(`  audio ${fmt(sound.audio.duration)} s in → ${result.audio.codec} ${result.audio.sampleRate} Hz ${fmt(result.audio.duration)} s out` +
    (sound.audio.duration > length + 0.01 ? '  (cut to video)' : sound.audio.duration < length - 0.01 ? '  (padded with silence)' : ''));
  if (drift > 1 / (source.video.fps || 30)) console.warn(`  warning: audio/video length differ by ${fmt(drift)} s`);
} catch (error) { console.error(`mux: ${error.message}`); process.exit(1); }
