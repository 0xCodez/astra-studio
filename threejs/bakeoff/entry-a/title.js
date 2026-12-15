import * as THREE from 'three';
import { sat, lerp, easeOutCubic, easeOutQuart, easeInOutCubic } from './ease.js';

// Title is drawn into a canvas each frame (system font, no external assets)
// and composited over the graded image in screen space.
const TEXT = 'ASTRA STUDIO';
const FONT = '"Helvetica Neue", "Segoe UI", Helvetica, Arial, sans-serif';

export function createTitle(tokens, W, H) {
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.NoColorSpace; // pixels go straight to the sRGB framebuffer
  tex.minFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;

  const mat = new THREE.ShaderMaterial({
    uniforms: { map: { value: tex } },
    vertexShader: /* glsl */`
      varying vec2 vUv;
      void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
    fragmentShader: /* glsl */`
      uniform sampler2D map; varying vec2 vUv;
      void main(){ gl_FragColor = texture2D(map, vUv); }`,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    blending: THREE.NormalBlending,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
  quad.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(quad);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  const FS = 50;
  const baseY = Math.round(H * 0.79);

  function update(t) {
    const k = sat((t - 4.0) / 0.8);
    if (k <= 0) { quad.visible = false; return; }
    quad.visible = true;

    const a = easeOutCubic(k);
    const q = easeOutQuart(k);
    const tracking = lerp(0.78, 0.42, q) * FS;
    const blur = (1 - q) * 8;
    const y = baseY + (1 - a) * 14;

    ctx.clearRect(0, 0, W, H);
    ctx.save();
    ctx.font = `400 ${FS}px ${FONT}`;
    ctx.textBaseline = 'alphabetic';
    const widths = [...TEXT].map(ch => ctx.measureText(ch).width);
    const total = widths.reduce((s, w) => s + w, 0) + tracking * (TEXT.length - 1);

    ctx.globalAlpha = a;
    ctx.filter = blur > 0.05 ? `blur(${blur.toFixed(2)}px)` : 'none';
    ctx.shadowColor = 'rgba(124, 92, 255, 0.55)';
    ctx.shadowBlur = 22;
    ctx.fillStyle = tokens.title;
    let x = (W - total) / 2;
    for (let i = 0; i < TEXT.length; i++) {
      ctx.fillText(TEXT[i], x, y);
      x += widths[i] + tracking;
    }
    ctx.restore();

    // hairline under the title: grows from the centre, magenta → violet → cyan
    const l = easeInOutCubic(sat((t - 4.25) / 0.6));
    if (l > 0) {
      const half = 150 * l;
      const ly = y + 30;
      const g = ctx.createLinearGradient(W / 2 - half, 0, W / 2 + half, 0);
      g.addColorStop(0, 'rgba(255, 79, 216, 0)');
      g.addColorStop(0.2, tokens.magenta);
      g.addColorStop(0.5, tokens.main);
      g.addColorStop(0.8, tokens.cyan);
      g.addColorStop(1, 'rgba(64, 200, 255, 0)');
      ctx.save();
      ctx.globalAlpha = 0.85 * l;
      ctx.fillStyle = g;
      ctx.fillRect(W / 2 - half, ly, half * 2, 1.5);
      ctx.restore();
    }

    tex.needsUpdate = true;
  }

  return { scene, camera, update };
}
