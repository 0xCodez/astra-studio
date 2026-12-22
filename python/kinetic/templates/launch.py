"""One launch cut, two compositions. All time is expressed in seconds."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

from engine import Beat, Stage, cosine, ease_out, mix, wipe
from typeface import Line, fit
from ._sculpture import orbit

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "examples/astra-launch.json"

TIMELINE = {
    "slam": Beat(.01, .27),
    "recoil": Beat(.21, .63),
    "open": Beat(.83, 1.29),
    "name": Beat(1.04, 1.65),
    "unfold": Beat(.86, 1.97),
    "clear": Beat(2.37, 2.77),
    "features": (Beat(2.82, 3.34), Beat(3.68, 4.20), Beat(4.61, 5.13)),
    "drift": Beat(1, 6.22),
    "close": Beat(5.69, 6.19),
    "lockup": Beat(6.04, 6.66),
    "signature": Beat(6.41, 6.96),
    "end": 8.,
    "letter_gap": .039,
    "line_gap": .145,
    "exit_gap": .066,
    "cascade": .35,
}

DISPLAY_TRACKING = -.052
FEATURE_TRACKING = -.054
RAYS = 12


def star(image, cx, cy, radius, angle, color):
    """A cut-paper burst with an open aperture."""
    aa = 3
    size = max(1, round(radius * 2.1))
    mask = Image.new("L", (size * aa,) * 2)
    draw = ImageDraw.Draw(mask)
    origin = mask.width / 2
    for ray in range(RAYS):
        theta = angle + 2 * pi * ray / RAYS
        points = [(origin + radius * aa * (x * cos(theta) - y * sin(theta)),
                   origin + radius * aa * (x * sin(theta) + y * cos(theta)))
                  for x, y in ((.18, -.105), (1, -.105), (1, .105), (.18, .105))]
        draw.polygon(points, fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    image.paste(color, (round(cx - size / 2), round(cy - size / 2)), mask)


def block(text, width, height, weight="black", tracking=DISPLAY_TRACKING):
    """Fit a stack using one point size, preserving the ragged right edge."""
    longest = max(text, key=lambda s: Line(s, 100, weight, tracking).width)
    size = 100
    reference = Line(longest, size, weight, tracking)
    size = int(size * min(width / reference.width, height / reference.height))
    while size > 0:
        lines = [Line(s, size, weight, tracking) for s in text]
        if all(line.width <= width and line.height <= height for line in lines):
            return lines
        size -= 1
    raise ValueError("Text too long to fit the stage")


def build(aspect, config):
    return Launch(aspect, config)


class Launch:
    duration = TIMELINE["end"]

    def __init__(self, aspect, config):
        if any(not isinstance(config[key], list) or len(config[key]) != n
               for key, n in (("product", 2), ("features", 3), ("tagline", 2))):
            raise ValueError("Launch requires two product lines and three features and a two-line tagline")
        self.stage = stage = Stage(aspect, config["seed"])
        self.color = {key: ImageColor.getrgb(value) for key, value in config["colors"].items()}
        self.backs = {key: stage.paper(self.color[key]) for key in ("ink", "paper", "accent")}
        width, height = stage.size
        left, _, right, _ = stage.safe
        usable = right - left
        self.hook = fit(config["hook"], usable * (1 if stage.tall else .75),
                        height * (.26 if stage.tall else .48), "black", DISPLAY_TRACKING)
        self.column = usable * (.94 if stage.tall else .48)
        self.name = block(config["product"], self.column, height * (.125 if stage.tall else .20))
        self.features = block(config["features"], self.column * .86, height * (.089 if stage.tall else .158),
                              "bold", FEATURE_TRACKING)
        self.indices = [Line(f"{index + 1:02}", 36, "bold", -.025) for index in range(3)]
        title = config["product"] if stage.tall else [" ".join(config["product"])]
        caption = config["tagline"] if stage.tall else [" ".join(config["tagline"])]
        self.title = block(title, usable * .91, height * (.098 if stage.tall else .18))
        self.caption = block(caption, usable * .94, height * (.039 if stage.tall else .052), "regular", -.025)
        self.art_center = (width * .5, height * .297) if stage.tall else (width * .731, height * .5)
        self.art_size = width * .686 if stage.tall else height * .77
        self.copy_x = (width - self.column) / 2 if stage.tall else left
        self.copy_y = height * (.696 if stage.tall else .5)

    def opening(self, t):
        stage, color = self.stage, self.color
        width, height = stage.size
        page = self.backs["paper"].copy()
        hit = TIMELINE["slam"](t, cosine)
        settle = TIMELINE["recoil"](t)
        scale = .48 + .52 * hit - .04 * settle
        line = self.hook
        if stage.tall:
            center = (width / 2, height * .71)
            emblem = (width / 2, height * .39)
            radius = width * .305
        else:
            radius = width * .087
            gap = width * .032
            extent = line.width * scale + gap + 2 * radius
            center = ((width - extent + line.width * scale) / 2, height / 2)
            emblem = ((width + extent) / 2 - radius, height / 2)
        line.draw(page, center[0] - line.width * scale / 2,
                  center[1] - line.height * scale / 2, color["ink"], scale=scale)
        star(page, *emblem, radius * (.72 + .28 * hit),
             (-1.3 + hit + .3 * settle), color["accent"])
        return page

    def body(self, t):
        page = self.backs["ink"].copy()
        color = self.color
        unfold = TIMELINE["unfold"](t, ease_out)
        drift = TIMELINE["drift"](t, cosine)
        turns = [beat(t, cosine) for beat in TIMELINE["features"]]
        first, second, third = turns
        spin = sum(turns)
        if unfold > 0:
            orbit(page, self.art_center, self.art_size * (.52 + .48 * unfold),
                  color, spin=.57 * drift + .32 * spin,
                  tilt=1.3 - .74 * unfold + .38 * first - .68 * second + .50 * third,
                  roll=-1.56 + .87 * unfold + .78 * drift + .84 * spin,
                  twist=-1 + unfold + 1.61 * drift + 1.5 * spin)

        pitch = max(line.height for line in self.name) * 1.09
        clear = TIMELINE["clear"]
        for row, line in enumerate(self.name):
            leave = clear(t, delay=row * TIMELINE["exit_gap"])
            if leave == 1:
                continue
            y = self.copy_y + (row - .5) * pitch - line.height / 2

            def slide(index):
                gap = min(TIMELINE["letter_gap"], TIMELINE["cascade"] / (line.glyphs[-1][0] + 1))
                delay = row * TIMELINE["line_gap"] + index * gap
                enter = TIMELINE["name"](t, ease_out, delay)
                return 0, line.height * (1 - enter - leave)

            line.draw(page, self.copy_x, y, color["paper"], offset=slide)

        pitch = self.stage.height * (.108 if self.stage.tall else .198)
        for row, (line, number, beat) in enumerate(zip(self.features, self.indices, TIMELINE["features"])):
            enter = beat(t, ease_out)
            if not enter:
                continue
            y = self.copy_y + (row - 1) * pitch - line.height / 2
            fade = turns[row + 1] if row + 1 < len(turns) else 0
            tone = mix(color["paper"], color["muted"], fade)
            number.draw(page, self.copy_x, y + line.height * .08,
                        mix(color["ink"], color["accent"], enter))
            line.draw(page, self.copy_x + self.column * .108, y, tone,
                      offset=lambda _: (0, line.height * (1 - enter)))
        return page

    def endcard(self, t):
        page = self.backs["accent"].copy()
        width, height = self.stage.size
        ink = self.color["ink"]
        tall = self.stage.tall
        lock = TIMELINE["lockup"](t, ease_out)
        radius = height * (.104 if tall else .115)
        star(page, width / 2, height * (.272 if tall else .296),
             radius * (.51 + .49 * lock), -1.8 * (1 - lock), ink)
        for group, top, pitch, beat in (
            (self.title, .445 if tall else .487, 1.1, "lockup"),
            (self.caption, .69 if tall else .704, 1.25, "signature"),
        ):
            step = max(line.height for line in group) * pitch
            for row, line in enumerate(group):
                progress = TIMELINE[beat](t, ease_out, row * TIMELINE["line_gap"])
                line.draw(page, (width - line.width) / 2, height * top + row * step,
                          ink, offset=lambda _: (0, line.height * (1 - progress)))
        return page

    def draw(self, t):
        enter, leave = TIMELINE["open"](t), TIMELINE["close"](t)
        if not enter:
            return self.opening(t)
        if leave == 1:
            return self.endcard(t)
        page = self.body(t)
        if enter < 1:
            page = wipe(self.opening(t), page, enter, self.stage.tall)
        if leave:
            page = wipe(page, self.endcard(t), leave, self.stage.tall)
        return page
