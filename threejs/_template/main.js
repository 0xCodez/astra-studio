// Shot template: replace the placeholder content, keep the structure.
import * as THREE from 'three';
import { createStage, run } from '/shared/stage.js';
import { TOKENS } from '/shared/tokens.js';
import { defineTimeline } from '/shared/timeline.js';
import { mulberry32 } from '/shared/prng.js';
import { lerp } from '/shared/ease.js';
import { createTitle } from '/shared/title.js';

// ---------- timeline (seconds) ----------
const TIMELINE = defineTimeline({
  duration: 5,
  beats: {
    reveal: [0.0, 1.5],
    push: [1.0, 4.0],
    title: [3.5, 4.6],
  },
});

// ---------- constants ----------
const SEED = 0x5eed;
const CAMERA_START_Z = 7;
const CAMERA_END_Z = 4.5;

// ---------- stage ----------
const { renderer, scene, camera } = createStage({ fov: 40 });
const rand = mulberry32(SEED);

const hero = new THREE.Mesh(
  new THREE.IcosahedronGeometry(1, 2),
  new THREE.MeshStandardMaterial({ color: TOKENS.color.main, roughness: 0.35, metalness: 0.4, flatShading: true, transparent: true }),
);
hero.rotation.set(rand() * Math.PI, rand() * Math.PI, 0);
scene.add(hero);

scene.add(new THREE.AmbientLight(TOKENS.color.title, 0.15));
const keyLight = new THREE.PointLight(TOKENS.color.magenta, 40);
keyLight.position.set(3, 2, 3);
scene.add(keyLight);
const rimLight = new THREE.PointLight(TOKENS.color.cyan, 40);
rimLight.position.set(-3, -1, -2);
scene.add(rimLight);

const title = createTitle('ASTRA STUDIO', { worldHeight: 0.35 });
title.mesh.position.set(0, -1.6, 0);
scene.add(title.mesh);

// ---------- animation ----------
function update(t) {
  const reveal = TIMELINE.progress('reveal', t);
  hero.scale.setScalar(lerp(0.6, 1, reveal));
  hero.material.opacity = reveal;
  hero.rotation.y = 0.4 * t;

  camera.position.set(0, 0.3, lerp(CAMERA_START_Z, CAMERA_END_Z, TIMELINE.progress('push', t)));
  camera.lookAt(0, -0.3, 0);

  title.setOpacity(TIMELINE.progress('title', t));
}

run({ duration: TIMELINE.duration, update, render: () => renderer.render(scene, camera) });
