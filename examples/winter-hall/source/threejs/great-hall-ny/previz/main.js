import { lerp, smoothstep } from '../../shared/ease.js';

export const FPS = 24;
export const LENS = { sensor: 24.89, aspect: 16 / 9 };
export const AXES = {
  position: 'hall [x, y, z] in metres',
  target: 'hall [x, y, z] in metres',
  hall: 'X forward (doors to window), Y right, Z up',
  three: '[x, z, y]',
  ue: '[100*x, 100*y, 100*z] cm',
};

const toRadians = angle => angle * Math.PI / 180;

// One world-space path. Yaw is unwrapped through the turn below the ridge.
// Time in seconds, XYZ in metres, yaw and pitch in degrees, lens in mm,
// focus (also the target plane) in metres and aperture in f-stops.
export const TIMELINE = {
  duration: 864 / FPS, beat: 24 / FPS,
  beats: {
    hall0: [0, 48 / FPS], table48: [48 / FPS, 96 / FPS],
    tree144: [144 / FPS, 216 / FPS],
    sparks240: [240 / FPS, 288 / FPS], wall288: [288 / FPS, 336 / FPS],
    crest360: [360 / FPS, 432 / FPS], bells408: [408 / FPS, 672 / FPS],
    crane432: [432 / FPS, 576 / FPS], cloud504: [504 / FPS, 528 / FPS],
    dive576: [576 / FPS, 648 / FPS], breath648: [648 / FPS, 672 / FPS],
    flash672: [672 / FPS, 675 / FPS], settle675: [675 / FPS, 696 / FPS],
    snow672: [672 / FPS, 863 / FPS], release816: [816 / FPS, 863 / FPS],
    treeWave672: [672 / FPS, 792 / FPS], star792: [792 / FPS, 840 / FPS],
    narrowShutter: [132 / FPS, 158 / FPS], reopenShutter: [211 / FPS, 260 / FPS],
    emberFlight: [235 / FPS, 331 / FPS], crownDust: [502 / FPS, 614 / FPS],
    sparkTail: 16 / FPS, iceTail: 24 / FPS,
  },
  keys: [
    //             X      Y      Z    yaw   tilt   mm  focus   iris
    // Start inside the doors. Keep the far window on axis for the first
    // beat, then swing right and descend over the second row from the right.
    [  0 / FPS,  0.68,  0,    2.60,    0,   7.9,  11.35, 36.32, 5.6],
    [ 12 / FPS,  1.02,  0,    2.595,   0,   7.83, 11.36, 35.98, 5.6],
    [ 24 / FPS,  1.82,  0,    2.58,    0,   7.6,  11.4,  35.18, 5.6],
    [ 36 / FPS,  3.04,  0.09, 2.51, -0.15,  6.45, 11.75, 30.00, 5.3],
    [ 48 / FPS,  4.50,  0.37, 2.32, -0.45,  3.05, 12.75, 17.00, 4.8],
    [ 60 / FPS,  6.01,  0.85, 2.00,  0.65, -4.1,  14.8,   7.00, 4.0],
    [ 72 / FPS,  7.46,  1.29, 1.67,    6, -13,    17.3,   2.85, 3.2],
    [ 96 / FPS,  9.86,  1.69, 1.52,   26,  -7,    20,  2.4,  2.8],
    [120 / FPS, 11.36,  3.42, 1.75,   38,   5,    20,  3.1,  2.8],
    [144 / FPS, 12.24,  4.85, 1.92,   27,   8,    23,  1.44, 2.8],
    [168 / FPS, 12.97,  4.46, 2.16,   51,   3,    27,  1.22, 2.5],
    [192 / FPS, 14.00,  4.33, 2.39,   93,  -3,    29,  0.92, 2.5],
    [216 / FPS, 15.04,  4.43, 2.67,  117,   2,    24,  1.13, 2.8],
    [240 / FPS, 15.28,  4.67, 2.95,   68,  -2,    20,  1.25, 2.8],
    [264 / FPS, 15.91,  4.74, 3.40,   26,  29,    18,  1.75, 3.2],
    [288 / FPS, 17.15,  4.71, 4.46,   37,  31,    17,  2.4,  3.2],
    [312 / FPS, 18.88,  4.56, 5.34,   57,  23,    17,  2.15, 3.2],
    [336 / FPS, 20.62,  3.91, 5.27,   34, -24,    18,  3.8,  3.2],
    [360 / FPS, 21.97,  2.83, 4.01,   53, -24,    20,  3.4,  2.8],
    [384 / FPS, 23.14,  2.00, 2.88,   77, -12,    17,  4.2,  2.8],
    [408 / FPS, 24.31,  2.54, 2.45,   95,  -6,    16,  3.8,  2.8],
    [432 / FPS, 25.36,  3.69, 2.97,  123,   2,    23,  2.5,  2.8],
    [456 / FPS, 25.62,  3.12, 4.19,  158,  18,    18,  3.8,  2.8],
    [480 / FPS, 24.34,  1.34, 5.40,  177,  14,    17,  3.5,  2.8],
    [504 / FPS, 22.00,  0.15, 6.13,  180,   8,    16,  1.24, 2.8],
    [528 / FPS, 19.20, -0.83, 7.91,  192,  23,    16,  3.5,  3.2],
    [552 / FPS, 16.25, -1.64, 9.49,  213,  11,    16,  5.5,  4.0],
    [576 / FPS, 13.06, -1.85,10.28,  258, -31,    16,  5.5,  4.0],
    [600 / FPS, 10.72, -1.56, 9.14,  318, -43,    16,  7.5,  4.0],
    [624 / FPS, 10.30, -1.12, 6.48,  349, -16,    17, 12.0,  4.0],
    [648 / FPS, 11.94, -0.19, 4.07,  359,   0,    19, 19.0,  4.0],
    [672 / FPS, 13.64,  0,    2.91,  360,   5.2,  22, 23.36, 4.0],
    [720 / FPS, 15.90,  0,    2.30,  360,   7.3,  22, 21.1,  4.0],
    [768 / FPS, 17.84,  0,    2.00,  360,   8.8,  21, 19.16, 3.5],
    [816 / FPS, 19.38,  0,    1.83,  360,   9.7,  20, 17.62, 3.5],
    [863 / FPS, 20.10,  0,    1.78,  360,  10.0,  19.5, 16.9, 3.5],
  ],
};

