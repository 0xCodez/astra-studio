// Canvas-texture title on a plane that faces the camera. System font from tokens, no external assets.

import * as THREE from 'three';
import { TOKENS } from './tokens.js';

export function createTitle(text, {
  fontSize = 96,            // px on the canvas texture
  letterSpacing = 0.18,     // em
  color = TOKENS.color.title,
  weight = 300,
  worldHeight = 0.5,        // plane height in scene units
} = {}) {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const font = `${weight} ${fontSize}px ${TOKENS.font.display}`;
  ctx.font = font;
  const spacingPx = letterSpacing * fontSize;
  const glyphs = [...text];
  const textWidth = glyphs.reduce((w, ch) => w + ctx.measureText(ch).width + spacingPx, -spacingPx);
  const padding = fontSize * 0.5;

  canvas.width = Math.ceil(textWidth + padding * 2);
  canvas.height = Math.ceil(fontSize * 1.6);
  ctx.font = font; // resizing the canvas resets context state
  ctx.fillStyle = color;
  ctx.textBaseline = 'middle';
  let x = padding;
  for (const ch of glyphs) {
    ctx.fillText(ch, x, canvas.height / 2);
    x += ctx.measureText(ch).width + spacingPx;
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false });
  const aspect = canvas.width / canvas.height;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(worldHeight * aspect, worldHeight), material);
  mesh.userData.pass = 'keep'; // breakdown passes (shared/passes.js) keep titles readable
  return { mesh, material, setOpacity: k => { material.opacity = k; } };
}
