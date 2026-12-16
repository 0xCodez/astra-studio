"""Stateless sampling, drawing primitives and aspect-aware stage."""
from dataclasses import dataclass
from functools import cached_property
from math import cos, pi

import numpy as np
from PIL import Image, ImageDraw


def smooth(x):
    return x * x * (3 - 2 * x)


def ease_out(x):
    return 1 - (1 - x) ** 4


def cosine(x):
    return (1 - cos(pi * x)) / 2


@dataclass(frozen=True)
class Beat:
    start: float
    end: float

    def __post_init__(self):
        if self.start >= self.end:
            raise ValueError("A beat needs a positive duration")

    def __call__(self, t, ease=smooth, delay=0):
        phase = (t - self.start - delay) / (self.end - self.start)
        return ease(max(0, min(phase, 1)))


def mix(a, b, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def polygon_mask(size, points):
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def wipe(before, after, amount, vertical=False, bias=.15):
    """Slanted travelling matte. Caller controls easing."""
    if amount <= 0:
        return before
    if amount >= 1:
        return after
    width, height = before.size
    if vertical:
        width, height = height, width
    tip = amount * (1 + bias) * width
    points = [(0, 0), (tip, 0), (tip - bias * width, height), (0, height)]
    if vertical:
        points = [(y, x) for x, y in points]
    return Image.composite(after, before, polygon_mask(before.size, points))


SIZES = {"16x9": (1920, 1080), "9x16": (1080, 1920)}


class Stage:
    def __init__(self, aspect, seed, grain=2):
        self.size = self.width, self.height = SIZES[aspect]
        self.tall = self.height > self.width
        # Leave extra head and foot room in the mobile cut.
        self.pad_x = round(self.width * (.075 if self.tall else .06))
        self.pad_y = round(self.height * (.09 if self.tall else .065))
        self.safe = (self.pad_x, self.pad_y,
                     self.width - self.pad_x, self.height - self.pad_y)
        self.seed = seed
        self.grain = grain

    @cached_property
    def texture(self):
        rng = np.random.default_rng(self.seed)
        return rng.integers(-self.grain, self.grain + 1,
                            size=(self.height, self.width), dtype=np.int16)

    def paper(self, color):
        """Static, seeded paper stock. Composite all titles *after* this pass."""
        rgb = np.empty((self.height, self.width, 3), dtype=np.uint8)
        for channel, value in enumerate(color):
            rgb[:, :, channel] = (value + self.texture).clip(0, 255)
        return Image.fromarray(rgb)


def frame(scene, t, fps, samples=4, shutter=.5):
    """Midpoint samples inside a centred shutter, averaged with one rounding."""
    if samples == 1:
        return scene.draw(t)
    total = np.zeros((scene.stage.height, scene.stage.width, 3), dtype=np.uint16)
    for index in range(samples):
        offset = ((index + .5) / samples - .5) * shutter / fps
        total += np.asarray(scene.draw(max(0, min(scene.duration, t + offset))))
    total += samples // 2
    total //= samples
    return Image.fromarray(total.astype(np.uint8))
