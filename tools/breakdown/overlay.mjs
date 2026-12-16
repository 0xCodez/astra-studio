// Darken a clay render with a line mask: out = clay × (1 − strength × mask).
// For engines that render wireframe as a separate pass (UE: white lines on black, see README).
// Usage: node tools/breakdown/overlay.mjs <clay.mp4> <wire-mask.mp4> <out.mp4> [--strength 0.85]
import { ffmpeg, mediaInfo, fmt } from '../lib/media.mjs';

const args = process.argv.slice(2);
const at = args.indexOf('--strength');
const strength = at >= 0 ? Number(args.splice(at, 2)[1]) : 0.85;
const [clay, mask, out] = args;
if (!clay || !mask || !out) { console.error('usage: overlay.mjs <clay.mp4> <wire-mask.mp4> <out.mp4> [--strength 0.85]'); process.exit(2); }

try {
  const { width, height, fps } = mediaInfo(clay).video;
  // Luma of the mask scales the clay's luma down; chroma is neutralised where lines are.
  const graph = `[1:v]scale=${width}:${height},fps=${fps},format=yuv444p[m];[0:v]format=yuv444p[c];` +
    `[c][m]blend=c0_expr='A*(1-${strength}*B/255)':c1_expr='128+(A-128)*(1-${strength}*B/255)':c2_expr='128+(A-128)*(1-${strength}*B/255)':shortest=1,format=yuv420p`;
  ffmpeg(['-i', clay, '-i', mask, '-filter_complex', graph, '-an', '-c:v', 'libx264', '-crf', '16', '-movflags', '+faststart', out]);
  const result = mediaInfo(out).video;
  console.log(`saved ${out}  ${result.width}x${result.height} ${fmt(result.duration, 2)} s  (strength ${strength})`);
} catch (error) { console.error(`overlay: ${error.message}`); process.exit(1); }