export const phase = (range, time) => smoothstep(...range, time);
// Piecewise cubic Hermite with shared monotone tangents. The harmonic mean
// prevents dipping below the tabletop or overshooting a reversal on X.
function spline(rows) {
  const slopes = rows.slice(1).map((row, i) =>
    row.slice(1).map((value, j) => (value - rows[i][j + 1]) / (row[0] - rows[i][0])));
  const tangents = rows.map((row, i) => row.slice(1).map((_, j) => {
    const incoming = slopes[i - 1]?.[j] ?? 0;
    const outgoing = slopes[i]?.[j] ?? 0;
    if (incoming * outgoing <= 0) return 0;
    const before = row[0] - rows[i - 1][0];
    const after = rows[i + 1][0] - row[0];
    return 3 * (before + after) / ((2 * after + before) / incoming + (2 * before + after) / outgoing);
  }));
  return time => {
    const i = rows.findLastIndex(([key]) => key <= time);
    if (i < 0) return rows[0].slice(1);
    if (i === rows.length - 1) return rows[i].slice(1);
    const start = rows[i], end = rows[i + 1];
    const dt = end[0] - start[0];
    const u = (time - start[0]) / dt;
    return start.slice(1).map((value, j) =>
      lerp(value, end[j + 1], u * u * (3 - 2 * u)) +
      dt * u * (1 - u) * ((1 - u) * tangents[i][j] - u * tangents[i + 1][j]));
  };
}

const at = spline(TIMELINE.keys);
export function cameraAt(time) {
  const [x, y, z, yaw, pitch, focal, focus, aperture] = at(time);
  const horizontal = Math.cos(toRadians(pitch)) * focus;
  const target = [
    x + Math.cos(toRadians(yaw)) * horizontal,
    y + Math.sin(toRadians(yaw)) * horizontal,
    z + Math.sin(toRadians(pitch)) * focus,
  ];
  return { position: [x, y, z], target, focal_length_mm: focal, focus_distance_m: focus, aperture };
}

export const toThree = ([x, y, z]) => [x, z, y];
export const frames = () => Array.from({ length: TIMELINE.duration * FPS }, (_, frame) =>
  ({ frame, ...cameraAt(frame / FPS) }));

if (typeof window !== 'undefined') {
  // Keep the sampler importable from Node for the UE export. Defer scene
  // construction until this module has completed its own initialization.
  import('./stage.js').then(({ play }) => play());
}
