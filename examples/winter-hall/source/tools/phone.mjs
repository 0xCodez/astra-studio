// Phone-size check: how the video reads at 360 px wide, plus contact sheets for silhouettes.
// Usage: node tools/phone.mjs <video> [--width 360] [--tiles 12] [--cols 4]
// Writes next to the video:
//   <name>.phone.mp4        downscaled copy (audio kept)
//   <name>.phone-sheet.png  evenly spaced frames at phone size
//   <name>.phone-sil.png    the same frames as a mask: white = differs from the background
//                           (luma estimated from the first frame's corners), black = background.
//                           Does the silhouette still read with no color and no texture?
// --sil-threshold L: luma distance (0–255) that counts as "not background" (default 14).
import { ffmpeg, mediaInfo, sibling, fmt } from './lib/media.mjs';

const GAP = 4;
const CORNER = 16; // px square sampled in each corner of the first frame to estimate background luma

const args = process.argv.slice(2);
const takeOption = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args.splice(i, 2)[1]; };
const width = Number(takeOption('--width', 360));
const tiles = Number(takeOption('--tiles', 12));
const cols = Number(takeOption('--cols', 4));
const silThreshold = Number(takeOption('--sil-threshold', 14));
const [file] = args;
if (!file) { console.error('usage: phone.mjs <video> [--width 360] [--tiles 12] [--cols 4]'); process.exit(2); }

// Median luma of the four corner patches of frame 0.
function backgroundLuma(video, { width: w, height: h }) {
  const crops = [[0, 0], [w - CORNER, 0], [0, h - CORNER], [w - CORNER, h - CORNER]]
    .map(([x, y], k) => `[0:v]crop=${CORNER}:${CORNER}:${x}:${y}[c${k}]`).join(';');
  const raw = ffmpeg(['-i', video, '-filter_complex', `${crops};[c0][c1][c2][c3]hstack=4,format=gray`,
    '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { binary: true });
  const values = [...raw].sort((a, b) => a - b);
  return values[Math.floor(values.length / 2)];
}

try {
  const info = mediaInfo(file);
  if (!info.video) throw new Error(`${file} has no video stream`);
  const { frames, fps, duration } = info.video;
  const rows = Math.ceil(tiles / cols);
  const step = Math.max(1, Math.floor((frames - 1) / Math.max(1, tiles - 1))); // first … near-last frame
  const scale = `scale=${width}:-2:flags=area`;

  const phone = sibling(file, 'phone.mp4');
  ffmpeg(['-i', file, '-vf', scale, '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p',
    ...(info.audio ? ['-c:a', 'aac', '-b:a', '128k'] : ['-an']), '-movflags', '+faststart', phone]);

  // Every `step`-th frame, tiled; frame numbers kept in the log so a note can cite them.
  const pick = `select='not(mod(n\\,${step}))',${scale}`;
  const tile = `tile=${cols}x${rows}:padding=${GAP}:margin=${GAP}:color=0x202024`;
  const sheet = sibling(file, 'phone-sheet.png');
  const sil = sibling(file, 'phone-sil.png');
  ffmpeg(['-i', file, '-vf', `${pick},${tile}`, '-fps_mode', 'vfr', '-frames:v', '1', sheet]);
  const background = backgroundLuma(file, info.video);
  const mask = `format=gray,lut=y='if(gt(abs(val-${background})\\,${silThreshold})\\,255\\,0)'`;
  ffmpeg(['-i', file, '-vf', `${pick},${mask},${tile}`, '-fps_mode', 'vfr', '-frames:v', '1', sil]);

  const picked = Array.from({ length: Math.min(tiles, Math.ceil(frames / step)) }, (_, k) => k * step);
  console.log(`saved ${phone}  (${width} px wide)`);
  console.log(`saved ${sheet}`);
  console.log(`saved ${sil}  (background luma ${background}, threshold ±${silThreshold})`);
  console.log(`tiles ${cols}x${rows}, frames ${picked.join(', ')}  (t = ${picked.map(f => fmt(f / fps, 2)).join(', ')} s of ${fmt(duration, 2)})`);
  console.log('check: silhouette reads, horizon level, contacts with the floor, what glossy surfaces reflect');
} catch (error) { console.error(`phone: ${error.message}`); process.exit(1); }
