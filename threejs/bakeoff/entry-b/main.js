import * as THREE from 'three';
import { sky, glass, flare, finish } from './light.js';
import { makeCloud, makeThreads } from './matter.js';

const width = 1280, height = 720;
const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true, alpha: false });
renderer.setSize(width, height, false);
renderer.autoClear = false;
document.body.appendChild(renderer.domElement);

const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 50);
const plane = new THREE.PlaneGeometry(2, 2);
const scene = new THREE.Scene();
// The soft gas and scattered light contain no sharp features at pixel scale.
const backdrop = new THREE.WebGLRenderTarget(width / 2, height / 2, { depthBuffer: false });
// Store half-intensity light in RGBA8 for headroom during additive blending.
const target = new THREE.WebGLRenderTarget(width, height, {
  generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: false
});

let seed = 5182;
function random() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
}

const noise = new THREE.DataTexture(
  Uint8Array.from({length: 256 * 256}, () => random() * 256), 256, 256, THREE.RedFormat
);
noise.wrapS = noise.wrapT = THREE.RepeatWrapping;
noise.magFilter = noise.minFilter = THREE.LinearFilter;
noise.needsUpdate = true;

// Light is authored directly in display space, including the palette and the final mix.
const palette = {
  ink: '07070c', iris: '7c5cff', rose: 'ff4fd8', ice: '40c8ff', pearl: 'f4f2ff'
};
const constants = Object.entries(palette).map(([key, hex]) =>
  'const vec3 ' + key + ' = vec3(' + hex.match(/../g).map(v => parseInt(v,16) + '.0').join(',') + ')/255.0;'
).join('\n');
const uniforms = {
  field: {value: noise}, bufferTex: {value: target.texture}
};
const controls = 't ball power flash swell radius settle logoY zoom fade'.split(' ');
for (const key of controls) uniforms[key] = {value: 0};
const preamble = constants + '\nuniform float ' + controls.join(',') + ';\n';
const screen = `
varying vec2 px;
void main(){
  px = position.xy * vec2(640.,360.);
  gl_Position = vec4(position.xy,0.,1.);
}`;

function add(geometry, { vertex = screen, fragment }, order, additive = true) {
  const material = new THREE.ShaderMaterial({
    uniforms, vertexShader: preamble + vertex, fragmentShader: preamble + fragment,
    transparent: true, depthWrite: false, depthTest: false,
    blending: additive ? THREE.AdditiveBlending : THREE.NoBlending
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = order;
  scene.add(mesh);
  return mesh;
}
const atmosphere = add(plane, sky, 0, false);
scene.remove(atmosphere);
scene.background = backdrop.texture;
const orb = add(new THREE.SphereGeometry(1, 96, 64), glass, 1);
const cage = new THREE.Group();
scene.add(cage);
function mount(...args) { cage.add(add(...args)); }
makeThreads(mount, random);
const cloud = makeCloud(add, random);
add(plane, flare, 5);
const output = add(plane, finish, 6, false);
scene.remove(output);

// Use the actual glyph bounds for optical centring. The mask is rasterised at 3x.
const mask = document.createElement('canvas');
mask.width = 2700;
mask.height = 330;
const ctx = mask.getContext('2d');
const title = new THREE.CanvasTexture(mask);
uniforms.letters = { value: title };
function compose(spacing) {
  ctx.setTransform(3, 0, 0, 3, 0, 0);
  ctx.clearRect(0, 0, 900, 110);
  ctx.font = '500 62px "Avenir Next", system-ui, sans-serif';
  ctx.fillStyle = '#' + palette.pearl;
  const chars = [...'ASTRA STUDIO'];
  const widths = chars.map(c => c === ' ' ? 26 : ctx.measureText(c).width);
  let x = (900 - widths.reduce((a,b) => a + b) - spacing * (chars.length - 1)) / 2;
  const m = ctx.measureText('ASTRA STUDIO');
  const y = 55 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2;
  chars.forEach((c,i) => {
    ctx.fillText(c, x, y);
    x += widths[i] + spacing;
  });
  title.needsUpdate = true;
}
compose(15);

function render(t) {
  const S = (a, b) => THREE.MathUtils.smootherstep(t, a, b);
  const zoom = S(2.94, 4.36);
  const settle = S(3.48, 4.32);
  const flash = S(3, 3.28) * (1 - S(3.29, 3.69));
  const power = .09*S(.4, 1.65) + .91*S(1.48, 3.03);
  const ball = S(1.94, 2.99) * (1 - S(3.44, 3.99));
  const swell = S(3.01, 3.22) * (1 - Math.exp(-2.25 * Math.max(0, t-3.07)));
  const size = 1.17 * (0.48 + 0.52*S(1.63, 2.84) - 0.08*S(2.78,3.09) +
    0.14*S(3.09,3.42) + 0.85*S(3.46,4.15));
  camera.position.z = 8.5 - 2.95 * zoom;
  const radius = size * camera.projectionMatrix.elements[5] * height / 2 /
    Math.sqrt(camera.position.z ** 2 - size ** 2);
  const fade = S(4, 4.64);
  const values = {t, ball, power, flash, swell, radius, settle, logoY: 63 * settle, zoom, fade};
  for (const key in values) uniforms[key].value = values[key];

  orb.scale.setScalar(size);
  orb.rotation.set(0.18 + 0.2*Math.sin(t), 0.54*Math.sin(t*.81) + power*0.63 + zoom*.82, 0.36);
  cage.scale.setScalar(size);
  cage.rotation.set(0.14 * Math.sin(t * 1.74), 0.25 * Math.sin(t*1.1), 0.26 + 0.27*power + 0.14*zoom);
  cloud.instanceCount = t >= 4.59 ? 2400 : 14900;
  orb.visible = cage.visible = ball > 0;
  renderer.setRenderTarget(backdrop);
  renderer.render(atmosphere, camera);
  renderer.setRenderTarget(target);
  renderer.render(scene, camera);
  renderer.setRenderTarget(null);
  renderer.render(output, camera);
  window.__frameReady = true;
}

const params = new URLSearchParams(location.search);
if (params.has('t')) {
  render(THREE.MathUtils.clamp(Number(params.get('t')) || 0, 0, 5));
} else {
  let start;
  renderer.setAnimationLoop(now => {
    start ??= now;
    render(((now - start) / 1000) % 5);
  });
}
