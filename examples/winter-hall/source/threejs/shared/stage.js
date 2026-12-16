// Shot runtime contract: fixed 1280×720 canvas, ?t=<seconds> freezes a frame,
// window.__frameReady tells the screenshot/video tools that a frame is on screen.
// ?pass=clay|wire renders a breakdown pass (see passes.js); without it nothing changes.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';
import { requestedPass, createPassRender } from './passes.js';

export const WIDTH = 1280;
export const HEIGHT = 720;

// The stage of this page, so run() can wrap the shot's render() for breakdown passes.
let activeStage = null;

export function createStage({ fov = 40, near = 0.1, far = 200, background = TOKENS.color.bg } = {}) {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true, // required for screenshots
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(1);
  renderer.setSize(WIDTH, HEIGHT, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  Object.assign(renderer.domElement.style, {
    display: 'block', width: '100vw', height: '100vh', objectFit: 'contain', background,
  });
  document.body.style.margin = '0';
  document.body.style.background = background;
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(background);
  const camera = new THREE.PerspectiveCamera(fov, WIDTH / HEIGHT, near, far);
  activeStage = { renderer, scene, camera };

  return { renderer, scene, camera, width: WIDTH, height: HEIGHT };
}

// Seconds requested via ?t=, or null for realtime playback.
export function frozenTime() {
  const value = new URLSearchParams(location.search).get('t');
  return value === null ? null : Number(value);
}

// Drives the shot. update(t) sets scene state for time t; render() draws it.
// Realtime: loops 0..duration. Frozen (?t=): renders exactly one frame.
// ?pass=clay|wire replaces render() with a breakdown pass of the stage scene (see passes.js);
// passCamera overrides the stage camera for shots that render through another camera.
export function run({ duration, update, render: renderShot, passCamera = null }) {
  const frozen = frozenTime();
  const pass = requestedPass();
  const render = pass && activeStage
    ? createPassRender({ pass, ...activeStage, camera: passCamera ?? activeStage.camera })
    : renderShot;
  let startMs = null;

  const frame = nowMs => {
    if (startMs === null) startMs = nowMs;
    const t = frozen ?? ((nowMs - startMs) / 1000) % duration;
    update(t);
    render();
    window.__frameReady = true;
    if (frozen === null) requestAnimationFrame(frame);
  };

  // Wait for system fonts so canvas-text titles are identical on every frame.
  document.fonts.ready.then(() => requestAnimationFrame(frame));
}
