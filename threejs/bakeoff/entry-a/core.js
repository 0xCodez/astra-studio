import * as THREE from 'three';
import { mulberry32 } from './ease.js';

// All particle motion is a pure function of uTime, evaluated in the vertex shader.
const COMMON = /* glsl */`
  uniform float uTime;
  uniform float uPx;
  uniform float uFocus;
  uniform float uAlpha;
  uniform float uTrail;
  attribute vec3 aStart;
  attribute vec3 aTarget;
  attribute vec3 aColor;
  attribute vec4 aRand;    // x: gather delay, y: size, z: phase, w: eject key
  varying vec3 vColor;
  varying float vAlpha;

  #define PI 3.14159265359
  float sat(float x){ return clamp(x, 0.0, 1.0); }
  float easeInOutCubic(float x){ return x < 0.5 ? 4.0*x*x*x : 1.0 - pow(-2.0*x + 2.0, 3.0) * 0.5; }
  mat3 rotY(float a){ float c = cos(a), s = sin(a); return mat3(c,0.,-s, 0.,1.,0., s,0.,c); }
  mat3 rotX(float a){ float c = cos(a), s = sin(a); return mat3(1.,0.,0., 0.,c,s, 0.,-s,c); }

  float flashAt(float t){ float tp = t - 3.0; return tp > 0.0 ? (1.0 - exp(-tp*25.0)) * exp(-tp*2.6) : 0.0; }
  float gatherAt(float t){
    float d = aRand.x;
    return easeInOutCubic(sat((t - 1.5 - d) / (1.5 - d)));
  }
  float ejectedAt(float t){ return (aRand.w < 0.18) ? sat((t - 3.0) / 0.6) : 0.0; }

  vec3 posAt(float t){
    float ph = aRand.z;
    // 0–1.5 s: slow, quiet drift (sums of sines — no linear motion)
    vec3 drift = aStart + vec3(sin(t*0.35 + ph), sin(t*0.27 + ph*1.7), cos(t*0.31 + ph*0.6)) * 0.22;
    drift = rotY(t * 0.035) * drift;

    // core target: rotating sphere that breathes; inflates on the pulse and settles back
    float tp = t - 3.0;
    float pulse = tp > 0.0 ? (1.0 - exp(-tp*16.0)) * exp(-tp*3.4) : 0.0;
    float spin = t * 0.22 + 0.5 * (tp > 0.0 ? 1.0 - exp(-tp*2.5) : 0.0);
    vec3 tgt = rotY(spin) * rotX(0.35) * aTarget;
    float wob = 1.0 + 0.018 * sin(t*2.1 + dot(aTarget, vec3(3.1, 2.3, 1.7)));
    tgt *= wob * (1.0 + 0.5 * pulse);

    // 1.5–3.0 s: accelerate and swirl into the core, every particle lands by 3.0 s
    float e = gatherAt(t);
    vec3 p = mix(drift, tgt, e);
    p = rotY(sin(PI * e) * (0.35 + 0.35 * fract(ph * 0.37))) * p;

    // 3.0 s+: a share of particles is thrown out as glowing dust
    if (aRand.w < 0.18 && tp > 0.0) {
      float dist = 2.0 + (aRand.w / 0.18) * 3.2;
      float k = 1.0 - exp(-tp * 2.3);
      vec3 dir = normalize(tgt + 1e-4);
      p = dir * (length(tgt) + (dist - 1.0) * k);
    }
    return p;
  }

  float speedAt(float t){
    return length(posAt(t) - posAt(max(t - 0.03, 0.0))) / 0.03;
  }

  // shared light model: emerge from darkness, cheap lens bokeh, keep the lens clean
  float baseAlpha(float t, float depth, float coc){
    float a = mix(0.3, 1.0, smoothstep(0.0, 1.3, t));
    a *= 1.0 / (1.0 + coc * coc * 0.09);
    a *= smoothstep(0.6, 2.2, depth);
    return a;
  }
`;

const POINT_VS = COMMON + /* glsl */`
  uniform float uSize;
  void main(){
    float t = max(uTime, 0.0);
    vec3 p = posAt(t);
    float e = gatherAt(t);
    float flash = flashAt(t);
    float speed = speedAt(t);

    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    float depth = -mv.z;
    gl_Position = projectionMatrix * mv;
    float coc = abs(depth - uFocus);

    // how much this particle currently belongs to the dense core (ejecta leave it)
    float inCore = e * (1.0 - ejectedAt(t));
    float shell = step(0.86, length(aTarget));

    float size = aRand.y * uSize * (1.0 + coc * 0.28) * (1.0 + flash * 0.6) * mix(1.0, 0.62, inCore);
    gl_PointSize = clamp(uPx * size / max(depth, 0.1), 1.0, 42.0);

    float alpha = baseAlpha(t, depth, coc);
    alpha *= mix(1.0, mix(0.07, 0.28, shell), inCore);          // dense core keeps its texture, no blow-out
    alpha *= mix(1.0, 0.6, ejectedAt(t) * sat((t - 3.0) / 2.0));

    float energy = smoothstep(1.0, 8.0, speed);                 // moving particles run hotter
    vColor = mix(aColor, vec3(0.905, 0.888, 1.0), flash * 0.6 + energy * 0.15)
           * (1.0 + 0.25 * e + flash * 0.9 + energy * 0.3);
    vAlpha = alpha * uAlpha;
  }
`;

