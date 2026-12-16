// node unreal/GreatHallNY/Scripts/check.mjs  (from the project root)
import { writeFileSync, mkdirSync } from 'node:fs';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { OBB } from 'three/examples/jsm/math/OBB.js';
import { AXES, cameraAt, FPS, frames, LENS, TIMELINE, toThree } from './flight.mjs';
import { loadProps } from '../../../threejs/great-hall-ny/previz/props.js';
import { buildHall } from '../../../threejs/great-hall-ny/previz/hall.js';
import { CANDLE, ROOM, TABLE } from '../../../threejs/great-hall-ny/previz/layout.js';

const output = 'renders/great-hall-ny/hall/qa';
mkdirSync(output, { recursive: true });
const scene = new THREE.Scene();
const hall = buildHall(scene, await loadProps());
const samples = frames();
const write = (name, value) => writeFileSync(name, JSON.stringify(value, null, 2) + '\n');
const vector = point => new THREE.Vector3(...toThree(point));
const location = t => vector(cameraAt(t).position);
const last = samples.at(-1).frame;
assert.equal(samples.length,TIMELINE.duration*FPS);
const clear = {};
// The base of the fir is much wider than the crown. A single box treats the
// empty air above its lowest limbs as solid. Enclose each full triangle in
// one of the height bands, including limbs spanning several band boundaries.
function crownBounds(geometry) {
  const bands = Array.from({ length: 8 }, () => new THREE.Box3());
  const { position } = geometry.attributes;
  const { min, max } = geometry.boundingBox;
  const vertices = geometry.index?.count ?? position.count;
  const triangle = new THREE.Box3();
  const vertex = new THREE.Vector3();
  assert.equal(vertices % 3, 0);
  for (let i = 0; i < vertices; i += 3) {
    triangle.makeEmpty();
    for (let j = i; j < i + 3; j++) {
      vertex.fromBufferAttribute(position, geometry.index?.getX(j) ?? j);
      triangle.expandByPoint(vertex);
    }
    const height = (triangle.min.y - min.y) / (max.y - min.y);
    const band = Math.min(bands.length - 1, Math.floor(height * bands.length));
    bands[band].union(triangle);
  }
  return bands.filter(bounds => !bounds.isEmpty());
}
const solids = hall.solids.flatMap(({ geometry, matrix, group }) => {
  const bounds = group === 'orbit tree' ? crownBounds(geometry) : [geometry.boundingBox];
  return bounds.map(local => {
    const box = new OBB().fromBox3(local).applyMatrix4(matrix);
    local.getCenter(box.center).applyMatrix4(matrix);
    return { group, box };
  });
});
// A conservative closed capsule from wax base to above the wick, plus
// the complete oriented bounds of every non-particle instance in the hall.
const candleBoxes = hall.candles.map(([x, y, z]) => new THREE.Line3(
  vector([x, y, z - CANDLE.height]), vector([x, y, z + 0.04]),
));
const closest = new THREE.Vector3();
function record(group, frame, distance) {
  if (!clear[group] || clear[group].distance > distance) clear[group] = { frame, distance };
}
const subdivisions = 4;
let maxInterval = 0;
let previous = location(0);
for (let sub = 0; sub <= last * subdivisions; sub++) {
  const frame = sub / subdivisions;
  // Sequencer uses linear subframes between dense C5 samples.
  const first = Math.floor(frame);
  const centre = vector(samples[first].position).lerp(vector(samples[Math.min(last,first+1)].position), frame-first);
  maxInterval = Math.max(maxInterval, previous.distanceTo(centre));
  previous = centre;
  for (const { group, box } of solids) {
    box.clampPoint(centre, closest);
    record(group, frame, closest.distanceTo(centre));
  }
  for (const line of candleBoxes) {
    line.closestPointToPoint(centre, true, closest);
    record('floating', frame, closest.distanceTo(centre) - CANDLE.radius);
  }
}
// Every point on every linear subsegment is within its length of a tested endpoint.
for (const [name, result] of Object.entries(clear)) {
  result.lowerBound = result.distance - maxInterval;
  if (result.lowerBound < 0.4) console.error('Too close', name, result);
}
const velocity = (t, delta = 1e-5) =>
  location(t + delta).sub(location(t - delta)).divideScalar(2 * delta);
const speed = samples.map(({ frame }) => velocity(frame / FPS).length());
const length = samples.slice(1).reduce((sum, sample, i) =>
  sum + vector(sample.position).distanceTo(vector(samples[i].position)), 0);
