"""An orbit of aluminium fins with a slowly twisting cross section."""
import numpy as np
from PIL import Image, ImageDraw

FIN_COUNT = 64
AA = 2
RADIUS = .69
HALF_WIDTH, HALF_DEPTH = .275, .265
BEVEL = .033
FOCAL_LENGTH = 4.5


def rounded_section():
    # Rounded rectangle in the radial/axial plane, corners in winding order.
    angles = np.arange(4)[:, None] * np.pi / 2 + np.linspace(0, np.pi / 2, 5)
    signs = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]])
    corners = signs * (np.array([HALF_WIDTH, HALF_DEPTH]) - BEVEL)
    arc = np.stack([np.cos(angles), np.sin(angles)], axis=-1)
    return (corners[:, None] + BEVEL * arc).reshape(-1, 2).T


SECTION = rounded_section()


def pigment(colors, intensity):
    # Copper shadows → vermilion coat → grazing highlights.
    stops = np.array([colors[k] for k in ("shadow", "accent", "light")])
    values = [np.interp(intensity, [0, .68, 1], channel) for channel in stops.T]
    return np.stack(values, axis=-1).round().astype(int)


def orbit(canvas, center, diameter, colors, spin, tilt, roll, twist):
    angle = np.arange(FIN_COUNT) * (2 * np.pi / FIN_COUNT) + spin
    phase = angle * 1.5 + twist
    # Local frame defined by the radial vector and the normal of the ring.
    radial, axial = SECTION
    radius = RADIUS + radial * np.cos(phase[:, None]) - axial * np.sin(phase[:, None])
    depth = radial * np.sin(phase[:, None]) + axial * np.cos(phase[:, None])
    x = radius * np.cos(angle[:, None])
    y = radius * np.sin(angle[:, None])
    y, z = y * np.cos(tilt) - depth * np.sin(tilt), y * np.sin(tilt) + depth * np.cos(tilt)
    x, y = x * np.cos(roll) - y * np.sin(roll), x * np.sin(roll) + y * np.cos(roll)
    side = round(diameter * 1.21) * AA
    perspective = (diameter * AA / 2) * FOCAL_LENGTH / (FOCAL_LENGTH - z)
    vertices = np.stack([x, y], axis=-1) * perspective[..., None] + side / 2

    # The key catches one edge of each fold. Back fins fall into red shadow.
    reflection = (.5 + .5 * np.cos(2 * angle + roll - .6)) ** 4
    key = .3 + .28 * np.sin(angle - .45) + .28 * reflection + .1 * np.cos(phase * 2)
    faces = pigment(colors, key)
    edges = pigment(colors, key + .24)
    lips = pigment(colors, key + .41)
    layer = Image.new("RGBA", (side, side))
    draw = ImageDraw.Draw(layer)
    for index in np.argsort(z.mean(axis=1)):
        path = list(map(tuple, vertices[index].tolist()))
        draw.polygon(path, tuple(faces[index].tolist()))
        draw.line(path + path[:1], tuple(edges[index].tolist()), width=max(1, round(side * .0024)))
        draw.line(path[-2:] + path[:7], tuple(lips[index].tolist()), width=max(1, round(side * .0012)))
    layer = layer.resize((side // AA,) * 2, Image.Resampling.BOX)
    left, top = (round(value - layer.width / 2) for value in center)
    canvas.paste(layer, (left, top), layer)