const POINT_FS = /* glsl */`
  varying vec3 vColor;
  varying float vAlpha;
  void main(){
    float r = length(gl_PointCoord - 0.5) * 2.0;
    if (r > 1.0) discard;
    float a = pow(1.0 - r, 1.7);
    gl_FragColor = vec4(vColor, a * vAlpha);
  }
`;

// Hairline motion streaks: each particle is a 2-vertex segment from now to (now - uTrail).
const STREAK_VS = COMMON + /* glsl */`
  attribute float aEnd;   // 0 = head, 1 = tail
  void main(){
    float t = max(uTime, 0.0);
    vec3 p = posAt(max(t - aEnd * uTrail, 0.0));
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    float depth = -mv.z;
    gl_Position = projectionMatrix * mv;
    float coc = abs(depth - uFocus);

    float speed = speedAt(t);
    float alpha = baseAlpha(t, depth, coc) * smoothstep(2.0, 9.0, speed) * (1.0 - aEnd);
    alpha *= 1.0 / (1.0 + coc * coc * 0.35);              // hairlines only where the lens is sharp
    alpha *= step(fract(aRand.z * 1.37), 0.45);           // fewer than half the particles streak
    vColor = mix(aColor, vec3(0.905, 0.888, 1.0), 0.25) * (1.0 + flashAt(t));
    vAlpha = alpha * uAlpha;
  }
`;

const STREAK_FS = /* glsl */`
  varying vec3 vColor;
  varying float vAlpha;
  void main(){ gl_FragColor = vec4(vColor, vAlpha); }
`;

export function buildParticles(tokens, count, seed) {
  const rnd = mulberry32(seed);
  const start = new Float32Array(count * 3);
  const target = new Float32Array(count * 3);
  const color = new Float32Array(count * 3);
  const rand = new Float32Array(count * 4);

  const cMain = new THREE.Color(tokens.main);
  const cMag = new THREE.Color(tokens.magenta);
  const cCyan = new THREE.Color(tokens.cyan);
  const cTitle = new THREE.Color(tokens.title);
  const tmp = new THREE.Color();

  const R = 1.0;
  const shellCount = Math.floor(count * 0.74);
  const golden = Math.PI * (3 - Math.sqrt(5));

  for (let i = 0; i < count; i++) {
    // scattered start: wide, slightly flattened volume, kept away from the lens
    let x, y, z, r;
    do {
      const u = rnd() * 2 - 1;
      const th = rnd() * Math.PI * 2;
      const s = Math.sqrt(1 - u * u);
      r = 3.0 + 6.0 * Math.pow(rnd(), 0.8);
      x = s * Math.cos(th) * r * 1.35;
      y = u * r * 0.62;
      z = s * Math.sin(th) * r;
    } while (z > 5.5);
    start.set([x, y, z], i * 3);

    // target: fibonacci shell + a softer inner volume
    if (i < shellCount) {
      const k = (i + 0.5) / shellCount;
      const yy = 1 - 2 * k;
      const rr = Math.sqrt(1 - yy * yy);
      const a = golden * i;
      const j = R * (1 + (rnd() - 0.5) * 0.05);
      target.set([Math.cos(a) * rr * j, yy * j, Math.sin(a) * rr * j], i * 3);
    } else {
      const u = rnd() * 2 - 1;
      const th = rnd() * Math.PI * 2;
      const s = Math.sqrt(1 - u * u);
      const rr = R * 0.82 * Math.cbrt(rnd());
      target.set([s * Math.cos(th) * rr, u * rr, s * Math.sin(th) * rr], i * 3);
    }

    // far particles leave earlier so everything lands together
    const far = (r - 3.0) / 6.0;
    const delay = (1 - far) * 0.22 + rnd() * 0.14;
    const big = rnd();
    const size = 0.55 + 0.7 * rnd() + (big > 0.97 ? 1.4 : 0);
    rand.set([delay, size, rnd() * Math.PI * 2, rnd()], i * 4);

    const pick = rnd();
    if (pick < 0.72) tmp.copy(cMain).lerp(cTitle, rnd() * 0.22);
    else if (pick < 0.87) tmp.copy(cCyan);
    else tmp.copy(cMag);
    color.set([tmp.r, tmp.g, tmp.b], i * 3);
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(start, 3)); // placeholder; real position is computed in the shader
  geo.setAttribute('aStart', new THREE.BufferAttribute(start, 3));
  geo.setAttribute('aTarget', new THREE.BufferAttribute(target, 3));
  geo.setAttribute('aColor', new THREE.BufferAttribute(color, 3));
  geo.setAttribute('aRand', new THREE.BufferAttribute(rand, 4));
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 50);

  const common = { uTime: 0, uPx: 34, uFocus: 10 };
  const uniforms = extra => {
    const u = {};
    for (const [k, v] of Object.entries({ ...common, ...extra })) u[k] = { value: v };
    return u;
  };

  const points = new THREE.Points(geo, new THREE.ShaderMaterial({
    uniforms: uniforms({ uAlpha: 1, uSize: 1, uTrail: 0 }),
    vertexShader: POINT_VS,
    fragmentShader: POINT_FS,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  }));
  points.frustumCulled = false;

  // streak geometry: every particle twice (head + tail)
  const sGeo = new THREE.BufferGeometry();
  const dup = (src, n) => {
    const out = new Float32Array(src.length * 2);
    for (let i = 0; i < count; i++) {
      for (let c = 0; c < n; c++) {
        out[(i * 2) * n + c] = src[i * n + c];
        out[(i * 2 + 1) * n + c] = src[i * n + c];
      }
    }
    return out;
  };
  const end = new Float32Array(count * 2);
  for (let i = 0; i < count; i++) end[i * 2 + 1] = 1;
  const dStart = dup(start, 3);
  sGeo.setAttribute('position', new THREE.BufferAttribute(dStart, 3));
  sGeo.setAttribute('aStart', new THREE.BufferAttribute(dStart, 3));
  sGeo.setAttribute('aTarget', new THREE.BufferAttribute(dup(target, 3), 3));
  sGeo.setAttribute('aColor', new THREE.BufferAttribute(dup(color, 3), 3));
  sGeo.setAttribute('aRand', new THREE.BufferAttribute(dup(rand, 4), 4));
  sGeo.setAttribute('aEnd', new THREE.BufferAttribute(end, 1));
  sGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 50);

  const streaks = new THREE.LineSegments(sGeo, new THREE.ShaderMaterial({
    uniforms: uniforms({ uAlpha: 0.22, uTrail: 0.08 }),
    vertexShader: STREAK_VS,
    fragmentShader: STREAK_FS,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  }));
  streaks.frustumCulled = false;

  return [streaks, points];
}

