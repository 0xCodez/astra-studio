// Shared helpers for the media tools: run ffmpeg/ffprobe/python cross-platform, read stream info.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { basename, dirname, extname, join } from 'node:path';

// Run a command, fail loudly with its stderr tail. Returns stdout (string, or Buffer with { binary }).
export function run(command, args, { binary = false, input = undefined, maxBuffer = 1 << 30 } = {}) {
  const result = spawnSync(command, args, { encoding: binary ? 'buffer' : 'utf8', maxBuffer, input });
  if (result.error) throw new Error(`${command}: ${result.error.message}`);
  if (result.status !== 0) {
    const stderr = String(result.stderr ?? '').trim().split('\n').slice(-8).join('\n');
    throw new Error(`${command} exited ${result.status}\n${stderr}`);
  }
  return result.stdout;
}

export const ffmpeg = (args, opts) => run('ffmpeg', ['-hide_banner', '-y', '-loglevel', 'error', ...args], opts);

export function probe(file) {
  if (!existsSync(file)) throw new Error(`no such file: ${file}`);
  return JSON.parse(run('ffprobe', ['-v', 'error', '-show_format', '-show_streams', '-of', 'json', file]));
}

const ratio = value => {
  if (!value || value === '0/0') return null;
  const [num, den] = String(value).split('/').map(Number);
  return den ? num / den : num;
};

// Summary of the first video stream and first audio stream.
export function mediaInfo(file, { countFrames = true } = {}) {
  const data = probe(file);
  const video = data.streams.find(s => s.codec_type === 'video' && !s.disposition?.attached_pic);
  const audio = data.streams.find(s => s.codec_type === 'audio');
  const info = { file, format: data.format.format_name, duration: Number(data.format.duration ?? 0), size: Number(data.format.size ?? 0), video: null, audio: null };
  if (video) {
    let frames = Number(video.nb_frames ?? NaN);
    if (!Number.isFinite(frames) && countFrames) {
      const counted = JSON.parse(run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-count_packets',
        '-show_entries', 'stream=nb_read_packets', '-of', 'json', file]));
      frames = Number(counted.streams?.[0]?.nb_read_packets ?? NaN);
    }
    info.video = {
      codec: video.codec_name, width: video.width, height: video.height, pixFmt: video.pix_fmt,
      fps: ratio(video.avg_frame_rate) ?? ratio(video.r_frame_rate), rFps: ratio(video.r_frame_rate),
      frames, duration: Number(video.duration ?? info.duration), bitrate: Number(video.bit_rate ?? 0),
    };
  }
  if (audio) {
    info.audio = {
      codec: audio.codec_name, sampleRate: Number(audio.sample_rate), channels: audio.channels,
      layout: audio.channel_layout, duration: Number(audio.duration ?? info.duration), bitrate: Number(audio.bit_rate ?? 0),
    };
  }
  return info;
}

// <dir>/<name>.<suffix> next to the input file.
export function sibling(file, suffix) {
  return join(dirname(file), `${basename(file, extname(file))}.${suffix}`);
}

// Scale filter that keeps aspect and caps the long side (even dimensions for encoders).
export const capLongSide = max =>
  `scale='if(gte(iw,ih),min(${max},iw),-2)':'if(gte(iw,ih),-2,min(${max},ih))'`;

// First Python that has numpy (env PYTHON wins). Windows usually has `py -3` or `python`.
export function findPython() {
  const candidates = [process.env.PYTHON && [process.env.PYTHON], ['python3'], ['python'], ['py', '-3']].filter(Boolean);
  let fallback = null;
  for (const [command, ...prefix] of candidates) {
    const probeRun = spawnSync(command, [...prefix, '-c', 'import sys, numpy; print(sys.version.split()[0], numpy.__version__)'], { encoding: 'utf8' });
    if (probeRun.status === 0) {
      const [version, numpy] = probeRun.stdout.trim().split(' ');
      return { command, prefix, version, numpy };
    }
    const bare = spawnSync(command, [...prefix, '--version'], { encoding: 'utf8' });
    if (!fallback && bare.status === 0) fallback = { command, prefix, version: (bare.stdout || bare.stderr).trim().split(' ')[1], numpy: null };
  }
  return fallback;
}

export const fmt = (value, digits = 3) => (Number.isFinite(value) ? Number(value).toFixed(digits) : 'n/a');
