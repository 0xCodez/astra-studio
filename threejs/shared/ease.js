// Easing helpers shared by all shots.

export const clamp01 = x => Math.min(1, Math.max(0, x));
export const lerp = (a, b, k) => a + (b - a) * k;

export function smoothstep(a, b, x) {
  const k = clamp01((x - a) / (b - a));
  return k * k * (3 - 2 * k);
}

export function smootherstep(a, b, x) {
  const k = clamp01((x - a) / (b - a));
  return k * k * k * (k * (k * 6 - 15) + 10);
}

export const easeOutCubic = k => 1 - Math.pow(1 - k, 3);
export const easeOutQuart = k => 1 - Math.pow(1 - k, 4);
export const easeInOutCubic = k => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
export const easeOutExpo = k => (k >= 1 ? 1 : 1 - Math.pow(2, -10 * k));
