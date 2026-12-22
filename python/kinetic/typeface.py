"""Baseline-aware, optically bounded lines for individually animated letters."""
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


# Same family and weights on macOS and Windows. No downloaded fonts.
FONTS = {
    "black": ("Arial Black.ttf", "ariblk.ttf"),
    "bold": ("Arial Bold.ttf", "arialbd.ttf"),
    "regular": ("Arial.ttf", "arial.ttf"),
}


@lru_cache(None)
def face(weight):
    folders = (Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts"),
               Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts")
    for folder in folders:
        for filename in FONTS[weight]:
            path = folder / filename
            if path.is_file():
                with TTFont(path) as font:
                    cmap = font.getBestCmap()
                    widths = font["hmtx"].metrics
                    pairs = {}
                    for table in font["kern"].kernTables:
                        if table.format == 0 and table.coverage & 1:
                            pairs.update(table.kernTable)
                    return str(path), font["head"].unitsPerEm, cmap, widths, pairs
    raise FileNotFoundError(f"Missing system font {FONTS[weight][0]}")


def clearance(previous, x, y, mask):
    """Smallest horizontal gap between ink on shared scanlines."""
    _, last_x, last_y, last_mask = previous
    top, bottom = max(last_y, y), min(last_y + last_mask.height, y + mask.height)
    if bottom <= top:
        return float("inf")
    left = np.asarray(last_mask)[top - last_y:bottom - last_y] > 96
    right = np.asarray(mask)[top - y:bottom - y] > 96
    shared = left.any(axis=1) & right.any(axis=1)
    margins = left[:, ::-1].argmax(axis=1) + right.argmax(axis=1)
    if not shared.any():
        return float("inf")
    return x - last_x - last_mask.width + int(margins[shared].min())


class Line:
    """Tracking is in em. Offsets are pixel pairs relative to the ink bounds."""

    def __init__(self, text, size, weight="bold", tracking=0):
        path, units, cmap, widths, kern = face(weight)
        font = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
        glyphs = []
        pen, previous = 0., None
        for index, char in enumerate(text):
            name = cmap.get(ord(char))
            if name is None:
                raise ValueError(f"Missing glyph {char!r} in {path}")
            pen += kern.get((previous, name), 0) * size / units
            left, top, right, bottom = font.getbbox(char, anchor="ls")
            mask = Image.new("L", (right - left, bottom - top))
            ImageDraw.Draw(mask).text((-left, -top), char, fill=255, font=font, anchor="ls")
            bounds = mask.getbbox()
            if bounds:
                x, y = round(pen) + left + bounds[0], top + bounds[1]
                mask = mask.crop(bounds)
                if glyphs and tracking < 0:
                    # Preserve font kerning but guard tight display settings against collisions.
                    gap = clearance(glyphs[-1], x, y, mask)
                    shift = max(0, round(.032 * size) - gap)
                    x += shift
                    pen += shift
                glyphs.append((index, x, y, mask))
            pen += size * (widths[name][0] / units + tracking)
            previous = name

        if not glyphs:
            raise ValueError("A line must contain visible text")
        x0 = min(x for _, x, _, _ in glyphs)
        y0 = min(y for _, _, y, _ in glyphs)
        self.baseline = -y0
        self.width = max(x + mask.width for _, x, _, mask in glyphs) - x0
        self.height = max(y + mask.height for _, _, y, mask in glyphs) - y0
        self.glyphs = [(i, x - x0, y - y0, mask) for i, x, y, mask in glyphs]
        self.mask = self.animate(lambda i: (0, 0))

    def animate(self, offset):
        """Per-glyph transforms clipped to the final line, like a strip mask."""
        layer = Image.new("L", (self.width, self.height))
        for index, x, y, mask in self.glyphs:
            dx, dy = offset(index)
            layer.paste(255, (round(x + dx), round(y + dy)), mask)
        return layer

    def draw(self, canvas, x, y, color, offset=None, scale=1):
        mask = self.mask if offset is None else self.animate(offset)
        if scale != 1:
            mask = mask.resize((max(1, round(self.width * scale)),
                                max(1, round(self.height * scale))), Image.Resampling.LANCZOS)
        canvas.paste(color, (round(x), round(y)), mask)


def fit(text, width, height, weight="bold", tracking=0):
    """Use reference ink metrics, then account for rasterizer rounding."""
    reference = Line(text, 100, weight, tracking)
    size = max(1, int(100 * min(width / reference.width, height / reference.height)))
    while True:
        line = Line(text, size, weight, tracking)
        if line.width <= width and line.height <= height:
            return line
        size -= 1
        if size < 1:
            raise ValueError(f"Cannot fit {text!r} inside {width}×{height}")
