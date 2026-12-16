"""Studio heraldry: a lion rampant facing an eight-pointed star on a heater shield.

Original design for great-hall-ny (D-01): no franchise crests. Everything is analytic 2D
geometry evaluated with numpy, so the crest (stone relief) and the banner (gold embroidery)
share exactly the same drawing.

Shield space: x in [-0.5, 0.5] (width 1), y in [0, 1.2] (0 = shield tip, 1.2 = top edge).
The lion faces dexter (viewer's left), as heraldic convention prefers.
"""
import numpy as np

SHIELD_W = 1.0
SHIELD_H = 1.2
SHIELD_SHOULDER = 0.55   # where the straight sides start curving to the tip
BORDURE = 0.035          # raised border width (shield units)

STAR_CENTER = (-0.290, 1.035)
STAR_R_OUTER = 0.112
STAR_R_INNER = 0.048


# --------------------------------------------------------------------------- primitive SDFs
def _seg_dist(x, y, a, b):
    ax, ay = a
    bx, by = b
    px, py = x - ax, y - ay
    dx, dy = bx - ax, by - ay
    h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0.0, 1.0)
    return np.hypot(px - dx * h, py - dy * h), h


def limb(x, y, a, b, ra, rb, lift=0.0):
    """Tapered capsule rendered as a rounded relief: returns (height, inside-mask)."""
    d, h = _seg_dist(x, y, a, b)
    r = ra + (rb - ra) * h
    inside = np.clip(1.0 - (d / r) ** 2, 0.0, 1.0)
    height = np.where(d < r, r * np.sqrt(inside) * 0.55 + lift, -1.0)
    return height, d < r


def blob(x, y, c, rx, ry, lift=0.0, wobble=0.0, lobes=0, phase=0.0, dome=0.6):
    """Ellipse dome, optional flame-like lobes (mane, tail tuft)."""
    px, py = (x - c[0]) / rx, (y - c[1]) / ry
    ang = np.arctan2(py, px)
    rad = np.hypot(px, py)
    edge = 1.0 + wobble * np.sin(lobes * ang + phase)
    inside = np.clip(1.0 - (rad / edge) ** 2, 0.0, 1.0)
    height = np.where(rad < edge, min(rx, ry) * np.sqrt(inside) * dome + lift, -1.0)
    return height, rad < edge


def star_relief(x, y, center=STAR_CENTER, r_out=STAR_R_OUTER, r_in=STAR_R_INNER, points=8, peak=0.045):
    """Faceted eight-pointed star: ridges run along the points, valleys between them."""
    px, py = x - center[0], y - center[1]
    rho = np.hypot(px, py)
    ang = np.mod(np.arctan2(py, px) - np.pi / 2, 2 * np.pi / points)
    half = np.pi / points
    t = np.abs(ang - half) / half            # 1 at a point, 0 between points
    # straight star edges: interpolate the edge in polar coordinates between tip and valley
    edge = 1.0 / ((1 - t) / r_in + t / r_out)
    inside = rho < edge
    height = np.where(inside, peak * np.clip(1.0 - rho / edge, 0, 1) ** 0.8 + 0.004, -1.0)
    return height, inside


def shield_half_width(y):
    """Heater shield outline: straight sides above the shoulder, curved to a point below."""
    yy = np.clip(y / SHIELD_SHOULDER, 0.0, 1.0)
    curved = 0.5 * (1.0 - (1.0 - yy) ** 1.9) ** 0.62
    return np.where(y >= SHIELD_SHOULDER, 0.5, curved)


def shield_sdf(x, y):
    """Approximate signed distance (negative inside) in shield units."""
    hw = shield_half_width(y)
    side = np.abs(x) - hw
    top = y - SHIELD_H
    bottom = -y
    return np.maximum(np.maximum(side, top), bottom)


