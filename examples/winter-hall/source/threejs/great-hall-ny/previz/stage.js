import * as THREE from 'three';
import { cameraAt as finalCamera, FPS as finalFPS } from '../../../unreal/GreatHallNY/Scripts/flight.mjs';
import { createStage, run } from '../../shared/stage.js';
import { TOKENS } from '../../shared/tokens.js';
import { cameraAt, FPS, LENS, TIMELINE, phase, toThree } from './main.js';
import { buildHall } from './hall.js';
import { loadProps } from './props.js';
import { makeOptics } from './optics.js';

// Each subframe is an independent scene evaluation. A circular lens and
// a centred shutter share a low-discrepancy sequence, with no frame history.
const shutterTurns = 72 / 360;
const ornamentShutter = 27 / 360;
const millimetresPerMetre = 1000;
const sensorFilterRadius = .43;
const goldenAngle = Math.PI * (3 - Math.sqrt(5));
function exposure(samples) {
  if (samples === 1) return [{ dt:0, apertureX:0, apertureY:0, filterX:0, filterY:0 }];
  const taps = [];
  const pairs = samples / 2;
  for (let i = 0; i < pairs; i++) {
    const radius = Math.sqrt(((i * (pairs - 1) + 1) % pairs + .5) / pairs);
    const angle = (i + .5) * goldenAngle;
    const spread = sensorFilterRadius * Math.sqrt((i + .5) / pairs);
    // Opposite samples cancel the mean displacement on all three axes.
    for (const side of [-1, 1]) {
      taps.push({
        dt: side * ((i + .5) / samples),
        apertureX: side * radius * Math.cos(angle),
        apertureY: side * radius * Math.sin(angle),
        filterX: side * spread * Math.sin(angle * 2.3),
        filterY: side * spread * Math.cos(angle * 2.3),
      });
    }
  }
  return taps;
}

function throughLens(camera, lens, tap, viewport) {
  const radius = lens.focal_length_mm / (2 * (lens.aperture ?? 4) * millimetresPerMetre);
  const focus = lens.focus_distance_m ?? 20;
  const dx = radius * tap.apertureX, dy = radius * tap.apertureY;
  camera.translateX(dx);
  camera.translateY(dy);
  const projection = camera.projectionMatrix.elements;
  // Parallel optical axes. Off-axis projection holds the recorded plane of
  // focus still and allows true foreground/background occlusion to change.
  projection[8] = -dx * projection[0] / focus + 2 * tap.filterX / viewport.x;
  projection[9] = -dy * projection[5] / focus + 2 * tap.filterY / viewport.y;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}

const params = new URLSearchParams(location.search);
const angles = {
  reference: { position: [6, -4, 2.2], target: [30, 4, 5.5], focal_length_mm: 23 },
  floor: { position: [4.8, 0, 0.3], target: [12, 1.3, 1], focal_length_mm: 23 },
};
export async function play() {
  const { renderer, scene, camera, width, height } = createStage({
    near: 0.04, far: 65, background: TOKENS.pass.background,
  });
  // A normal frozen shot stays at the studio's stage size. Only the offline
  // encoder requests a native 1080-line drawing buffer, with the same frustum.
  const ratio = params.get('capture') === 'hd' ? 1080 / height : 1;
  if (ratio !== 1) renderer.setPixelRatio(ratio);
  const hall = buildHall(scene, await loadProps(), ratio);
  const fixed = angles[params.get('view')];
  // Preserve every time sample when checking the 48 fps finishing camera.
  const smooth = params.get('flight') === 'smooth';
  const frameRate = smooth ? finalFPS : FPS;
  const evaluateCamera = smooth ? finalCamera : cameraAt;
  const last = TIMELINE.duration * frameRate - 1;
  const request = Number(params.get('samples'));
  const sampleCount = !params.has('pass') && Number.isFinite(request) && request >= 2 ?
    Math.min(64, 2 * Math.round(request / 2)) : 1;
  const taps = exposure(sampleCount);
  const buffer = renderer.getDrawingBufferSize(new THREE.Vector2());
  const clampFrame = frame => Math.min(last, Math.max(0, frame));
  let frame = 0;
  function pose(time, tap) {
    const lens = fixed ?? (evaluateCamera(time));
    const { position, target, focal_length_mm: focal } = lens;
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(LENS.sensor * height / (2 * focal * width)));
    camera.updateProjectionMatrix();
    camera.position.set(...toThree(position));
    camera.lookAt(...toThree(target));
    if (tap) throughLens(camera, lens, tap, buffer);
    hall.animate(time);
  }
  function update(seconds) {
    frame = clampFrame(Math.round(seconds * frameRate));
    if (sampleCount === 1) pose(frame / frameRate);
  }
  hall.animate(0);
  const expose = params.has('pass') ? null : makeOptics(renderer,scene,camera,sampleCount);
  function render() {
    if (!expose) return renderer.render(scene,camera);
    if (sampleCount === 1) return expose(0, frame);
    const { narrowShutter, reopenShutter } = TIMELINE.beats;
    const closeUp = phase(narrowShutter, frame/frameRate) - phase(reopenShutter, frame/frameRate);
    const shutter = shutterTurns + closeUp * (ornamentShutter - shutterTurns);
    taps.forEach((tap, index) => {
      pose(clampFrame(frame + tap.dt * shutter) / frameRate, tap);
      expose(index, frame);
    });
  }
  if (params.has('capture') && !params.has('pass')) {
    window.renderFrame = frame => { update(frame / frameRate); render(); };
  }
  run({ duration: TIMELINE.duration, update, render });
}