const difference = speed.slice(1).map((v, i) => Math.abs(v - speed[i]));
const speedAtKeys = TIMELINE.keys.map(([time]) => {
  const epsilon = 1e-6;
  const left = location(time).sub(location(time - epsilon)).divideScalar(epsilon);
  const right = location(time + epsilon).sub(location(time)).divideScalar(epsilon);
  return { frame: time * FPS, speed: velocity(time).length(), jump: left.distanceTo(right) };
});
const roll = {};
const camera = new THREE.PerspectiveCamera(
  THREE.MathUtils.radToDeg(2 * Math.atan(LENS.sensor / (2 * samples[0].focal_length_mm * LENS.aspect))), LENS.aspect, 0.01, 60);
function useFrame(frame, measureRoll = true) {
  const { position, target, focal_length_mm } = samples[frame];
  camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(LENS.sensor / (2 * focal_length_mm * LENS.aspect)));
  camera.updateProjectionMatrix();
  camera.position.copy(vector(position));
  camera.lookAt(vector(target));
  camera.updateMatrixWorld();
  if (measureRoll) roll[frame] = THREE.MathUtils.radToDeg(Math.asin(camera.matrixWorld.elements[1]));
}
// Margins are fractions of the image dimensions. This is a frustum test,
// with occlusion checked separately on the rendered contact sheet.
function margin(points) {
  return Math.min(...points.map(point => {
    const ndc = vector(point).project(camera);
    assert(Math.abs(ndc.z) <= 1);
    return (1 - Math.max(Math.abs(ndc.x), Math.abs(ndc.y))) / 2;
  }));
}
const sides = [-1, 1];
const tabletop = x => TABLE.rows.flatMap(y =>
  sides.map(side => [x, y + side * TABLE.width / 2, TABLE.top]));
const landmarks = [
  ...tabletop(2 * ROOM.bay),
  ...sides.flatMap(side => [
    [3 * ROOM.bay, side * ROOM.halfWidth, 6.75],
    [5 * ROOM.bay, side * 3.65, 13.6],
    [ROOM.length, side * 3.5, 1], [ROOM.length, side * 3.5, 8.45],
  ]),
  [ROOM.length, 0, 13], [37, 0, 0], [37, 0, 9],
];
useFrame(0);
const opening = {
  firstFrameTableCornerMargin: margin(tabletop(TABLE.start)),
  lastWideFrame: Math.round(TIMELINE.beats.hall0[1] * FPS),
  minimumLandmarkMargin: 1,
};
for (let frame = 0; frame <= opening.lastWideFrame; frame++) {
  useFrame(frame, false);
  opening.minimumLandmarkMargin = Math.min(opening.minimumLandmarkMargin, margin(landmarks));
}

useFrame(TIMELINE.beats.flash672[0] * FPS);
useFrame(last);
useFrame(TIMELINE.beats.cloud504[0] * FPS);
const frustum = new THREE.Frustum().setFromProjectionMatrix(
  new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
const meshes = scene.children.filter(child => child.isMesh && child.userData.pass !== 'hide');
scene.updateMatrixWorld();
const ray = new THREE.Raycaster();
let inside = 0, visible = 0;
for (const flame of hall.candles) {
  const point = vector(flame);
  if (!frustum.containsPoint(point)) continue;
  inside++;
  const direction = point.clone().sub(camera.position);
  ray.far = direction.length() - 0.001;
  ray.set(camera.position, direction.normalize());
  if (!ray.intersectObjects(meshes, false).length) visible++;
}
const result = {
  subdivisions, maxInterval, clear, roll, opening, details: hall.metrics,
  candles: { total: hall.candles.length, inside, visible },
  metres: length, mean: length * FPS / last, peak: Math.max(...speed),
  maxStep: Math.max(...difference), maxStepFrame: difference.indexOf(Math.max(...difference)) + 1, speedAtKeys,
};
console.log(JSON.stringify({clear,opening,metres:length,peak:result.peak,inside,visible}));

write(output + '/checks.json', result);
writeFileSync(output + '/speed.csv', 'frame,time_s,speed_m_s\n' +
  speed.map((v, frame) => [frame, (frame / FPS).toFixed(6), v.toFixed(6)].join(',')).join('\n') + '\n');
write(output + '/candles.json', { axes: AXES, dimensions: CANDLE, flames: hall.candles });
write('assets/great-hall-ny/camera_path_smooth.json', {
  axes: AXES, fps: FPS, sensor_width_mm: LENS.sensor, aspect: LENS.aspect, frames: samples,
});
write(output + '/timing.json', { fps: FPS, ...TIMELINE.beats, duration: TIMELINE.duration, beat: TIMELINE.beat });

assert(opening.firstFrameTableCornerMargin > 0 && opening.minimumLandmarkMargin > 0, 'Opening frame');
assert(Object.values(clear).every(item=>item.lowerBound>=.4), 'Camera clearance');
