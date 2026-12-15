"""Shared helpers for Astra Studio Unreal scripts.

Colours mirror threejs/shared/tokens.js (sRGB hex). Material parameters and
light colours take linear values, so every colour goes through `token_linear`.
Randomness only through `mulberry32` (same algorithm as threejs/shared/prng.js).
"""

import os
import sys

import unreal

# --- Studio tokens (sRGB hex, same as threejs/shared/tokens.js) -------------
TOKENS = {
    "bg": "#07070c",       # background, near-black with a violet cast
    "main": "#7c5cff",     # primary violet
    "magenta": "#ff4fd8",  # accent 1
    "cyan": "#40c8ff",     # accent 2
    "title": "#f4f2ff",    # titles / near-white highlight
}

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPO_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", ".."))
LOG_PATH = os.path.join(PROJECT_DIR, "Saved", "astra_scripts.log")


def log(*parts):
    """Log to the UE log and to Saved/astra_scripts.log (commandlets hide print())."""
    message = " ".join(str(part) for part in parts)
    unreal.log("[astra] " + message)
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a") as handle:
        handle.write(message + "\n")


def srgb_to_linear(channel):
    """Single sRGB channel in 0..1 -> linear 0..1 (IEC 61966-2-1)."""
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def token_linear(name, alpha=1.0):
    """Token name -> unreal.LinearColor in linear space."""
    hex_value = TOKENS[name].lstrip("#")
    rgb = [int(hex_value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    red, green, blue = (srgb_to_linear(c) for c in rgb)
    return unreal.LinearColor(red, green, blue, alpha)


def token_color(name):
    """Token name -> unreal.Color (sRGB bytes), for light colours."""
    hex_value = TOKENS[name].lstrip("#")
    red, green, blue = (int(hex_value[i:i + 2], 16) for i in (0, 2, 4))
    return unreal.Color(r=red, g=green, b=blue, a=255)


def mulberry32(seed):
    """Deterministic PRNG, port of threejs/shared/prng.js. Returns a float generator in [0, 1)."""
    state = seed & 0xFFFFFFFF

    def next_value():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return next_value


def set_props(obj, **props):
    """Set editor properties one by one and log (not raise) on unknown names,
    so a renamed property in a future engine version does not kill the build."""
    for key, value in props.items():
        try:
            obj.set_editor_property(key, value)
        except Exception as error:  # noqa: BLE001 - we want to keep building
            log("WARN cannot set", type(obj).__name__, key, "->", error)


def ensure_directory(path):
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def add_to_sys_path():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
