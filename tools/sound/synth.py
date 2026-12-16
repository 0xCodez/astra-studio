#!/usr/bin/env python3
"""Astra Studio sound synth: deterministic, seeded, synthesis only (no samples).

Writes 48 kHz stereo WAV (24-bit PCM). One seed + one set of params = the same file, byte for byte.

    python3 tools/sound/synth.py list
    python3 tools/sound/synth.py <preset> --dur S --seed N --out x.wav [-p key=value ...]

Presets (aliases in brackets): wind, creak, swell [riser], impact [hit], click [tick],
drone [hum], whoosh. `list` prints every preset with its parameters and defaults.
Every preset is peak-normalised to PEAK_DBFS, so a mixer gain in dB means the same for all.
"""

import argparse
import json
import sys
import wave

import numpy as np

SAMPLE_RATE = 48000
PEAK_DBFS = -1.0
FADE_S = 0.004          # declick fade at both ends of every render
STFT_SIZE = 2048        # time-varying filters work on overlapping FFT frames
STFT_HOP = STFT_SIZE // 4


# ---------------------------------------------------------------- helpers

def db_to_gain(db):
    return 10.0 ** (db / 20.0)


def time_axis(n, sr):
    return np.arange(n) / sr


def smooth_curve(rng, n, sr, rate_hz, lo=0.0, hi=1.0):
    """Random curve with control points every 1/rate_hz seconds, cosine-interpolated (seeded)."""
    duration = n / sr
    points = max(2, int(np.ceil(duration * rate_hz)) + 2)
    values = rng.uniform(lo, hi, points)
    position = time_axis(n, sr) * rate_hz
    index = np.floor(position).astype(int)
    frac = position - index
    blend = (1 - np.cos(np.pi * frac)) / 2
    return values[index] * (1 - blend) + values[index + 1] * blend


def envelope_ad(n, sr, attack, decay_tau):
    """Linear attack, exponential decay (decay_tau = 1/e time in seconds)."""
    t = time_axis(n, sr)
    attack = max(attack, 1.0 / sr)
    rise = np.clip(t / attack, 0, 1)
    fall = np.exp(-np.maximum(t - attack, 0) / max(decay_tau, 1e-4))
    return rise * fall


