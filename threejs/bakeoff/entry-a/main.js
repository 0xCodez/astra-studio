import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { buildParticles, makeGlow, makeRing } from './core.js';
import { createTitle } from './title.js';
import { sat, smootherstep, easeOutExpo } from './ease.js';

// ---------- constants ----------
const W = 1280, H = 720, DURATION = 5;
const TOKENS = {
  bg: '#07070c', main: '#7c5cff', magenta: '#ff4fd8', cyan: '#40c8ff', title: '#f4f2ff',
};

// ---------- renderer ----------
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.NoToneMapping; // tone curve is applied in the grade pass so the bg token stays exact
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(TOKENS.bg);

const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 100);

// ---------- content ----------
const particles = buildParticles(TOKENS, 7000, 0xa57a);
particles.forEach(p => scene.add(p));

const glow = makeGlow(TOKENS);
scene.add(glow);

const ringFront = makeRing(TOKENS);
scene.add(ringFront);
const ringEq = makeRing(TOKENS);
ringEq.rotation.x = -Math.PI / 2 + 0.38;
ringEq.rotation.z = 0.18;
scene.add(ringEq);

const title = createTitle(TOKENS, W, H);

// ---------- post ----------
const composer = new EffectComposer(renderer);
composer.setPixelRatio(1);
composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.7, 0.5, 0.18);
composer.addPass(bloom);

const bgLinear = new THREE.Color(TOKENS.bg); // Color stores linear values
const grade = new ShaderPass({
  uniforms: {
    tDiffuse: { value: null },
    uBg: { value: new THREE.Vector3(bgLinear.r, bgLinear.g, bgLinear.b) },
  },
  vertexShader: /* glsl */`
    varying vec2 vUv;
    void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse; uniform vec3 uBg; varying vec2 vUv;
    // soft shoulder above a knee: keeps darks/mids untouched (bg token exact), rolls highlights to white
    vec3 shoulder(vec3 c){
      float k = 0.72;
      vec3 over = max(c - k, 0.0);
      vec3 rolled = k + (1.0 - k) * (1.0 - exp(-over / (1.0 - k)));
      vec3 r = mix(c, rolled, step(k, c));
      // highlights bleed toward white instead of clipping per channel
      float peak = max(max(c.r, c.g), c.b);
      return mix(r, vec3(1.0), smoothstep(1.2, 4.0, peak) * 0.55);
    }
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      c = shoulder(c);
      float v = smoothstep(0.55, 1.25, length((vUv - 0.5) * vec2(1.55, 1.0)));
      c = mix(c, uBg, v * 0.7); // vignette toward the bg token, never below it
      gl_FragColor = vec4(c, 1.0);
    }`,
});
composer.addPass(grade);
composer.addPass(new OutputPass());

// ---------- timeline ----------
const lookTarget = new THREE.Vector3();

function update(t) {
  // camera: barely-moving drift, then a smooth dolly-in that straddles the pulse
  const dolly = smootherstep(2.85, 4.5, t);
  const z = 11.0 - 0.5 * smootherstep(0, 5, t) - 3.7 * dolly;
  camera.position.set(0.35 * Math.sin(t * 0.45 + 0.3), 0.25 - 0.15 * dolly, z);
  lookTarget.set(0, -0.62 * smootherstep(3.3, 4.8, t), 0);
  camera.lookAt(lookTarget);
  const focus = camera.position.length();

  for (const p of particles) {
    p.material.uniforms.uTime.value = t;
    p.material.uniforms.uFocus.value = focus;
  }

  // core glow: wakes up near the end of the gather, spikes on the pulse, then breathes
  const tp = t - 3.0;
  const flash = tp > 0 ? (1 - Math.exp(-tp * 25)) * Math.exp(-tp * 2.6) : 0;
  const gathered = smootherstep(1.9, 3.0, t);
  const breathe = 1 + 0.06 * Math.sin(t * 2.1) * smootherstep(3.6, 4.4, t);
  glow.material.uniforms.uIntensity.value = gathered * 0.55 * breathe + flash * 1.5;
  glow.material.uniforms.uHot.value = Math.min(1, flash * 1.4);
  glow.scale.setScalar(1 + 0.35 * flash);
  glow.quaternion.copy(camera.quaternion);

  // shockwaves
  setRing(ringFront, tp, 1.3, 6.2, 0.38);
  setRing(ringEq, tp - 0.08, 1.2, 5.0, 0.5);
  ringFront.quaternion.copy(camera.quaternion);

  title.update(t);
}

function setRing(ring, tp, dur, maxR, amp) {
  const u = ring.material.uniforms;
  if (tp <= 0) { ring.visible = false; return; }
  ring.visible = true;
  const k = sat(tp / dur);
  const e = easeOutExpo(k);
  u.uRadius.value = 1.0 + (maxR - 1.0) * e;
  u.uWidth.value = 0.04 + 0.12 * e;
  u.uAlpha.value = amp * Math.pow(1 - k, 1.6) * sat(tp / 0.05);
}

function renderAt(t) {
  update(t);
  composer.render();
  renderer.autoClear = false;
  renderer.render(title.scene, title.camera);
  renderer.autoClear = true;
}

// ---------- clock ----------
// ?t=<seconds> freezes the frame (deterministic). Otherwise loop in real time.
const frozen = new URLSearchParams(location.search).get('t');

if (frozen !== null) {
  const t = Math.min(Math.max(Number(frozen) || 0, 0), DURATION);
  const go = () => {
    renderAt(t);
    requestAnimationFrame(() => { window.__frameReady = true; });
  };
  (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(go);
} else {
  const start = performance.now();
  renderer.setAnimationLoop(() => {
    const t = ((performance.now() - start) / 1000) % DURATION;
    renderAt(t);
    window.__frameReady = true;
  });
}
