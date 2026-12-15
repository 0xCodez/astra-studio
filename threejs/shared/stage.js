// Shot runtime contract: fixed 1280×720 canvas, ?t=<seconds> freezes a frame,
// window.__frameReady tells the screenshot/video tools that a frame is on screen.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';

export const WIDTH = 1280;
export const HEIGHT = 720;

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

  return { renderer, scene, camera, width: WIDTH, height: HEIGHT };
}

// Seconds requested via ?t=, or null for realtime playback.
export function frozenTime() {
  const value = new URLSearchParams(location.search).get('t');
  return value === null ? null : Number(value);
}

// Drives the shot. update(t) sets scene state for time t; render() draws it.
// Realtime: loops 0..duration. Frozen (?t=): renders exactly one frame.
export function run({ duration, update, render }) {
  const frozen = frozenTime();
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