export function makeGlow(tokens) {
  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uIntensity: { value: 0 },
      uHot: { value: 0 },
      uMain: { value: new THREE.Color(tokens.main) },
      uMag: { value: new THREE.Color(tokens.magenta) },
      uWhite: { value: new THREE.Color(tokens.title) },
    },
    vertexShader: /* glsl */`
      varying vec2 vUv;
      void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */`
      uniform float uIntensity, uHot; uniform vec3 uMain, uMag, uWhite; varying vec2 vUv;
      void main(){
        float r = length(vUv - 0.5) * 2.0;
        float core = exp(-r*r*60.0);
        float mid  = exp(-r*r*12.0);
        float halo = exp(-r*r*3.2);
        vec3 c = uMain * (mid * 0.55 + halo * 0.12) + mix(uMag, uWhite, 0.55) * core * 0.6;
        c = mix(c, uWhite * (core * 1.6 + mid * 0.5 + halo * 0.12), uHot * 0.6);
        float a = smoothstep(1.0, 0.7, r);
        gl_FragColor = vec4(c * uIntensity * a, 1.0);
      }`,
    transparent: true,
    depthWrite: false,
    depthTest: false,
    blending: THREE.AdditiveBlending,
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(7, 7), mat);
  m.renderOrder = -1;
  return m;
}

export function makeRing(tokens) {
  const SIZE = 14;
  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uRadius: { value: 1 }, uWidth: { value: 0.1 }, uAlpha: { value: 0 },
      uCyan: { value: new THREE.Color(tokens.cyan) },
      uMain: { value: new THREE.Color(tokens.main) },
      uMag: { value: new THREE.Color(tokens.magenta) },
    },
    vertexShader: /* glsl */`
      varying vec2 vP;
      void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */`
      uniform float uRadius, uWidth, uAlpha; uniform vec3 uCyan, uMain, uMag; varying vec2 vP;
      void main(){
        float r = length(vP);
        float x = (r - uRadius) / uWidth;
        float ring = exp(-x*x) ;
        float wake = exp(-max(-x, 0.0) * 0.9) * step(x, 0.0) * 0.08; // faint trailing energy inside the front
        vec3 c = mix(uMain, uCyan, smoothstep(-1.0, 1.0, x));
        float ang = atan(vP.y, vP.x);
        c = mix(c, uMag, 0.25 + 0.25 * sin(ang * 2.0 + 1.0));
        gl_FragColor = vec4(c * (ring + wake) * uAlpha, 1.0);
      }`,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(SIZE, SIZE), mat);
  m.visible = false;
  return m;
}
