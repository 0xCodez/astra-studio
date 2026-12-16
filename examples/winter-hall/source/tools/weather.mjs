// The Vite shader and the Unreal materials share the exact same seeded noise.
import { execFileSync } from 'node:child_process';
import { statSync } from 'node:fs';
import { strict as assert } from 'node:assert';
const directory = 'renders/great-hall-ny/hall/build/';
const dimension = 512;
const rgba = directory+'weather.rgba';
assert.equal(statSync(rgba).size, dimension*dimension*4, 'The weather texture needs four bytes per pixel.');
execFileSync('ffmpeg',['-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba',
  '-video_size',[dimension,dimension].join('x'),'-i',rgba,'-frames:v','1',directory+'T_Weather.png'],{stdio:'inherit'});
