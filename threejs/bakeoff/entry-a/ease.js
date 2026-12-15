// Easing + deterministic PRNG helpers.

export const sat = x => Math.min(1, Math.max(0, x));
export const lerp = (a, b, k) => a + (b - a) * k;

export function smootherstep(a, b, x) {
  const k = sat((x - a) / (b - a));
  return k * k * k * (k * (k * 6 - 15) + 10);
}

export const easeOutCubic = k => 1 - Math.pow(1 - k, 3);
export const easeOutQuart = k => 1 - Math.pow(1 - k, 4);
export const easeInOutCubic = k => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
export const easeOutExpo = k => (k >= 1 ? 1 : 1 - Math.pow(2, -10 * k));

// mulberry32 — seeded, so every load builds the exact same particle field.
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
