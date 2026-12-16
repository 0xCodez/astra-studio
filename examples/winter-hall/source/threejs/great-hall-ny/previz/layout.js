import { mulberry32, range } from '../../shared/prng.js';
import { cameraAt, FPS, LENS, TIMELINE } from './main.js';

export const ROOM = { length: 42, halfWidth: 6.75, wall: 11, ridge: 18, bay: 5.25, bays: 8 };
export const TABLE = { start: 6, end: 32, rows: [-4.5, -1.5, 1.5, 4.5], top: 0.76, width: 1.1 };
export const TREES = [
  // X, Y, model, horizontal and vertical scales. Match each light rig to its tree.
  [37, 0, '9m', 0.93, 1], [14, 5.78, '5m', 0.61, 0.9],
  [30, 5.78, '5m', 0.61, 0.9], [30, -5.78, '5m', 0.61, 0.9], [9, -5.78, '5m', 0.61, 0.9],
];
export const CANDLE = { count: 400, hanging: 318, radius: 0.026, height: 0.226, wick: 0.024 };
const SEED = 20271231;
const close = (a, b, distance) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 < distance ** 2;

// F504 looks back along −X. Project into that view once, leave all centres fixed in world space.
// This puts the densest part over the tables, behind the wide final move.
export function hangCandles() {
  const random = mulberry32(SEED);
  const path = Array.from({ length: FPS * TIMELINE.duration / 3 }, (_, i) => cameraAt(3 * i / FPS).position);
  const { position, target, focal_length_mm: lens } = cameraAt(TIMELINE.beats.cloud504[0]);
  const pitch = Math.atan2(target[2] - position[2], position[0] - target[0]);
  const halfWidth = LENS.sensor / (2 * lens);
  const halfHeight = halfWidth / LENS.aspect;
  const project = (depth, u, v) => [
    position[0] - depth * (Math.cos(pitch) - v * halfHeight * Math.sin(pitch)),
    position[1] - depth * u * halfWidth,
    position[2] + depth * (Math.sin(pitch) + v * halfHeight * Math.cos(pitch)),
  ];
  const candles = [project(1.24, -0.59, 0.26)];
  const projections = [[-0.59, 0.26]];
  const obscures = (front, rear) => {
    const t = (front[0] - position[0]) / (rear[0] - position[0]);
    if (t <= 0 || t >= 1) return false;
    const deltaY = front[1] - (position[1] + t * (rear[1] - position[1]));
    if (Math.abs(deltaY) > CANDLE.radius * 1.6) return false;
    const drop = front[2] - (position[2] + t * (rear[2] - position[2]));
    return drop > 0 && drop < CANDLE.height + CANDLE.radius;
  };
  const maxAttempts = 50000;
  const blocked = point => path.some(sample => close(sample, point, 0.87)) ||
    candles.some(other => close(other, point, 0.48));
  for (let i = 0; projections.length < CANDLE.hanging && i < maxAttempts; i++) {
    const u = range(random, -0.97, 0.97), v = range(random, -0.97, 0.97);
    const point = project(range(random, 2.1, 16), u, v);
    const [x, y, z] = point;
    if (z > 9 || z < 4.35 || Math.abs(y) > 4.92 || x < 6.2 || blocked(point)) continue;
    if (Math.hypot((u + 0.59) * LENS.aspect, v - 0.26) < 0.29) continue;
    if (projections.some(([a, b]) => Math.hypot((u - a) * LENS.aspect, v - b) < 0.07)) continue;
    if (candles.some(other => obscures(point, other) || obscures(other, point))) continue;
    candles.push(point);
    projections.push([u, v]);
  }
  if (projections.length !== CANDLE.hanging) throw new Error('Not enough free space in the upper cloud');
  for (let i = 0; candles.length < CANDLE.count && i < maxAttempts; i++) {
    const x = range(random, 20, 32);
    const y = range(random, 1.25 + 0.105 * (x - 20), 5.1) * (i % 2 ? -1 : 1);
    const point = [x, y, range(random, 4.4, 8.95)];
    if (!blocked(point)) candles.push(point);
  }
  if (candles.length !== CANDLE.count) throw new Error('Incomplete candle field');
  return candles;
}
