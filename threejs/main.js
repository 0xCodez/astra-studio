import * as THREE from 'three';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0x07070c, 6, 18);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 100);
camera.position.set(0, 1.2, 6);
camera.lookAt(0, 0, 0);

const knot = new THREE.Mesh(
  new THREE.TorusKnotGeometry(1.2, 0.38, 220, 32),
  new THREE.MeshStandardMaterial({ color: 0x7c5cff, metalness: 0.6, roughness: 0.25 })
);
scene.add(knot);

const grid = new THREE.GridHelper(40, 40, 0x3a2f80, 0x1a1636);
grid.position.y = -2;
scene.add(grid);

scene.add(new THREE.AmbientLight(0xffffff, 0.25));
const key = new THREE.PointLight(0xff4fd8, 60); key.position.set(3, 3, 3); scene.add(key);
const rim = new THREE.PointLight(0x40c8ff, 60); rim.position.set(-3, -1, -2); scene.add(rim);

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

// Deterministic time for screenshots: ?t=<seconds> freezes the frame.
const frozen = new URLSearchParams(location.search).get('t');
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const t = frozen !== null ? Number(frozen) : clock.getElapsedTime();
  knot.rotation.set(t * 0.4, t * 0.6, 0);
  grid.position.z = (t * 1.5) % 1;
  renderer.render(scene, camera);
  window.__frameReady = true;
});