def fade_edges(x, sr, seconds=FADE_S):
    k = min(int(seconds * sr), x.shape[-1] // 2)
    if k > 0:
        ramp = np.linspace(0, 1, k)
        x[..., :k] *= ramp
        x[..., -k:] *= ramp[::-1]
    return x


def spectral_filter(x, sr, gain_of_freq):
    """Static FFT filter: gain_of_freq(freqs) -> gain per rfft bin."""
    spectrum = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    return np.fft.irfft(spectrum * gain_of_freq(freqs), n=len(x))


def bandpass_gain(freqs, center, width_octaves):
    """Gaussian band in log-frequency; center may be an array (one per frame)."""
    safe = np.maximum(freqs, 1.0)
    distance = np.log2(safe / np.maximum(center, 1.0)) / max(width_octaves, 1e-3)
    return np.exp(-0.5 * distance ** 2)


def stft_filter(x, sr, gain_for_frame):
    """Time-varying filter: gain_for_frame(freqs, frame_time_s) -> gain per bin, overlap-add."""
    n = len(x)
    pad = STFT_SIZE
    padded = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    window = np.sqrt(np.hanning(STFT_SIZE + 1)[:-1])  # sqrt-Hann analysis + synthesis
    freqs = np.fft.rfftfreq(STFT_SIZE, 1.0 / sr)
    out = np.zeros_like(padded)
    norm = np.zeros_like(padded)
    for start in range(0, len(padded) - STFT_SIZE + 1, STFT_HOP):
        frame = padded[start:start + STFT_SIZE] * window
        center_time = (start + STFT_SIZE / 2 - pad) / sr
        spectrum = np.fft.rfft(frame) * gain_for_frame(freqs, center_time)
        out[start:start + STFT_SIZE] += np.fft.irfft(spectrum, n=STFT_SIZE) * window
        norm[start:start + STFT_SIZE] += window ** 2
    out /= np.maximum(norm, 1e-6)
    return out[pad:pad + n]


def pink_noise(rng, n, sr):
    white = rng.standard_normal(n)
    return spectral_filter(white, sr, lambda f: 1.0 / np.sqrt(np.maximum(f, 20.0)))


def pan_gains(pan):
    """Equal-power pan, pan in -1..1 (scalar or array)."""
    angle = (np.asarray(pan) + 1) * np.pi / 4
    return np.cos(angle), np.sin(angle)


def to_stereo(mono, pan=0.0):
    left, right = pan_gains(pan)
    return np.stack([mono * left, mono * right])


def normalize(x, peak_dbfs=PEAK_DBFS):
    peak = np.max(np.abs(x))
    return x if peak == 0 else x * (db_to_gain(peak_dbfs) / peak)


# ---------------------------------------------------------------- presets
# Each preset: fn(n, sr, rng, **params) -> stereo float array shape (2, n).

def preset_wind(n, sr, rng, low=180.0, high=1400.0, gust_rate=0.35, gust_depth=0.7, width=0.6, whistle=0.15):
    """Air bed: pink noise through a wandering band; slow gusts; decorrelated stereo."""
    channels = []
    gusts = smooth_curve(rng, n, sr, gust_rate)
    for _ in range(2):
        noise = pink_noise(rng, n, sr)
        center_curve = smooth_curve(rng, n, sr, gust_rate * 0.7)
        def gain(freqs, t, center_curve=center_curve):
            i = int(np.clip(t * sr, 0, n - 1))
            center = low * (high / low) ** center_curve[i]
            body = bandpass_gain(freqs, center, 1.4)
            sing = bandpass_gain(freqs, center * 2.0, 0.12) * whistle * 4
            return body + sing
        band = stft_filter(noise, sr, gain)
        channels.append(band * (1 - gust_depth + gust_depth * gusts))
    mid = (channels[0] + channels[1]) / 2
    side = (channels[0] - channels[1]) / 2 * width
    return np.stack([mid + side, mid - side])


def preset_creak(n, sr, rng, rate=28.0, rate_end=14.0, jitter=0.25, body=1.0, pitch=1.0, pan=0.0):
    """Wood/rope creak: stick-slip pulse train (rate glides) exciting wooden body modes."""
    t = time_axis(n, sr)
    rate_curve = rate * (rate_end / rate) ** (t / max(t[-1], 1e-6))
    phase = np.cumsum(rate_curve / sr * (1 + jitter * (smooth_curve(rng, n, sr, 6.0) - 0.5)))
    pulses = np.zeros(n)
    hits = np.flatnonzero(np.diff(np.floor(phase)) > 0)
    pulses[hits] = rng.uniform(0.4, 1.0, len(hits))
    ir_len = int(0.06 * sr)
    ir_t = time_axis(ir_len, sr)
    modes = np.array([310.0, 740.0, 1290.0, 2350.0]) * pitch
    decays = np.array([0.030, 0.018, 0.010, 0.006]) * body
    amps = np.array([1.0, 0.7, 0.45, 0.25])
    ir = sum(a * np.sin(2 * np.pi * f * ir_t) * np.exp(-ir_t / d) for f, d, a in zip(modes, decays, amps))
    signal = np.convolve(pulses, ir)[:n]
    swell = np.sin(np.pi * np.clip(t / max(t[-1], 1e-6), 0, 1)) ** 0.5  # bends in and out
    return to_stereo(signal * swell, pan)


def preset_swell(n, sr, rng, f_start=120.0, f_end=1800.0, curve=2.5, tone=0.5, noise=0.6, tail=0.08):
    """Riser: noise band and a detuned tone sweep up; amplitude grows exponentially to the end."""
    t = time_axis(n, sr)
    u = t / max(t[-1], 1e-6)
    sweep = f_start * (f_end / f_start) ** (u ** (curve / 2))
    amp = u ** curve
    cut = max(int((1 - tail) * n), 1)
    amp[cut:] *= np.linspace(1, 0.0, n - cut) ** 0.5  # short release so the hit lands on silence
    out = []
    for detune in (0.996, 1.004):
        tone_wave = np.sin(2 * np.pi * np.cumsum(sweep * detune) / sr)
        tone_wave += 0.35 * np.sin(2 * np.pi * np.cumsum(sweep * detune * 2.01) / sr)
        noise_band = stft_filter(rng.standard_normal(n), sr,
                                 lambda freqs, ft: bandpass_gain(freqs, sweep[int(np.clip(ft * sr, 0, n - 1))] * 1.5, 0.8))
        out.append((tone * tone_wave + noise * 4 * noise_band) * amp)
    return np.stack(out)


def preset_impact(n, sr, rng, weight=55.0, drop=2.6, decay=0.35, punch=0.6, brightness=0.5, pan=0.0):
    """Hit: pitch-dropping sub thump + noise crack + short mid body."""
    t = time_axis(n, sr)
    freq = weight * (1 + (drop - 1) * np.exp(-t / 0.03))
    thump = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envelope_ad(n, sr, 0.002, decay)
    crack_noise = spectral_filter(rng.standard_normal(n), sr,
                                  lambda f: bandpass_gain(f, 1500 + 4000 * brightness, 1.6))
    crack = crack_noise * envelope_ad(n, sr, 0.0005, 0.018 + 0.03 * brightness)
    body = np.sin(2 * np.pi * weight * 3.1 * t) * envelope_ad(n, sr, 0.001, decay * 0.25)
    mono = thump + punch * 3 * crack + 0.4 * body
    mono = np.tanh(1.6 * mono) / np.tanh(1.6)  # gentle saturation, keeps the transient
    return to_stereo(mono, pan)


def preset_click(n, sr, rng, count=1, interval=0.5, freq=3200.0, decay=0.004, accent_every=0, pan=0.0):
    """Click/tick: a few ms of filtered noise + sine ping; count>1 makes a clock-like tick train."""
    out = np.zeros(n)
    tick_len = min(int(0.05 * sr), n)
    for k in range(int(count)):
        start = int(round(k * interval * sr))
        if start >= n:
            break
        length = min(tick_len, n - start)
        accent = 1.0 if accent_every and k % int(accent_every) == 0 else 0.7
        ping_freq = freq * (1.25 if accent == 1.0 and accent_every else 1.0)
        env = envelope_ad(length, sr, 0.0003, decay)
        tt = time_axis(length, sr)
        noise = spectral_filter(rng.standard_normal(length), sr, lambda f: bandpass_gain(f, ping_freq * 1.6, 1.0))
        out[start:start + length] += accent * env * (np.sin(2 * np.pi * ping_freq * tt) + 0.6 * noise)
    return to_stereo(out, pan)


def preset_drone(n, sr, rng, root=55.0, harmonics=6, detune=0.0035, beat_rate=0.12, air=0.15, brightness=0.5):
    """Hum/drone: harmonic stack with per-channel detune and slow beating, plus soft air."""
    t = time_axis(n, sr)
    channels = []
    for side in (-1, 1):
        mix = np.zeros(n)
        for h in range(1, int(harmonics) + 1):
            amp = (1.0 / h) * (brightness ** (0.5 * (h - 1)))
            wobble = 1 + side * detune * h ** 0.5 + 0.002 * (smooth_curve(rng, n, sr, beat_rate) - 0.5)
            phase = rng.uniform(0, 2 * np.pi)
            mix += amp * np.sin(2 * np.pi * np.cumsum(root * h * wobble) / sr + phase)
        breathing = 0.8 + 0.2 * smooth_curve(rng, n, sr, beat_rate)
        hiss = spectral_filter(rng.standard_normal(n), sr, lambda f: bandpass_gain(f, root * 24, 1.5))
        channels.append(mix * breathing + air * 3 * hiss)
    fade = np.clip(t / 0.6, 0, 1) * np.clip((t[-1] - t) / 0.6, 0, 1)
    return np.stack(channels) * fade


def preset_whoosh(n, sr, rng, f_low=250.0, f_high=2600.0, peak=0.55, width=1.1, pan_from=-0.7, pan_to=0.7):
    """Pass-by whoosh: noise band sweeps up to the peak and back down, bell envelope, pan sweep."""
    t = time_axis(n, sr)
    u = t / max(t[-1], 1e-6)
    shape = np.exp(-0.5 * ((u - peak) / 0.2) ** 2)
    center = f_low * (f_high / f_low) ** shape
    noise = pink_noise(rng, n, sr) + 0.3 * rng.standard_normal(n)
    band = stft_filter(noise, sr, lambda freqs, ft: bandpass_gain(freqs, center[int(np.clip(ft * sr, 0, n - 1))], width))
    mono = band * shape ** 1.5
    left, right = pan_gains(pan_from + (pan_to - pan_from) * u)
    return np.stack([mono * left, mono * right])


PRESETS = {
    'wind': preset_wind,
    'creak': preset_creak,
    'swell': preset_swell,
    'impact': preset_impact,
    'click': preset_click,
    'drone': preset_drone,
    'whoosh': preset_whoosh,
}
ALIASES = {'riser': 'swell', 'hit': 'impact', 'tick': 'click', 'hum': 'drone'}
DEFAULT_DURATION = {'wind': 5.0, 'creak': 1.2, 'swell': 2.0, 'impact': 1.5, 'click': 0.1,
                    'drone': 5.0, 'whoosh': 0.9}


def preset_defaults(name):
    import inspect
    fn = PRESETS[name]
    return {k: v.default for k, v in inspect.signature(fn).parameters.items()
            if v.default is not inspect.Parameter.empty}


def resolve(name):
    key = ALIASES.get(name, name)
    if key not in PRESETS:
        raise SystemExit(f"unknown preset '{name}'. Known: {', '.join(PRESETS)} (aliases: {ALIASES})")
    return key


def render(name, duration=None, seed=1, params=None, sr=SAMPLE_RATE):
    """Render one preset to a stereo float array (2, n), peak-normalised to PEAK_DBFS."""
    key = resolve(name)
    defaults = preset_defaults(key)
    params = dict(params or {})
    unknown = set(params) - set(defaults)
    if unknown:
        raise SystemExit(f"preset '{key}' has no params {sorted(unknown)}; known: {sorted(defaults)}")
    typed = {k: type(defaults[k])(v) if not isinstance(defaults[k], float) else float(v) for k, v in params.items()}
    duration = float(duration if duration is not None else DEFAULT_DURATION[key])
    n = max(int(round(duration * sr)), 1)
    rng = np.random.default_rng(int(seed))
    audio = PRESETS[key](n, sr, rng, **typed)
    return normalize(fade_edges(np.asarray(audio, dtype=np.float64), sr))


def write_wav(path, audio, sr=SAMPLE_RATE, bits=24):
    """audio: (channels, n) float in -1..1."""
    clipped = np.clip(audio, -1.0, 1.0)
    interleaved = clipped.T.reshape(-1)
    if bits == 16:
        data = (interleaved * 32767).round().astype('<i2').tobytes()
    elif bits == 24:
        ints = (interleaved * 8388607).round().astype('<i4')
        data = np.frombuffer(ints.tobytes(), dtype=np.uint8).reshape(-1, 4)[:, :3].tobytes()
    else:
        raise SystemExit('bits must be 16 or 24')
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(audio.shape[0])
        out.setsampwidth(bits // 8)
        out.setframerate(sr)
        out.writeframes(data)


def parse_params(pairs):
    params = {}
    for pair in pairs or []:
        if '=' not in pair:
            raise SystemExit(f"param '{pair}' must look like key=value")
        key, value = pair.split('=', 1)
        params[key.strip()] = value.strip()
    return params


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('preset', help="preset name, or 'list'")
    parser.add_argument('--dur', type=float, help='seconds (default depends on preset)')
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--out', help='output .wav')
    parser.add_argument('-p', '--param', action='append', metavar='KEY=VALUE', help='preset parameter, repeatable')
    parser.add_argument('--gain', type=float, default=0.0, help='dB after normalisation (default 0 = peak -1 dBFS)')
    parser.add_argument('--bits', type=int, default=24, choices=(16, 24))
    args = parser.parse_args(argv)

    if args.preset == 'list':
        for name in PRESETS:
            alias = [a for a, k in ALIASES.items() if k == name]
            print(f"{name}{' (' + ', '.join(alias) + ')' if alias else ''}  dur={DEFAULT_DURATION[name]}s")
            print(f"    {PRESETS[name].__doc__.strip()}")
            print(f"    params: {json.dumps(preset_defaults(name))}")
        return 0
    if not args.out:
        parser.error('--out is required')
    audio = render(args.preset, args.dur, args.seed, parse_params(args.param)) * db_to_gain(args.gain)
    write_wav(args.out, audio, bits=args.bits)
    peak = 20 * np.log10(max(np.max(np.abs(audio)), 1e-9))
    print(f"saved {args.out}  {resolve(args.preset)}  {audio.shape[1] / SAMPLE_RATE:.3f}s  seed={args.seed}  peak={peak:.1f} dBFS")
    return 0


if __name__ == '__main__':
    sys.exit(main())