# --------------------------------------------------------------------------- the lion
def lion_parts():
    """(kind, params, lift, tag). Lifts layer near limbs over far ones; all stay > 0 so
    thin parts never sink under the field."""
    far, body, near, top = 0.004, 0.010, 0.020, 0.034
    parts = [
        # far limbs (lowest relief)
        ("limb", ((-0.04, 0.635), (-0.16, 0.600), 0.032, 0.025), far, "body"),    # far foreleg upper
        ("limb", ((-0.16, 0.600), (-0.228, 0.668), 0.025, 0.020), far, "body"),   # far foreleg lower
        ("blob", ((-0.243, 0.683), 0.028, 0.025), far, "paw"),
        ("limb", ((0.12, 0.40), (-0.03, 0.38), 0.055, 0.030), far, "body"),       # raised hind thigh
        ("limb", ((-0.03, 0.38), (-0.10, 0.30), 0.028, 0.022), far, "body"),      # raised hind shin
        ("limb", ((-0.10, 0.30), (-0.165, 0.318), 0.022, 0.018), far, "paw"),     # raised hind foot
        # tail: S-curve ending in a flame tuft
        ("limb", ((0.17, 0.38), (0.262, 0.50), 0.016, 0.013), far, "body"),
        ("limb", ((0.262, 0.50), (0.222, 0.66), 0.013, 0.012), far, "body"),
        ("limb", ((0.222, 0.66), (0.282, 0.80), 0.012, 0.011), far, "body"),
        ("blob", ((0.300, 0.850), 0.040, 0.050, 0.0, 0.25, 5, 0.6, 0.35), far, "mane"),
        # torso: deep chest, narrow waist, round haunch
        ("limb", ((-0.03, 0.62), (0.085, 0.465), 0.072, 0.050), body, "body"),
        ("blob", ((0.105, 0.425), 0.078, 0.082), body, "body"),
        ("blob", ((-0.06, 0.68), 0.088, 0.105), body + 0.004, "body"),
        # mane behind the head, down the neck (gilded)
        ("blob", ((-0.055, 0.815), 0.118, 0.138, 0.0, 0.16, 9, 0.4, 0.32), body + 0.010, "mane"),
        # head on top of the mane
        ("blob", ((-0.118, 0.862), 0.062, 0.058), top, "head"),
        ("limb", ((-0.150, 0.850), (-0.218, 0.835), 0.040, 0.029), top + 0.002, "head"),
        ("blob", ((-0.072, 0.928), 0.022, 0.028), top - 0.006, "head"),           # ear
        ("limb", ((-0.212, 0.808), (-0.262, 0.818), 0.008, 0.005), top - 0.004, "head"),  # tongue
        # near foreleg raised high toward the star
        ("limb", ((-0.07, 0.705), (-0.195, 0.745), 0.040, 0.029), near, "body"),
        ("limb", ((-0.195, 0.745), (-0.248, 0.852), 0.029, 0.023), near, "body"),
        ("blob", ((-0.258, 0.878), 0.032, 0.029), near, "paw"),
        # near hind leg, planted
        ("limb", ((0.085, 0.40), (-0.018, 0.282), 0.070, 0.035), near, "body"),
        ("limb", ((-0.018, 0.282), (0.048, 0.178), 0.033, 0.025), near, "body"),
        ("limb", ((0.048, 0.178), (-0.048, 0.140), 0.025, 0.020), near, "paw"),
    ]
    # claws: three short hooks per visible paw
    for (cx, cy), direction, lift in (((-0.258, 0.878), (-0.55, 0.85), near), ((-0.243, 0.683), (-0.95, 0.3), far),
                                      ((-0.048, 0.140), (-1.0, -0.15), near), ((-0.165, 0.318), (-1.0, 0.2), far)):
        dx, dy = direction
        norm = (dx * dx + dy * dy) ** 0.5
        dx, dy = dx / norm, dy / norm
        for k in (-1, 0, 1):
            ox, oy = -dy * 0.014 * k, dx * 0.014 * k
            a = (cx + dx * 0.020 + ox, cy + dy * 0.020 + oy)
            b = (cx + dx * 0.040 + ox * 1.3, cy + dy * 0.040 + oy * 1.3)
            parts.append(("limb", (a, b, 0.008, 0.003), lift + 0.004, "paw"))
    return parts


def lion_relief(x, y):
    """Height (shield units, < 0 outside) and masks: body, mane (gilded)."""
    height = np.full(x.shape, -1.0)
    mane = np.zeros(x.shape, dtype=bool)
    anymask = np.zeros(x.shape, dtype=bool)
    for kind, params, lift, tag in lion_parts():
        if kind == "limb":
            h, m = limb(x, y, *params, lift=lift)
        else:
            c, rx, ry, *rest = params
            wobble, lobes, phase, dome = (rest[1], rest[2], rest[3], rest[4]) if len(rest) >= 5 else (0.0, 0, 0.0, 0.6)
            h, m = blob(x, y, c, rx, ry, lift=lift, wobble=wobble, lobes=lobes, phase=phase, dome=dome)
        better = h > height
        height = np.where(better, h, height)
        mane = np.where(better, tag == "mane", mane)
        anymask |= m
    # carved detail: flame-like mane locks, eye, mouth, rib grooves on the waist
    ang = np.arctan2(y - 0.815, x + 0.055)
    rad = np.hypot(x + 0.055, y - 0.815)
    locks = 0.005 * np.sin(ang * 13 + np.sin(rad * 45) * 1.6) * mane
    height = np.where(anymask, height + locks, height)
    eye = np.hypot(x + 0.140, y - 0.878) < 0.010
    height = np.where(eye, height - 0.010, height)
    mouth, _ = _seg_dist(x, y, (-0.175, 0.828), (-0.228, 0.820))
    height = np.where(anymask & (mouth < 0.004), height - 0.008, height)
    for a, b in (((-0.005, 0.585), (0.045, 0.530)), ((0.020, 0.600), (0.068, 0.548)), ((0.045, 0.615), (0.090, 0.565))):
        g, _ = _seg_dist(x, y, a, b)
        height = np.where(anymask & (g < 0.0035), height - 0.004, height)
    return height, anymask, mane & anymask


def arms(x, y, field_height=0.03, relief_scale=1.0):
    """Full achievement on the shield. Returns dict of numpy arrays (shield units):
    height (0 outside shield), inside, gilded (mane, star, bordure), figure (lion or star)."""
    sd = shield_sdf(x, y)
    inside = sd < 0
    # shield: field plus a rounded raised bordure
    bord = np.clip(1.0 - np.abs(sd + BORDURE * 0.5) / (BORDURE * 0.5), 0, 1)
    height = np.where(inside, field_height + 0.022 * np.sqrt(bord), 0.0)
    lh, lmask, mane = lion_relief(x, y)
    sh, smask = star_relief(x, y)
    figure_h = np.maximum(lh, sh) * relief_scale
    fig = (lmask | smask) & (sd < -BORDURE)
    height = np.where(fig, np.maximum(height, field_height + np.maximum(figure_h, 0)), height)
    gilded = (mane | smask | ((bord > 0.15) & inside)) & inside
    return dict(height=height, inside=inside, gilded=gilded, figure=fig, sdf=sd, bordure=(bord > 0.15) & inside)
