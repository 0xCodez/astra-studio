// Beat helpers. A shot declares its TIMELINE once, e.g.
//   const TIMELINE = defineTimeline({ duration: 5, beats: { gather: [1.5, 3], flash: [3, 4] } });
// and reads eased progress with  TIMELINE.progress('gather', t)  →  0..1.

import { smootherstep } from './ease.js';

export function defineTimeline({ duration, beats }) {
  for (const [name, [start, end]] of Object.entries(beats)) {
    if (!(end > start)) throw new Error(`timeline beat "${name}" must have end > start`);
    if (start < 0 || end > duration) throw new Error(`timeline beat "${name}" is outside 0..${duration}`);
  }
  return Object.freeze({
    duration,
    beats: Object.freeze({ ...beats }),
    // Eased 0..1 progress through a beat (smootherstep by default).
    progress(name, t, ease = null) {
      const [start, end] = beats[name];
      if (ease) return ease(Math.min(1, Math.max(0, (t - start) / (end - start))));
      return smootherstep(start, end, t);
    },
    // True while t is inside the beat window.
    active(name, t) {
      const [start, end] = beats[name];
      return t >= start && t < end;
    },
  });
}
