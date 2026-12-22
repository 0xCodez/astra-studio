#!/usr/bin/env python3
"""Render a cue list to one stereo 48 kHz WAV, through a look-ahead limiter (no clipping).

    python3 tools/sound/mix.py <cues.json> --out mix.wav [--dur S]

cues.json (make a draft with `npm run cues -- from-timeline <main.js>`):
{
  "duration": 5.0,        // optional, default = end of the last cue
  "seed": 1,              // base seed; a cue without "seed" gets seed + its index
  "master_gain": 0,       // dB into the limiter
  "ceiling": -1.0,        // dBFS, limiter output ceiling
  "cues": [
    {"t": 0.0, "preset": "wind", "dur": 5, "gain": -16},
    {"t": 3.0, "preset": "riser", "dur": 1.5, "align": "end", "gain": -8},   // ends exactly at t
    {"t": 3.0, "preset": "hit", "gain": -3, "params": {"weight": 48}, "pan": 0.2}
  ]
}
Cue fields: t (s), preset, dur (s, preset default if omitted), gain (dB, default 0),
params {}, seed, pan (-1..1 balance), align start|center|end, fade_in / fade_out (s), note (ignored).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: E402

LOOKAHEAD_S = 0.010   # limiter look-ahead = attack ramp length; also its release hold
DEFAULT_CEILING_DBFS = -1.0


def sliding_min(values, width):
    """min(values[i : i + width]) for every i, O(n) (van Herk / Gil-Werman)."""
    n = len(values)
    blocks = -(-(n + width) // width)
    padded = np.full(blocks * width, np.inf)
    padded[:n] = values
    grid = padded.reshape(blocks, width)
    prefix = np.minimum.accumulate(grid, axis=1).ravel()
    suffix = np.minimum.accumulate(grid[:, ::-1], axis=1)[:, ::-1].ravel()
    index = np.arange(n)
    return np.minimum(suffix[index], prefix[np.minimum(index + width - 1, len(prefix) - 1)])


def box_average(values, radius):
    padded = np.concatenate([np.full(radius, values[0]), values, np.full(radius, values[-1])])
    csum = np.concatenate([[0.0], np.cumsum(padded)])
    width = 2 * radius + 1
    return (csum[width:] - csum[:-width]) / width


def limit(audio, sr, ceiling_dbfs):
    """Look-ahead peak limiter. Returns (audio, max gain reduction dB).

    required gain g[n] = min(1, ceiling / peak[n]); held = min of g over ±R; output gain =
    box average of held over ±R/2. Every value in that average is ≤ g[n], so the output never
    exceeds the ceiling, and the gain moves in smooth ramps instead of clicks.
    """
    ceiling = synth.db_to_gain(ceiling_dbfs)
    peak = np.max(np.abs(audio), axis=0)
    required = np.minimum(1.0, ceiling / np.maximum(peak, 1e-12))
    radius = max(int(LOOKAHEAD_S * sr), 1)
    # padded[i : i + 2R + 1] is centred on original sample i, so the first n values are the ±R minimum.
    held = sliding_min(np.concatenate([np.ones(radius), required, np.ones(radius)]), 2 * radius + 1)[:len(required)]
    gain = box_average(held, radius // 2)
    limited = audio * gain
    reduction_db = max(0.0, -20 * np.log10(max(np.min(gain), 1e-9)))
    return limited, reduction_db


def place(mix, clip, start):
    """Add clip (2, m) into mix (2, n) at sample start, cropping both ends."""
    n = mix.shape[1]
    begin, end = max(start, 0), min(start + clip.shape[1], n)
    if end > begin:
        mix[:, begin:end] += clip[:, begin - start:end - start]


def render_cues(spec, duration=None, sr=synth.SAMPLE_RATE, verbose=True):
    cues = spec['cues'] if isinstance(spec, dict) else spec
    base_seed = int(spec.get('seed', 1)) if isinstance(spec, dict) else 1
    rendered = []
    for index, cue in enumerate(cues):
        clip = synth.render(cue['preset'], cue.get('dur'), cue.get('seed', base_seed + index), cue.get('params'), sr)
        clip = clip * synth.db_to_gain(float(cue.get('gain', 0.0)))
        if cue.get('pan'):
            left, right = synth.pan_gains(float(cue['pan']))
            clip = clip * np.array([[left * np.sqrt(2)], [right * np.sqrt(2)]]).clip(0, 1)
        for key, ramp_from in (('fade_in', 0), ('fade_out', 1)):
            k = min(int(float(cue.get(key, 0)) * sr), clip.shape[1])
            if k > 0:
                ramp = np.linspace(0, 1, k)
                if ramp_from == 0:
                    clip[:, :k] *= ramp
                else:
                    clip[:, -k:] *= ramp[::-1]
        length_s = clip.shape[1] / sr
        align = cue.get('align', 'start')
        start_s = float(cue['t']) - {'start': 0.0, 'center': length_s / 2, 'end': length_s}[align]
        rendered.append((start_s, clip, cue))
    if duration is None:
        duration = spec.get('duration') if isinstance(spec, dict) else None
    if duration is None:
        duration = max((s + c.shape[1] / sr for s, c, _ in rendered), default=1.0)
    mix = np.zeros((2, int(round(float(duration) * sr))))
    for start_s, clip, cue in rendered:
        place(mix, clip, int(round(start_s * sr)))
        if verbose:
            print(f"  {start_s:7.3f}s  {cue['preset']:<7} {clip.shape[1] / sr:5.2f}s  "
                  f"gain {float(cue.get('gain', 0)):+5.1f} dB  {cue.get('note', '')}")
    return mix


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('cues', help='cues .json')
    parser.add_argument('--out', required=True, help='output .wav')
    parser.add_argument('--dur', type=float, help='mix length in seconds (overrides "duration")')
    parser.add_argument('--bits', type=int, default=24, choices=(16, 24))
    args = parser.parse_args(argv)

    spec = json.loads(Path(args.cues).read_text(encoding='utf-8'))
    print(f"cues from {args.cues}:")
    mix = render_cues(spec, args.dur)
    master = synth.db_to_gain(float(spec.get('master_gain', 0.0)) if isinstance(spec, dict) else 0.0)
    ceiling = float(spec.get('ceiling', DEFAULT_CEILING_DBFS)) if isinstance(spec, dict) else DEFAULT_CEILING_DBFS
    limited, reduction = limit(mix * master, synth.SAMPLE_RATE, ceiling)
    over = int(np.sum(np.abs(limited) > synth.db_to_gain(ceiling) + 1e-9))
    synth.write_wav(args.out, limited, bits=args.bits)
    peak = 20 * np.log10(max(np.max(np.abs(limited)), 1e-9))
    rms = 20 * np.log10(max(np.sqrt(np.mean(limited ** 2)), 1e-9))
    print(f"saved {args.out}  {limited.shape[1] / synth.SAMPLE_RATE:.3f}s  peak {peak:.2f} dBFS  "
          f"rms {rms:.1f} dBFS  limiter max GR {reduction:.1f} dB  samples over ceiling: {over}")
    return 0 if over == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
