// Breakdown passes for any shot built on stage.js:
//   ?pass=clay  every mesh gets a neutral matte gray material; the shot's lights stay.
//   ?pass=wire  the clay frame plus a wireframe overlay with hidden lines removed.
//   &light=neutral  (optional) swap the shot's lights for a neutral studio rig.
// Without ?pass nothing in this file runs, so normal renders are unchanged.
//
// A pass draws the stage scene straight to the canvas with the stage camera: the shot's own
// post-processing (composers, render targets, ink shaders) is part of the look and is skipped.
// A shot that renders through another camera passes it as run({ passCamera }).
//
// Per-object control (set on the object, not the material):
//   object.userData.pass = 'keep'   render with its own material (titles, UI)
//   object.userData.pass = 'hide'   invisible in passes (glows, FX cards)
//   object.userData.pass = <Material>   use this material as the object's clay
//     (e.g. a ShaderMaterial that keeps vertex displacement but outputs gray).
//
// Defaults: Points/Lines/Sprites keep their material, additive meshes are hidden,
// back-side meshes (sky domes) become a flat backdrop, everything else is clay.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';

export const PASS_NAMES = Object.freeze(['clay', 'wire']);

const CLAY_ROUGHNESS = 0.85;
const OPACITY_EPSILON = 0.01;      // below this a transparent object counts as invisible
const DEPTH_OFFSET = 1;            // pushes the depth pre-pass back so wire lines win the depth test
const FALLBACK_SKY_INTENSITY = 1.6; // neutral rig: for &light=neutral and for shots without lights
const FALLBACK_KEY_INTENSITY = 1.4;

// The pass named by ?pass=, or null.
export function requestedPass() {
  const value = new URLSearchParams(location.search).get('pass');
  return PASS_NAMES.includes(value) ? value : null;
}

// A render() that draws the requested pass of the stage scene.
export function createPassRender({ pass, renderer, scene, camera }) {
  const neutralLight = new URLSearchParams(location.search).get('light') === 'neutral';
  const clayByMaterial = new WeakMap();
  const backdropMaterial = new THREE.MeshBasicMaterial({ color: TOKENS.pass.background, side: THREE.BackSide, fog: false });
  const depthMaterial = new THREE.MeshBasicMaterial({
    colorWrite: false, polygonOffset: true, polygonOffsetFactor: DEPTH_OFFSET, polygonOffsetUnits: DEPTH_OFFSET,
  });
  const wireMaterial = new THREE.MeshBasicMaterial({ color: TOKENS.pass.wire, wireframe: true, fog: false });
  const backgroundColor = new THREE.Color(TOKENS.pass.background);

  const fallbackLights = new THREE.Group();
  fallbackLights.add(new THREE.HemisphereLight(TOKENS.pass.lightSky, TOKENS.pass.lightGround, FALLBACK_SKY_INTENSITY));
  const fallbackKey = new THREE.DirectionalLight(TOKENS.pass.lightSky, FALLBACK_KEY_INTENSITY);
  fallbackKey.position.set(1, 2, 1.5);
  fallbackLights.add(fallbackKey);

  const roleOf = (object, material) => {
    const tag = object.userData.pass;
    if (tag === 'keep' || tag === 'hide') return tag;
    if (tag?.isMaterial) return 'custom';
    if (!object.isMesh || object.isSprite) return 'keep';
    if (material.blending === THREE.AdditiveBlending) return 'hide';
    if (material.side === THREE.BackSide) return 'backdrop';
    return 'clay';
  };

  const clayFor = source => {
    let clay = clayByMaterial.get(source);
    if (!clay) {
      clay = new THREE.MeshStandardMaterial({
        color: TOKENS.pass.clay, roughness: CLAY_ROUGHNESS, metalness: 0, flatShading: source.flatShading ?? false,
      });
      clayByMaterial.set(source, clay);
    }
    // Follow the source every frame: shots animate opacity and visibility.
    clay.side = source.side;
    clay.transparent = source.transparent;
    clay.opacity = source.opacity;
    clay.visible = source.visible;
    clay.alphaTest = source.alphaTest;
    return clay;
  };

  const invisible = material => !material.visible || (material.transparent && material.opacity < OPACITY_EPSILON);

  // stage: 'clay' (base frame) or 'depth' / 'wire' (overlay sub-passes).
  const materialFor = (object, material, stage) => {
    const role = roleOf(object, material);
    if (stage === 'clay') {
      if (role === 'keep') return material;
      if (role === 'hide') return null;
      if (role === 'custom') return object.userData.pass;
      if (role === 'backdrop') return backdropMaterial;
      return clayFor(material);
    }
    if (role !== 'clay' && role !== 'custom') return null;
    if (invisible(material)) return null;
    return stage === 'depth' ? depthMaterial : wireMaterial;
  };

  // Swap materials for one stage; returns a function that restores the scene.
  const swap = stage => {
    const saved = [];
    scene.traverse(object => {
      if (!object.material) return;
      const source = object.material;
      const list = Array.isArray(source) ? source : [source];
      const replaced = list.map(material => materialFor(object, material, stage));
      saved.push([object, source, object.visible]);
      if (replaced.every(material => material === null)) { object.visible = false; return; }
      const filled = replaced.map(material => material ?? depthMaterial);
      object.material = Array.isArray(source) ? filled : filled[0];
    });
    return () => saved.forEach(([object, material, visible]) => { object.material = material; object.visible = visible; });
  };

  // The shot's visible lights; with &light=neutral they are switched off for the pass.
  const shotLights = () => {
    const lights = [];
    scene.traverse(object => { if (object.isLight && object.visible) lights.push(object); });
    return lights;
  };

  const drawWireOverlay = () => {
    const autoClear = renderer.autoClear;
    renderer.autoClear = false;
    scene.background = null;
    renderer.clearDepth();
    let restore = swap('depth');
    renderer.render(scene, camera);
    restore();
    restore = swap('wire');
    renderer.render(scene, camera);
    restore();
    renderer.autoClear = autoClear;
  };

  return () => {
    const background = scene.background;
    const fog = scene.fog;
    const lights = shotLights();
    const useFallback = neutralLight || lights.length === 0;
    if (neutralLight) lights.forEach(light => { light.visible = false; });
    if (useFallback) scene.add(fallbackLights);
    scene.background = backgroundColor;
    scene.fog = null;

    renderer.setRenderTarget(null);
    const restore = swap('clay');
    renderer.render(scene, camera);
    restore();
    if (pass === 'wire') drawWireOverlay();

    if (useFallback) scene.remove(fallbackLights);
    if (neutralLight) lights.forEach(light => { light.visible = true; });
    scene.background = background;
    scene.fog = fog;
  };
}
