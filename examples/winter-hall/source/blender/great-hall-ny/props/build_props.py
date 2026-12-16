"""great-hall-ny — layer L2 props. Fully procedural Blender geometry -> FBX for Unreal 5.9.

Run headless from the repo root:

    blender -b -P blender/great-hall-ny/props/build_props.py -- [--only goblet,tree_9m] \
        [--no-export] [--no-preview] [--vignette]

Outputs
    assets/great-hall-ny/fbx/gh_props_<name>.fbx   one mesh per file, transforms baked
    assets/great-hall-ny/fbx/MANIFEST.md          L2 section: sizes, pivots, slots, masks, tris
    renders/great-hall-ny/assets/                 Cycles turnarounds (<= 960 px) + contact sheet

Units: modelled in metres, +Z up, front faces -Y. The FBX exporter bakes 1 m -> 100 cm, so UE
reads true size at import scale 1.0 (1 uu = 1 cm). No images are read or produced for the
assets: every material is a named slot; wear lives in geometry and in the "Wear" vertex colour
(see meshkit.py for the channel convention, MANIFEST.md for the per-asset meaning).
"""
import argparse
import fnmatch
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heraldry  # noqa: E402
import meshkit as mk  # noqa: E402
from meshkit import TAU, MeshBuilder, clamp01, fbm, lerp, smoothstep  # noqa: E402

# =========================================================================== SIZES (metres)
# The lead artist may retune these after the previz blocking; everything scales from here.
CANDLE_VARIANTS = {                 # height, radius (radius must stay < CANDLESTICK_SOCKET_R)
    "tall": dict(height=0.30, radius=0.0215, drips=3),
    "mid": dict(height=0.20, radius=0.0220, drips=3),
    "stub": dict(height=0.11, radius=0.0230, drips=2),
}
CANDLE_SEGMENTS = 10                # instanced x400: keep <= 300 tris
FLAME_HEIGHT = 0.038
FLAME_RADIUS = 0.0078

TREE_HEIGHTS = {"9m": 9.0, "5m": 5.0, "3m": 3.0}          # total, floor to star tip
TREE_TRI_BUDGET = {"9m": 150_000, "5m": 80_000, "3m": 40_000}
TREE_RADIUS_RATIO = 0.27            # widest needle radius / height
TREE_TUB_HEIGHT = 0.62              # for the 9 m tree; smaller trees scale by sqrt(height/9)
TREE_TUB_RADIUS = 0.50
TREE_TOPPER_RADIUS = 0.34
TREE_ORNAMENTS = 170                # for the 9 m tree; scales by (height/9)^1.6
TREE_GOLD_STARS = 44
TREE_LIGHT_TURNS = {"9m": 10, "5m": 7, "3m": 5}
TREE_LIGHT_SPACING = 0.12           # metres between bulbs on the strand

GOBLET_HEIGHT = 0.20
PLATE_DIAMETER = 0.27
CRACKER_LENGTH = 0.26
JUG_HEIGHT = 0.26
PLATTER_LENGTH = 0.46               # roast bird platter
PIE_DIAMETER = 0.26
FRUIT_BOWL_DIAMETER = 0.30
BREAD_LENGTH = 0.28
CANDLESTICK_HEIGHT = 0.225
CANDLESTICK_SOCKET_R = 0.0238
TUREEN_DIAMETER = 0.30              # body, without handles
KNIFE_LENGTH = 0.23
FORK_LENGTH = 0.20
SPOON_LENGTH = 0.19

BRAZIER_HEIGHT = 0.86
BRAZIER_BOWL_DIAMETER = 0.64
WREATH_DIAMETER = 1.60
SWAG_SPAN = 3.0
SWAG_SAG = 0.45
SWAG_TAIL = 0.60
CREST_WIDTH = 1.40
CREST_HEIGHT = 1.75
CREST_TRI_TARGET = 80_000
BANNER_WIDTH = 1.20
BANNER_LENGTH = 3.20
BANNER_TRI_TARGET = 40_000
FALLEN_NEEDLES_PATCH = (1.0, 0.35)

# =========================================================================== paths / args


def find_repo_root(start):
    """Walk up from this script until the studio root (it holds AGENTS.md)."""
    path = os.path.dirname(os.path.abspath(start))
    while not os.path.exists(os.path.join(path, "AGENTS.md")):
        parent = os.path.dirname(path)
        if parent == path:
            raise RuntimeError("studio root with AGENTS.md not found above " + start)
        path = parent
    return path


REPO = find_repo_root(__file__)
FBX_DIR = os.path.join(REPO, "assets", "great-hall-ny", "fbx")
PREVIEW_DIR = os.path.join(REPO, "renders", "great-hall-ny", "assets")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--only", default="", help="comma list of asset short names (globs ok)")
    p.add_argument("--no-export", action="store_true")
    p.add_argument("--no-preview", action="store_true")
    p.add_argument("--vignette", action="store_true", help="also render the feast vignette")
    p.add_argument("--samples", type=int, default=64)
    return p.parse_args(argv)


# =========================================================================== small helpers
def remat(mb, start, fn):
    """Re-slot faces added since `start`: fn(centroid, face_vertex_indices) -> slot or None."""
    for fi in range(start[1], len(mb.faces)):
        f = mb.faces[fi]
        c = sum((mb.verts[i] for i in f), Vector()) / len(f)
        slot = fn(c, f)
        if slot:
            mb.face_mat[fi] = mb.slot(slot)


def shell(outer, thickness, inner_bottom):
    """Outer profile (bottom centre -> rim) + inward offset back down to a pole."""
    inner = []
    for k in range(len(outer) - 1, 0, -1):
        (r0, z0), (r1, z1) = outer[k - 1], outer[k]
        dr, dz = r1 - r0, z1 - z0
        ln = math.hypot(dr, dz) or 1.0
        nr, nz = dz / ln, -dr / ln
        r, z = outer[k][0] - nr * thickness, outer[k][1] - nz * thickness
        if z <= inner_bottom + thickness * 0.5 or r <= thickness:
            break
        inner.append((r, z))
    rim = outer[-1]
    return outer + [(rim[0] - thickness * 0.5, rim[1] + thickness * 0.15)] + inner + [(0.0, inner_bottom)]


def ang_diff(a, b):
    return (a - b + math.pi) % TAU - math.pi


def scaled(mb, start, factor):
    mb.transform(start, Matrix.Scale(factor, 4))


# =========================================================================== candles
def build_candle(variant):
    cfg = CANDLE_VARIANTS[variant]
    H, R = cfg["height"], cfg["radius"]
    mb = MeshBuilder(f"gh_props_candle_{variant}")
    r = mk.rng(mb.name)
    off = mk.offset_for(mb.name)
    drip_angle = r.uniform(0, TAU)
    melt = 0.45 * R

    def melt_at(a):
        side = max(0.0, math.cos(ang_diff(a, drip_angle))) ** 2
        return -melt * side + 0.0016 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, 0)) + off)

    profile = [(0, 0), (R, 0), (R * 1.006, H * 0.35), (R * 0.994, H * 0.70), (R, H - 0.012),
               (R * 1.035, H - 0.004), (R * 0.92, H + 0.0015), (R * 0.60, H - 0.0045), (0, H - 0.008)]
    top_weight = {4: 0.35, 5: 1.0, 6: 1.0, 7: 1.0, 8: 1.0}

    def disp(co, a, row):
        if 1 <= row <= 5:
            k = 1.0 + 0.03 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, co.z * 18)) + off)
            co.x *= k
            co.y *= k
        co.z += melt_at(a) * top_weight.get(row, 0.0)
        return co

    def col(co, a, row):
        return (0.9 if row in (5, 6) else 0.0,          # R thin translucent rim
                0.55 if row >= 7 else 0.0,              # G soot around the wick
                0.6 if row >= 5 else 0.0, 0.0)          # B freshly melted wax (glossy)

    mk.lathe(mb, profile, CANDLE_SEGMENTS, "Wax", disp=disp, col=col)

    # wax runs: start over the low side of the rim, crawl down, end in a fat bead
    for k in range(cfg["drips"]):
        a = drip_angle + r.uniform(-0.6, 0.6)
        z_top = H - 0.002 + melt_at(a)
        length = r.uniform(0.25, 0.55) * min(H * 0.8, 0.12)
        pts, radii = [], []
        for i, t in enumerate((0.0, 0.33, 0.66, 1.0)):
            aa = a + 0.05 * math.sin(t * 5 + k)
            rr = R * (0.99 if i == 0 else 1.0) + 0.0012
            pts.append((rr * math.cos(aa), rr * math.sin(aa), z_top - length * t))
            radii.append((0.0036, 0.0030, 0.0026, 0.0040)[i])
        tangential = Vector((-math.sin(a), math.cos(a), 0))
        mk.sweep(mb, pts, radii, 5, "Wax", cap_start=False, aspect=0.7, normal_ref=tangential,
                 col=lambda co, i, j: (0.3, 0.0, 1.0, 0.0))

    # wick: charred, slightly bent
    lean = Vector((math.cos(drip_angle + 2.0), math.sin(drip_angle + 2.0), 0)) * 0.0025
    wick = [Vector((0, 0, H - 0.009)), Vector((0, 0, H + 0.002)) + lean * 0.3, Vector((0, 0, H + 0.010)) + lean]
    mk.sweep(mb, wick, [0.0012, 0.0011, 0.0008], 3, "Wick", cap_start=False,
             col=lambda co, i, j: (0.0, 1.0, 0.0, 0.0))
    notes = dict(wick_tip=tuple(round(c, 4) for c in wick[-1]))
    return mb, notes


def build_flame():
    mb = MeshBuilder("gh_props_candle_flame")
    Hf, Rf = FLAME_HEIGHT, FLAME_RADIUS
    ts = (0.0, 0.05, 0.14, 0.27, 0.43, 0.61, 0.80, 1.0)

    def shape(t):
        return math.sin(math.pi * min(1.0, t ** 0.62)) ** 0.85 * (1 - 0.25 * t)

    outer = [(Rf * shape(t), Hf * t) for t in ts]
    outer[0] = (0.0, 0.0)
    outer[-1] = (0.0, Hf)
    mk.lathe(mb, outer, 8, "Flame", col=lambda co, a, row: (co.z / Hf, 0.0, 0.0, 1.0))
    core_h, core_r = Hf * 0.46, Rf * 0.52
    core = [(0.0, 0.002)] + [(core_r * shape(t), 0.002 + core_h * t) for t in (0.12, 0.35, 0.6, 0.85)] + [(0.0, 0.002 + core_h)]
    mk.lathe(mb, core, 6, "Flame", col=lambda co, a, row: (co.z / Hf, 1.0, 0.0, 1.0))
    return mb, dict()


# =========================================================================== christmas trees
def build_tree(label):
    """Fir (Nordmann-like): tub, trunk, whorled branches carrying needle cards, glass balls,
    gold eight-pointed stars, a faceted star on top. Returns tree + separate light strand."""
    H = TREE_HEIGHTS[label]
    s = H / 9.0
    mb = MeshBuilder(f"gh_props_tree_{label}")
    lights = MeshBuilder(f"gh_props_tree_lights_{label}")
    r = mk.rng(mb.name)
    off = mk.offset_for(mb.name)

    tub_h, tub_r = TREE_TUB_HEIGHT * s ** 0.5, TREE_TUB_RADIUS * s ** 0.5
    topper_r = TREE_TOPPER_RADIUS * s ** 0.8
    apex = H - topper_r * 2.05
    z0 = tub_h + 0.10 * s
    Rb = TREE_RADIUS_RATIO * H

    def env(z):
        t = clamp01((apex - z) / (apex - z0))
        return Rb * t ** 0.95 + 0.04 * s

    def axis(z):
        return Vector((0.04 * s * noise.noise(Vector((0.0, 0.0, z * 0.35)) + off),
                       0.04 * s * noise.noise(Vector((5.0, 0.0, z * 0.35)) + off), z))

    # ---- tub: oak staves + iron hoops + soil
    stave_n = 28
    tub_prof = [(0, 0.004), (tub_r * 0.86, 0.004), (tub_r * 0.88, 0.0), (tub_r * 0.9, 0.0),
                (tub_r * 0.92, tub_h * 0.05), (tub_r, tub_h), (tub_r - 0.025, tub_h + 0.004),
                (tub_r - 0.035, tub_h - 0.03), (tub_r - 0.04, tub_h - 0.07), (0, tub_h - 0.06)]

    def tub_disp(co, a, row):
        seam = abs(math.sin(a * stave_n / 2.0))
        k = 1.0 - (0.006 / tub_r) * (1.0 - smoothstep(0.0, 0.25, seam)) if 1 <= row <= 6 else 1.0
        co.x *= k
        co.y *= k
        return co

    def tub_col(co, a, row):
        seam = 1.0 - smoothstep(0.0, 0.3, abs(math.sin(a * stave_n / 2.0)))
        return (0.6 if row in (5, 6) else 0.0, max(seam * 0.8, 0.4 if row <= 2 else 0.0), 0.0, 0.0)

    start = mb.mark()
    mk.lathe(mb, tub_prof, stave_n * 2, "Wood", disp=tub_disp, col=tub_col)
    remat(mb, start, lambda c, f: "Soil" if c.z > tub_h - 0.075 and math.hypot(c.x, c.y) < tub_r - 0.045 else None)
    for hz in (0.16, 0.78):
        zc = tub_h * hz
        rr = lerp(tub_r * 0.92, tub_r, hz) + 0.003
        band = [(rr - 0.003, zc - 0.022), (rr + 0.004, zc - 0.02), (rr + 0.005, zc), (rr + 0.004, zc + 0.02), (rr - 0.003, zc + 0.022)]
        mk.lathe(mb, band, stave_n * 2, "Iron", col=lambda co, a, row: (0.5 if row in (1, 3) else 0.1, 0.4, 0.0, 0.0))

    # ---- trunk
    trunk_r0 = 0.10 * s ** 0.8
    zs = list(np.linspace(tub_h - 0.12, apex + 0.12, max(6, int((apex - tub_h) / 0.45))))
    mk.sweep(mb, [axis(z) for z in zs], [lerp(trunk_r0, 0.012, (z - zs[0]) / (zs[-1] - zs[0])) for z in zs],
             7, "Bark", col=lambda co, i, j: (0.0, 0.6, 0.0, 0.0))

    def trunk_r(z):
        return lerp(trunk_r0, 0.012, clamp01((z - zs[0]) / (zs[-1] - zs[0])))

    # ---- branches and needle cards
    budget = TREE_TRI_BUDGET[label]
    spacing = 0.040 * s ** 0.35          # along-branch distance between side twigs
    card_w = 0.13 * s ** 0.3
    hang_points = []
    floor_clear = 0.22 * s ** 0.5

    def branch(zb, theta, length, rank):
        base = axis(zb)
        hdir = Vector((math.cos(theta), math.sin(theta), 0.0))
        side_dir = Vector((-math.sin(theta), math.cos(theta), 0.0))
        rel = zb / H
        rise = lerp(-0.04, 0.42, rel ** 1.8)
        droop = lerp(0.32, 0.06, rel)
        curl = r.uniform(-0.08, 0.08)
        pts = []
        for i in range(5):
            t = i / 4
            p = base + hdir * (trunk_r(zb) + length * t) + Vector((0, 0, length * (rise * t - droop * t * t)))
            p += side_dir * (curl * length * math.sin(math.pi * t))
            p.z = max(p.z, floor_clear + 0.06 * t)       # lowest boughs sweep out, never into the floor
            pts.append(p)
        mk.sweep(mb, pts, [0.022 * s ** 0.6 * (1 - 0.8 * i / 4) + 0.003 for i in range(5)], 3, "Bark",
                 cap_start=False, col=lambda co, i, j: (0.0, 0.5, 0.0, 0.0))

        def at(t):
            x = t * 4
            i = min(int(x), 3)
            f = x - i
            return pts[i].lerp(pts[i + 1], f), (pts[i + 1] - pts[i]).normalized()

        steps = max(2, int(length / spacing))
        for k in range(steps + 1):
            t = 0.08 + 0.92 * k / steps
            p, tang = at(t)
            side = tang.cross(Vector((0, 0, 1))).normalized()
            up = side.cross(tang).normalized()
            sign = 1 if k % 2 == 0 else -1
            remaining = length * (1.0 - t)
            twig = clamp01(0.36 * min(remaining + 0.22 * s, 0.85 * s ** 0.5)) + 0.07
            twig *= r.uniform(0.8, 1.15)
            radial = Vector((p.x, p.y, 0.0))
            envr = max(env(p.z), 0.05)
            interior = clamp01(1.0 - radial.length / envr) ** 0.7
            fresh = clamp01(t ** 3.0 * r.uniform(0.5, 1.0))
            dry = r.uniform(0.4, 1.0) if r.random() < 0.04 else 0.0
            outward = (radial.normalized() if radial.length > 1e-4 else hdir) + Vector((0, 0, 0.35))
            # side twig: one flat spray in the bough plane + one crossed spray for volume
            d = (tang * math.cos(0.9) + side * sign * math.sin(0.9) + up * r.uniform(-0.15, 0.2)).normalized()
            for roll, wk, lk in ((r.uniform(-0.35, 0.35), 1.0, 1.0), (sign * r.uniform(0.9, 1.3), 0.75, 0.8)):
                card_side = d.cross(up).normalized()
                card_side = (card_side * math.cos(roll) + up * math.sin(roll)).normalized()
                mk.card(mb, p, d, card_side, twig * lk, card_w * wk * r.uniform(0.85, 1.1), "Needles", bend=0.18,
                        segments=2, col=(fresh, interior, dry, r.random()), normal_hint=outward, taper=0.55)
            # short spray riding on top of the bough
            if r.random() < 0.7:
                q = p + up * 0.015 * s ** 0.5
                d2 = (tang + up * r.uniform(0.05, 0.35) + side * r.uniform(-0.4, 0.4)).normalized()
                mk.card(mb, q, d2, d2.cross(up), twig * 0.7, card_w * 0.75, "Needles", bend=0.1,
                        segments=1, col=(fresh, interior * 0.8, dry, r.random()), normal_hint=outward, taper=0.6)
        tip, tang = at(1.0)
        mk.card(mb, tip - tang * 0.05, tang, tang.cross(Vector((0, 0, 1))), 0.24 * s ** 0.4, card_w * 0.85,
                "Needles", bend=0.12, segments=2, col=(1.0, 0.0, 0.0, r.random()), normal_hint=hdir + Vector((0, 0, 0.3)))
        if rank == 0:
            for t in (0.62, 0.78, 0.9):
                hang_points.append(at(t)[0])

    whorl_gap = 0.30 * s ** 0.6
    n_whorls = int((apex - z0) / whorl_gap)
    for w in range(n_whorls):
        zw = z0 + w * whorl_gap + r.uniform(-0.15, 0.15) * whorl_gap
        rel = env(zw) / Rb
        n = max(3, min(9, round(4 + 5 * rel)))
        phase = w * 2.39996
        for k in range(n):
            theta = phase + TAU * k / n + r.uniform(-0.2, 0.2)
            length = max(0.12 * s ** 0.5, env(zw) * r.uniform(0.86, 1.03) - trunk_r(zw))
            branch(zw, theta, length, 0)
        for k in range(2 if rel > 0.25 else 1):      # interstitial, shorter branches
            zi = zw + whorl_gap * r.uniform(0.35, 0.65)
            length = max(0.1 * s ** 0.5, env(zi) * r.uniform(0.45, 0.7))
            branch(zi, r.uniform(0, TAU), length, 1)
    # leader: a few upward cards at the very top
    for k in range(6):
        a = TAU * k / 6
        d = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 1.0)).normalized()
        mk.card(mb, axis(apex - 0.25 * s), d, Vector((-math.sin(a), math.cos(a), 0)), 0.45 * s ** 0.5, card_w * 0.7,
                "Needles", bend=0.0, col=(1.0, 0.0, 0.0, r.random()), normal_hint=d)

    needle_tris = mb.tri_count()

    # ---- glass balls (separate slot), gold caps
    r.shuffle(hang_points)
    n_balls = int(TREE_ORNAMENTS * s ** 1.6)
    placed = []
    min_gap = 0.36 * s ** 0.5
    for p in hang_points:
        if len(placed) >= n_balls:
            break
        if any((p - q).length < min_gap for q in placed):
            continue
        placed.append(p)
        rad = r.uniform(0.07, 0.11) * s ** 0.3
        hook = 0.02 + rad * 0.3
        c = p - Vector((0, 0, hook + rad))
        ball_id = r.random()
        wear_dir = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized()

        def ball_col(co, cc, _c=c, _rad=rad, _id=ball_id, _wd=wear_dir):
            d = (co - _c) / _rad
            lacquer = smoothstep(0.55, 0.95, d.z) * (0.6 + 0.4 * noise.noise(co * 90))
            scratch = 0.25 * max(0.0, d.dot(_wd)) ** 6
            return (clamp01(lacquer + scratch), 0.0, 0.0, _id)
        mk.sphere(mb, c, rad, 10, 7, "Glass", col=ball_col)
        cap_h = rad * 0.22
        cap = [(0, c.z + rad * 0.9), (rad * 0.26, c.z + rad * 0.9), (rad * 0.28, c.z + rad * 0.9 + cap_h),
               (rad * 0.12, c.z + rad * 0.9 + cap_h * 1.2), (0, c.z + rad * 0.9 + cap_h * 1.2)]
        st = mb.mark()
        mk.lathe(mb, cap, 6, "Gold", col=lambda co, a, row: (0.4, 0.3, 0.0, ball_id))
        mb.transform(st, Matrix.Translation(Vector((c.x, c.y, 0))))
        mk.sweep(mb, [Vector((c.x, c.y, c.z + rad * 0.9 + cap_h * 1.2)), p], 0.0012, 3, "Gold",
                 col=lambda co, i, j: (0.3, 0.3, 0.0, ball_id))

    # ---- small gold eight-pointed stars hanging among the balls
    n_stars = int(TREE_GOLD_STARS * s ** 1.5)
    star_pts = [p for p in hang_points if all((p - q).length > min_gap * 0.6 for q in placed)]
    for p in star_pts[:n_stars]:
        sr = r.uniform(0.05, 0.07) * s ** 0.3
        radial = Vector((p.x, p.y, 0)).normalized()
        c = p - Vector((0, 0, 0.03 + sr))
        rot = radial.to_track_quat("Z", "Y").to_matrix().to_4x4()
        mtx = Matrix.Translation(c) @ rot @ Matrix.Rotation(r.uniform(-0.3, 0.3), 4, "Z")
        elem = r.random()
        mk.extrude_outline(mb, mk.star_outline(8, sr, sr * 0.42), 0.006, "Gold", bevel_center=0.008,
                           matrix=mtx @ Matrix.Translation((0, 0, -0.003)), col=lambda co, cc, _e=elem: (0.35, 0.2, 0.0, _e))
        mk.sweep(mb, [c + Vector((0, 0, sr * 0.95)), p], 0.0012, 3, "Gold")

    # ---- topper: faceted eight-pointed star facing -Y on a gold spike
    tc = Vector((0, 0, apex + topper_r * 1.05))
    spike = [(0, apex - 0.25 * s), (0.02 * s ** 0.6, apex - 0.25 * s), (0.012 * s ** 0.6, tc.z - topper_r * 0.4), (0, tc.z)]
    mk.lathe(mb, spike, 8, "Gold", col=lambda co, a, row: (0.3, 0.2, 0.0, 0.0))
    face_front = Matrix.Translation(tc) @ Matrix.Rotation(math.pi / 2, 4, "X")
    mk.extrude_outline(mb, mk.star_outline(8, topper_r, topper_r * 0.40), 0.03 * s ** 0.6, "Gold",
                       bevel_center=0.07 * s ** 0.6, matrix=face_front @ Matrix.Translation((0, 0, -0.015 * s ** 0.6)),
                       col=lambda co, cc: (0.5, 0.1, 0.0, 0.0))

    # ---- light strand (separate mesh): spiral, draped between branch tips
    turns = TREE_LIGHT_TURNS[label]
    z_top, z_bot = apex - 0.35 * s, z0 + 0.25 * s
    sag = 0.10 * s ** 0.5
    dense = []
    n_dense = int(5000 * s ** 0.7)
    theta0 = r.uniform(0, TAU)
    for i in range(n_dense + 1):
        u = i / n_dense
        z = lerp(z_top, z_bot, u ** 0.9)
        th = theta0 + TAU * turns * u
        drape = sag * math.sin(math.pi * ((th / (TAU / 7.0)) % 1.0))
        wander = noise.noise(Vector((math.cos(th) * 1.5, math.sin(th) * 1.5, z * 0.8)) + off)
        rad = env(z) * (0.80 + 0.10 * wander) * (1.0 - 0.06 * math.sin(math.pi * ((th / (TAU / 7.0)) % 1.0)))
        z += 0.12 * s ** 0.5 * noise.noise(Vector((th * 0.7, z * 0.3, 3.0)) + off)
        dense.append(Vector((rad * math.cos(th), rad * math.sin(th), z - drape)))
    path = [dense[0]]
    acc = 0.0
    for a, b in zip(dense, dense[1:]):
        acc += (b - a).length
        if acc >= 0.05:
            path.append(b)
            acc = 0.0
    mk.sweep(lights, path, 0.0022, 3, "Wire", col=lambda co, i, j: (0.0, 0.0, i / len(path), 0.0))
    bulbs = []
    acc = 0.0
    for a, b in zip(path, path[1:]):
        acc += (b - a).length
        if acc >= TREE_LIGHT_SPACING:
            bulbs.append(b)
            acc = 0.0
    dim = {int(len(bulbs) * 0.37), int(len(bulbs) * 0.81)} if label == "9m" else {int(len(bulbs) * 0.5)}
    for k, p in enumerate(bulbs):
        radial = Vector((p.x, p.y, 0)).normalized()
        d = (radial * 0.7 + Vector((0, 0, 0.45)) + Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0))).normalized()
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        mtx = Matrix.Translation(p) @ rot
        bid, order, dimf = r.random(), k / max(1, len(bulbs) - 1), 1.0 if k in dim else 0.0
        st = lights.mark()
        mk.lathe(lights, [(0, 0), (0.0042, 0), (0.0042, 0.009), (0, 0.009)], 6, "Wire",
                 col=lambda co, a, row: (0.0, dimf, order, bid))
        mk.lathe(lights, [(0, 0.008), (0.0058, 0.011), (0.0062, 0.017), (0.0035, 0.024), (0, 0.027)], 6, "Bulb",
                 col=lambda co, a, row: (1.0, dimf, order, bid))
        lights.transform(st, mtx)

    notes = dict(needle_tris=needle_tris, balls=len(placed), stars=min(n_stars, len(star_pts)),
                 bulbs=len(bulbs), budget=budget)
    return mb, lights, notes


# =========================================================================== feast set
def build_goblet():
    mb = MeshBuilder("gh_props_goblet")
    off = mk.offset_for(mb.name)
    band_lo, band_hi = 0.131, 0.172
    band = [(0.0440 + 0.0022 * (z - band_lo) / (band_hi - band_lo), z) for z in np.arange(band_lo, band_hi, 0.0021)]
    outer = [(0, 0.0015), (0.036, 0.0), (0.040, 0.0015), (0.041, 0.005), (0.039, 0.008), (0.033, 0.011),
             (0.024, 0.016), (0.015, 0.024), (0.0105, 0.034), (0.0095, 0.046), (0.012, 0.054), (0.0165, 0.060),
             (0.0168, 0.063), (0.0165, 0.066), (0.012, 0.072), (0.0095, 0.080), (0.010, 0.090), (0.014, 0.096),
             (0.022, 0.101), (0.031, 0.107), (0.038, 0.115), (0.0425, 0.124), (0.0447, 0.1265), (0.0447, 0.1292),
             (0.0432, 0.131)] + [tuple(p) for p in band] + \
            [(0.0468, 0.1738), (0.0468, 0.1768), (0.0457, 0.1790), (0.0462, 0.190), (0.0470, 0.198), (0.0472, 0.2)]
    prof = outer + [(0.0459, 0.2006), (0.0449, 0.198), (0.0441, 0.185), (0.0428, 0.16), (0.039, 0.135),
                    (0.031, 0.118), (0.018, 0.1095), (0, 0.1065)]
    dent_a, dent_z = 0.9, 0.186
    leaves = [(math.pi / 12 + k * math.pi / 3, 1 if k % 2 else -1) for k in range(6)]

    def vine_z(a):
        return 0.1515 + 0.0105 * math.sin(6 * a)

    def groove(a, z, rr):
        g = 0.0
        if band_lo - 0.001 < z < band_hi + 0.001:
            g = max(g, 1.0 - smoothstep(0.0004, 0.0013, abs(z - vine_z(a))))
            for la, sgn in leaves:
                for k in range(-1, 2):
                    aa = la + k * 0.0
                    lz = vine_z(aa) + sgn * 0.0085
                    dist = math.hypot((ang_diff(a, aa)) * rr, z - lz)
                    g = max(g, 1.0 - smoothstep(0.0003, 0.0009, abs(dist - 0.0034)))
            # tiny eight-pointed star punches between the leaves
            for k in range(6):
                sa = k * math.pi / 3 + math.pi / 6 + math.pi / 12
                sz = vine_z(sa) - (1 if k % 2 else -1) * 0.0085
                dx, dz = ang_diff(a, sa) * rr, z - sz
                rho = math.hypot(dx, dz)
                ang = math.atan2(dz, dx)
                edge = 0.0018 + 0.0012 * abs(math.cos(4 * ang))
                g = max(g, 0.6 * (1.0 - smoothstep(edge * 0.8, edge * 1.1, rho)))
        return g

    def disp(co, a, row):
        rr = math.hypot(co.x, co.y)
        if rr < 1e-6:
            return co
        z = co.z
        k = 1.0
        if z > 0.1:
            k += 0.004 * math.sin(2 * a + 0.3)
        if row < len(outer):
            k -= 0.00045 * groove(a, z, rr) / rr
        dent = math.exp(-((ang_diff(a, dent_a) * rr) / 0.011) ** 2 - ((z - dent_z) / 0.0095) ** 2)
        if z > 0.15:
            k -= 0.0030 * dent / rr
        co.x *= k
        co.y *= k
        return co

    def col(co, a, row):
        rr = math.hypot(co.x, co.y)
        g = groove(a, co.z, rr) * 0.9 if row < len(outer) and rr > 1e-6 else 0.0
        if row >= len(outer) + 4:
            g = max(g, 0.35)                               # dried wine film inside the bowl
        dent = math.exp(-((ang_diff(a, dent_a) * rr) / 0.013) ** 2 - ((co.z - dent_z) / 0.012) ** 2)
        polish = 0.35 * smoothstep(0.1, 0.13, co.z) * (1 - smoothstep(0.17, 0.19, co.z))
        stem_rub = 0.7 if 0.05 < co.z < 0.075 else 0.0     # knop rubbed down to brass
        return (stem_rub * (0.6 + 0.4 * fbm(co * 120 + off, 2)), g, clamp01(dent + polish), 0.0)

    mk.lathe(mb, prof, 128, "Gold", disp=disp, col=col)
    mb.curvature_wear(convex=(150.0, 700.0), concave=(150.0, 600.0), noise_scale=90.0)
    return mb, dict()


def build_plate():
    mb = MeshBuilder("gh_props_plate")
    off = mk.offset_for(mb.name)
    prof = [(0, 0.0032), (0.058, 0.0032), (0.060, 0.0), (0.064, 0.0), (0.066, 0.003), (0.085, 0.0082),
            (0.118, 0.0142), (0.131, 0.0162), (0.1345, 0.0178), (0.1356, 0.0196), (0.1350, 0.0214),
            (0.1332, 0.0222), (0.1300, 0.0216), (0.1270, 0.0216), (0.1255, 0.0223), (0.1232, 0.0216),
            (0.105, 0.0206), (0.1015, 0.0186), (0.092, 0.0102), (0.085, 0.0076), (0.06, 0.0069),
            (0.03, 0.0067), (0, 0.0066)]
    rim_rows = set(range(8, 17))
    dents = [(1.1, 0.0012), (4.0, 0.0009)]

    def disp(co, a, row):
        rr = math.hypot(co.x, co.y)
        if rr > 0.12:
            for da, depth in dents:
                co.z -= depth * math.exp(-(ang_diff(a, da) / 0.05) ** 2)
        co.z += 0.0004 * noise.noise(co * 18 + off)
        return co

    def col(co, a, row):
        rr = math.hypot(co.x, co.y)
        top = row >= 11
        knife = (1 - smoothstep(0.05, 0.088, rr)) * (0.55 + 0.45 * fbm(co * 60 + off, 2)) if row >= 18 else 0.0
        finger = 0.0
        if row in rim_rows and top:
            finger = smoothstep(0.1, 0.5, fbm(co * 35 + off, 3)) * 0.8
        return (finger, 0.0, clamp01(knife), 0.0)

    mk.lathe(mb, prof, 64, "Gold", disp=disp, col=col, mat_fn=lambda row: "Gold_Rim" if row in rim_rows else "Gold")
    mb.curvature_wear(convex=(200.0, 900.0), concave=(200.0, 900.0), noise_scale=80.0, r_gain=0.8)
    return mb, dict()


def build_cracker():
    mb = MeshBuilder("gh_props_cracker")
    off = mk.offset_for(mb.name)
    half = 0.13
    body = [(0.0225, z) for z in np.arange(-0.055, 0.0551, 0.0092)]
    band_z = (-0.036, 0.036)
    prof_right = [(0.021, 0.064), (0.0135, 0.074), (0.0125, 0.080), (0.020, 0.100), (0.029, 0.127), (0.0285, half)]
    prof = [(0, -0.071), (0.010, -0.079), (0.026, -0.126)] + [(r_, -z) for r_, z in reversed(prof_right)] + \
           [tuple(p) for p in body] + prof_right + [(0.026, 0.126), (0.010, 0.079), (0, 0.071)]
    edge_rows = {3, len(prof) - 4}
    neck_rows = set(i for i, (r_, z) in enumerate(prof) if 0.07 < abs(z) < 0.085)

    def is_band(z):
        return any(abs(z - b) < 0.006 for b in band_z)

    def disp(co, a, row):
        z = co.z
        rr = math.hypot(co.x, co.y)
        if rr < 1e-6:
            return co
        k = 1.0
        crumple = noise.noise(co * 70 + off)
        k += (0.05 if abs(z) < 0.06 else 0.12) * crumple
        if abs(z) > 0.064:                                    # pleats where the paper is gathered
            pleat = smoothstep(0.064, 0.078, abs(z)) * (1 - smoothstep(0.09, 0.12, abs(z)))
            k += 0.18 * pleat * math.sin(12 * a)
        if is_band(z):
            k += 0.04
        co.x *= k
        co.y *= k
        if row in edge_rows:                                  # zigzag cut, frayed
            co.z += math.copysign(0.0045, z) * (1 if int(round(a / (TAU / 24))) % 2 else -0.3)
        return co

    def col(co, a, row):
        crumple = noise.noise(co * 70 + off)
        fold = smoothstep(0.25, 0.7, crumple)
        r_ = 1.0 if row in edge_rows else 0.0
        g = 0.6 if row in neck_rows else 0.15 * fold
        return (r_ * (0.5 + 0.5 * fbm(co * 200, 2)), g, fold, 0.0)

    def mat_fn(row):
        z = prof[row][1]
        z2 = prof[min(row + 1, len(prof) - 1)][1]
        zc = (z + z2) / 2
        if abs(zc) > 0.06:
            return "Paper_Ends"
        if is_band(zc):
            return "Gold"
        return "Paper"

    mk.lathe(mb, prof, 24, "Paper", disp=disp, col=col, mat_fn=mat_fn)
    mb.transform((0, 0), Matrix.Rotation(math.pi / 2, 4, "Y"))
    return mb, dict()


def build_jug():
    mb = MeshBuilder("gh_props_jug")
    off = mk.offset_for(mb.name)
    outer = [(0, 0.004), (0.050, 0.004), (0.052, 0.0), (0.056, 0.0), (0.058, 0.006), (0.062, 0.016), (0.070, 0.040),
             (0.074, 0.070), (0.0745, 0.100), (0.070, 0.130), (0.062, 0.160), (0.052, 0.185), (0.046, 0.205),
             (0.045, 0.220), (0.048, 0.238), (0.052, 0.252), (0.0545, 0.2595)]
    prof = shell(outer, 0.0032, 0.010)
    n_outer = len(outer)
    dent_a, dent_z = 2.3, 0.105

    def spout_w(a, z):
        return smoothstep(0.200, 0.262, z) * math.exp(-(ang_diff(a, 0.0) / 0.36) ** 2)

    def disp(co, a, row):
        rr = math.hypot(co.x, co.y)
        if rr < 1e-6:
            return co
        w = spout_w(a, co.z)
        pinch = smoothstep(0.205, 0.255, co.z) * math.exp(-((abs(ang_diff(a, 0.0)) - 0.62) / 0.18) ** 2)
        dent = math.exp(-((ang_diff(a, dent_a) * 0.074) / 0.017) ** 2 - ((co.z - dent_z) / 0.016) ** 2)
        hammer = 0.0008 * noise.noise(co * 40 + off)
        new_r = rr + 0.030 * w - 0.005 * pinch - 0.0068 * dent + hammer
        co.x *= new_r / rr
        co.y *= new_r / rr
        co.z += 0.007 * w
        return co

    def col(co, a, row):
        oxide = smoothstep(0.05, 0.45, fbm(co * 22 + off, 4)) * 0.7
        drip = 0.0
        if row < n_outer:
            drip = math.exp(-(ang_diff(a, 0.0) / 0.07) ** 2) * smoothstep(0.14, 0.2, co.z) * (1 - smoothstep(0.24, 0.25, co.z))
        return (0.0, oxide, drip, 0.0)

    mk.lathe(mb, prof, 48, "Pewter", disp=disp, col=col)
    handle = [Vector((-0.0475, 0, 0.228)), Vector((-0.080, 0, 0.240)), Vector((-0.107, 0, 0.212)), Vector((-0.108, 0, 0.160)),
              Vector((-0.092, 0, 0.112)), Vector((-0.074, 0, 0.082)), Vector((-0.070, 0, 0.074))]
    mk.sweep(mb, mk.catmull(handle, 6), [0.010] * 4 + [0.009] * 20 + [0.0075] * 13, 8, "Pewter", aspect=0.55,
             normal_ref=Vector((0, 1, 0)), col=lambda co, i, j: (0.0, 0.2, 0.0, 0.0))
    mk.sphere(mb, (-0.082, 0, 0.247), (0.012, 0.010, 0.006), 10, 6, "Pewter")   # thumb-piece
    mb.curvature_wear(convex=(120.0, 600.0), concave=(100.0, 500.0), noise_scale=60.0)
    return mb, dict()


def build_roast_bird():
    mb = MeshBuilder("gh_props_roast_bird")
    off = mk.offset_for(mb.name)
    r = mk.rng(mb.name)
    sy = 0.70
    plat = [(0, 0.004), (0.17, 0.004), (0.175, 0.0), (0.185, 0.0), (0.19, 0.004), (0.215, 0.018), (0.228, 0.024),
            (0.2315, 0.0272), (0.2295, 0.0292), (0.205, 0.0262), (0.195, 0.022), (0.180, 0.0105), (0.160, 0.0078), (0, 0.0072)]

    def plat_col(co, a, row):
        grease_rim = smoothstep(0.2, 0.6, fbm(co * 18 + off, 3)) if row >= 8 else 0.0
        pool = (1 - smoothstep(0.08, 0.15, math.hypot(co.x, co.y / sy))) * 0.8 if row >= 12 else 0.0
        return (0.0, 0.0, clamp01(grease_rim + pool), 0.0)

    st = mb.mark()
    mk.lathe(mb, plat, 56, "Pewter", col=plat_col)
    mb.transform(st, Matrix.Diagonal((1, sy, 1, 1)))
    mb.curvature_wear(convex=(80.0, 400.0), concave=(80.0, 400.0), start=st)

    base_z = 0.0072
    body_c = Vector((0.0, 0.0, base_z + 0.040))

    def skin(d, co):
        if d.z < 0:
            co.z *= 0.55
        co.y *= 1.0 + 0.14 * (-d.x)
        co.z += 0.018 * max(0.0, d.z) * (1 - d.x * d.x) * max(0.0, 1 - abs(d.y) * 0.8)
        co.z -= 0.007 * math.exp(-(d.y / 0.16) ** 2) * max(0.0, d.z) ** 2       # breastbone valley
        co += d * (0.0022 * noise.noise(co * 55 + off) + 0.0009 * noise.noise(co * 160 + off))
        return co

    def skin_col(co, cc):
        rel = co - body_c
        up = clamp01(rel.z / 0.07)
        char = clamp01(0.45 + 0.5 * up ** 1.5 + 0.25 * fbm(co * 30 + off, 3))
        grease = clamp01(1 - (co.z - base_z) / 0.03)
        return (0.0, grease * 0.8, char, 0.0)

    mk.sphere(mb, body_c, (0.120, 0.083, 0.068), 40, 24, "Food_Skin", disp=skin, col=skin_col)
    for sgn in (-1, 1):
        # thigh bulge, drumstick toward the tail and up, bone knuckle
        mk.sphere(mb, (-0.010, sgn * 0.072, base_z + 0.040), (0.058, 0.034, 0.040), 16, 10, "Food_Skin",
                  disp=lambda d, co: co + d * 0.0018 * noise.noise(co * 60 + off), col=skin_col)
        knee = Vector((-0.020, sgn * 0.086, base_z + 0.045))
        ankle = Vector((-0.118, sgn * 0.040, base_z + 0.082))
        pts = [knee + (ankle - knee) * t + Vector((0, 0, 0.012 * math.sin(math.pi * t))) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        mk.sweep(mb, pts, [0.019, 0.024, 0.021, 0.014, 0.0092, 0.0082], 12, "Food_Skin",
                 col=lambda co, i, j: (0.0, 0.2, clamp01(0.6 + 0.08 * i), 0.0))
        tip = ankle + (ankle - knee).normalized() * 0.012
        mk.sphere(mb, tip, (0.011, 0.009, 0.009), 10, 6, "Food_Bone", col=lambda co, cc: (0.3, 0.3, 0.6, 0.0))
        mk.sweep(mb, [ankle, tip], 0.0065, 6, "Food_Bone")
        # wing tucked along the breast, tip burnt
        wing = mk.sphere(mb, (0.055, sgn * 0.080, base_z + 0.032), (0.052, 0.020, 0.028), 14, 8, "Food_Skin",
                         disp=lambda d, co: co + d * 0.0015 * noise.noise(co * 60 + off),
                         col=lambda co, cc: (0.0, 0.3, clamp01(0.6 + 4 * (co.x - 0.07)), 0.0))
    # roast potatoes and baked apples around the bird
    for k in range(7):
        a = TAU * k / 7 + 0.3
        p = Vector((0.165 * math.cos(a), 0.105 * math.sin(a), base_z))
        rad = r.uniform(0.018, 0.026)
        slot = "Food_Potato" if k % 3 else "Food_Apple"
        seedv = Vector((k * 3.1, k * 1.7, 0))
        elem = r.random()
        mk.sphere(mb, p + Vector((0, 0, rad * 0.8)), (rad * 1.25, rad, rad * 0.85), 12, 8, slot,
                  disp=lambda d, co, sv=seedv: co + d * (0.006 * noise.noise(co * 18 + sv) + 0.002 * noise.noise(co * 60 + sv)),
                  col=lambda co, cc, _e=elem: (0.0, 0.2, clamp01(0.5 + 0.5 * smoothstep(0.1, 0.5, fbm(co * 40, 2))), _e))
    mb.curvature_wear(convex=(60.0, 300.0), concave=(60.0, 300.0), noise_scale=40.0, r_gain=0.6)
    return mb, dict()


def build_pie():
    mb = MeshBuilder("gh_props_pie")
    off = mk.offset_for(mb.name)
    r = mk.rng(mb.name)
    k = PIE_DIAMETER / 0.26
    dish = [(0, 0.002), (0.095, 0.002), (0.100, 0.0), (0.104, 0.0), (0.120, 0.040), (0.1295, 0.0445),
            (0.1305, 0.0465), (0.120, 0.0465), (0.1125, 0.0425), (0.097, 0.0065), (0, 0.0065)]
    st = mb.mark()
    mk.lathe(mb, dish, 48, "Tin", col=lambda co, a, row: (0.0, 0.3, 0.6 if row >= 5 else 0.0, 0.0))
    break_a = 2.2

    def dome(rr):
        return 0.050 - 0.010 * (rr / 0.105) ** 2

    fill = [(0, dome(0)), (0.04, dome(0.04)), (0.075, dome(0.075)), (0.100, dome(0.1)), (0.112, 0.036)]
    mk.lathe(mb, fill, 40, "Food_Filling", disp=lambda co, a, row: co + Vector((0, 0, 0.0012 * noise.noise(co * 60 + off))),
             col=lambda co, a, row: (0.0, 0.3, 0.0, 0.0))
    # crimped crust ring (closed cross-section revolved), broken over one arc
    ring = [(0.112 + 0.010 * math.cos(t), 0.049 + 0.009 * math.sin(t)) for t in np.linspace(-math.pi, math.pi, 11)]

    def crust_disp(co, a, row):
        rr = math.hypot(co.x, co.y)
        crimp = math.sin(38 * a)
        new_r = rr + 0.0032 * crimp
        broken = math.exp(-(ang_diff(a, break_a) / 0.16) ** 2)
        co.z -= 0.010 * broken * (0.6 + 0.4 * noise.noise(co * 80 + off))
        co.z += 0.0022 * abs(crimp)
        new_r -= 0.004 * broken
        co.x *= new_r / rr
        co.y *= new_r / rr
        co += Vector((0, 0, 0.0008 * noise.noise(co * 90 + off)))
        return co

    def crust_col(co, a, row):
        crimp = math.sin(38 * a)
        burnt = smoothstep(0.6, 1.0, crimp) * smoothstep(-0.6, 0.6, math.cos(ang_diff(a, 3.6))) + \
            0.3 * smoothstep(0.3, 0.7, fbm(co * 50 + off, 2))
        broken = math.exp(-(ang_diff(a, break_a) / 0.2) ** 2)
        return (0.0, 0.2 * broken, clamp01(burnt), 0.0)

    mk.lathe(mb, ring, 96, "Food_Crust", disp=crust_disp, col=crust_col)
    # woven lattice, one strip snapped off short
    pitch, half_w = 0.032, 0.0113
    for axis_i in (0, 1):
        for i in range(-3, 4):
            c = i * pitch
            span = math.sqrt(max(0.0, 0.108 ** 2 - c * c))
            if span < 0.02:
                continue
            end = span if not (axis_i == 0 and i == 1) else 0.018      # the snapped strip
            pts = []
            for u in np.arange(-span, end + 1e-6, 0.008):
                weave = 0.0026 * math.cos(math.pi * u / pitch + math.pi * ((i + axis_i) % 2))
                x, y = (u, c) if axis_i == 0 else (c, u)
                rr = math.hypot(x, y)
                pts.append(Vector((x, y, dome(min(rr, 0.105)) + 0.0045 + weave)))
            perp = Vector((0, 1, 0)) if axis_i == 0 else Vector((1, 0, 0))
            mk.sweep(mb, pts, half_w, 4, "Food_Crust", aspect=0.33, normal_ref=perp,
                     col=lambda co, ii, jj: (0.0, 0.1, clamp01(0.15 + 0.4 * smoothstep(0.3, 0.8, fbm(co * 40 + off, 2))), 0.0))
    # crumbs of the broken crust on the flange and filling
    for j in range(9):
        a = break_a + r.uniform(-0.3, 0.3)
        rr = r.uniform(0.09, 0.128)
        mk.ico(mb, (rr * math.cos(a), rr * math.sin(a), 0.047 + 0.002), r.uniform(0.003, 0.006), "Food_Crust", subdiv=0,
               disp=lambda d, co: co * (0.7 + 0.5 * abs(noise.noise(d * 3 + Vector((j, 0, 0))))),
               col=lambda co, cc: (0.0, 0.2, 0.5, 0.0))
    mb.curvature_wear(convex=(80.0, 400.0), concave=(80.0, 400.0), noise_scale=50.0, r_gain=0.5)
    scaled(mb, (0, 0), k)
    return mb, dict()


def apple(mb, center, scale, rot, slot_id, bruise=False, seed=0.0):
    prof = [(0, 0.006), (0.012, 0.0022), (0.026, 0.006), (0.036, 0.018), (0.040, 0.032), (0.038, 0.046),
            (0.030, 0.058), (0.016, 0.0645), (0.006, 0.0605), (0, 0.0545)]
    st = mb.mark()

    def disp(co, a, row):
        rr = math.hypot(co.x, co.y)
        if rr > 1e-6:
            k = 1 + 0.03 * math.sin(5 * a + seed) + 0.012 * noise.noise(co * 40 + Vector((seed, 0, 0)))
            if bruise:
                k -= 0.08 * math.exp(-(ang_diff(a, 1.0) / 0.35) ** 2 - ((co.z - 0.036) / 0.012) ** 2)
            co.x *= k
            co.y *= k
        return co

    def col(co, a, row):
        b = math.exp(-(ang_diff(a, 1.0) / 0.4) ** 2 - ((co.z - 0.036) / 0.014) ** 2) if bruise else 0.0
        return (0.0, 0.0, b, slot_id)

    mk.lathe(mb, prof, 18, "Food_Apple", disp=disp, col=col)
    mk.sweep(mb, [Vector((0, 0, 0.055)), Vector((0.002, 0, 0.065)), Vector((0.005, 0.001, 0.073))], 0.0016, 4, "Food_Stem")
    mb.transform(st, Matrix.Translation(center) @ rot @ Matrix.Scale(scale, 4) @ Matrix.Translation((0, 0, -0.032)))


def build_fruit_bowl():
    mb = MeshBuilder("gh_props_fruit_bowl")
    off = mk.offset_for(mb.name)
    r = mk.rng(mb.name)
    outer = [(0, 0.002), (0.045, 0.002), (0.050, 0.0), (0.056, 0.0), (0.058, 0.006), (0.050, 0.012), (0.030, 0.025),
             (0.027, 0.040), (0.040, 0.046), (0.080, 0.060), (0.120, 0.085), (0.142, 0.105), (0.150, 0.117), (0.1525, 0.1205)]
    inner = [(0.1475, 0.1222), (0.144, 0.118), (0.135, 0.102), (0.110, 0.082), (0.070, 0.0595), (0.030, 0.0505), (0, 0.0495)]
    mk.lathe(mb, outer + inner, 64, "Silver", col=lambda co, a, row: (0.0, 0.5 * smoothstep(0.1, 0.5, fbm(co * 25 + off, 3)), 0.0, 0.0))
    mb.curvature_wear(convex=(100.0, 500.0), concave=(60.0, 300.0))

    def zin(rr):
        pts = list(reversed(inner))
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
            if r0 <= rr <= r1:
                return lerp(z0, z1, (rr - r0) / (r1 - r0))
        return pts[-1][1]

    I = Matrix.Identity(4)
    # bottom ring: apples and oranges; one bruised apple
    ring = [("apple", 0.0), ("orange", 1.26), ("apple", 2.51), ("apple", 3.77), ("orange", 5.03)]
    for k, (kind, a) in enumerate(ring):
        rr = 0.072
        p = Vector((rr * math.cos(a), rr * math.sin(a), zin(rr) + 0.032))
        if kind == "apple":
            apple(mb, p, r.uniform(0.95, 1.08), Matrix.Rotation(r.uniform(-0.4, 0.4), 4, "X") @ Matrix.Rotation(r.uniform(0, TAU), 4, "Z"),
                  r.random(), bruise=(k == 2), seed=k * 1.7)
        else:
            orange(mb, p, 0.036, k)
    orange(mb, Vector((0.0, 0.0, zin(0.0) + 0.04)), 0.037, 9)
    # top layer: pear on its side, walnuts in the gaps
    pear(mb, Vector((0.03, -0.035, zin(0.04) + 0.088)), Matrix.Rotation(1.35, 4, "Y") @ Matrix.Rotation(0.5, 4, "Z"))
    apple(mb, Vector((-0.045, 0.025, zin(0.05) + 0.078)), 0.95, Matrix.Rotation(0.5, 4, "X"), r.random(), seed=11)
    for k, (x, y, z) in enumerate(((0.05, 0.05, 0.090), (-0.02, -0.065, 0.088), (0.09, -0.01, 0.083), (-0.085, -0.03, 0.075))):
        walnut(mb, Vector((x, y, zin(math.hypot(x, y)) + z - 0.0)), 0.016, k)
    # grapes over the rim
    grapes(mb, Vector((-0.105, 0.075, 0.13)), r)
    # on the table: a cracked walnut (two halves + kernel) and empty shells
    half_shell(mb, Vector((0.205, -0.03, 0)), 0.0, kernel=True)
    half_shell(mb, Vector((0.235, 0.005, 0)), 2.3, kernel=False, upside_down=True)
    half_shell(mb, Vector((0.19, 0.04, 0)), 4.1, kernel=False)
    return mb, dict()


def orange(mb, center, rad, seed):
    off = Vector((seed * 7.0, 3.0, 1.0))

    def disp(d, co):
        co.z *= 0.94
        co += d * (0.0005 * noise.noise(co * 420 + off) + 0.0006 * noise.noise(co * 30 + off))
        if d.z > 0.96:
            co -= d * 0.003 * (d.z - 0.96) / 0.04
        return co

    mk.sphere(mb, center, rad, 22, 14, "Food_Orange", disp=disp,
              col=lambda co, cc: (0.0, 0.0, 0.2 * smoothstep(0.3, 0.8, noise.noise(co * 40 + off)), seed / 10.0))


def pear(mb, center, rot):
    prof = [(0, 0.004), (0.018, 0.002), (0.032, 0.014), (0.036, 0.030), (0.032, 0.046), (0.022, 0.060),
            (0.017, 0.075), (0.014, 0.088), (0.008, 0.096), (0, 0.097)]
    st = mb.mark()
    mk.lathe(mb, prof, 16, "Food_Pear", disp=lambda co, a, row: co + Vector((0.001 * math.sin(3 * a), 0, 0)),
             col=lambda co, a, row: (0.0, 0.0, 0.3 * smoothstep(0.4, 0.9, noise.noise(co * 30)), 0.4))
    mk.sweep(mb, [Vector((0, 0, 0.095)), Vector((0.003, 0, 0.108)), Vector((0.008, 0, 0.116))], 0.0017, 4, "Food_Stem")
    mb.transform(st, Matrix.Translation(center) @ rot @ Matrix.Translation((0, 0, -0.04)))


def walnut(mb, center, rad, seed):
    off = Vector((seed * 5.0, 1.0, 2.0))

    def disp(d, co):
        wr = abs(noise.noise(co * 260 + off))
        co += d * (-0.0016 * wr + 0.0012 * math.exp(-(d.y / 0.12) ** 2))      # wrinkles + seam ridge
        co.z *= 0.92
        return co

    mk.sphere(mb, center, rad, 14, 10, "Food_Nut", disp=disp, col=lambda co, cc: (0.0, 0.5, 0.0, seed / 7.0))


def half_shell(mb, base, yaw, kernel=True, upside_down=False):
    prof = [(0, 0.0), (0.009, 0.002), (0.015, 0.008), (0.0162, 0.0145), (0.0148, 0.0152), (0.0128, 0.0085), (0.0, 0.0035)]
    st = mb.mark()
    mk.lathe(mb, prof, 14, "Food_Nut", disp=lambda co, a, row: co + Vector((0, 0, 0.0012 * abs(noise.noise(co * 300)) * (1 if row < 4 else 0))),
             col=lambda co, a, row: (0.3 if row in (3, 4) else 0.0, 0.5, 0.0, 0.5))
    if kernel:
        mk.ico(mb, (0, 0, 0.0085), 0.0085, "Food_Kernel", subdiv=1,
               disp=lambda d, co: Vector((co.x, co.y, co.z * 0.6)) * (0.85 + 0.25 * abs(noise.noise(d * 6))),
               col=lambda co, cc: (0.0, 0.3, 0.0, 0.5))
    m = Matrix.Translation(base) @ Matrix.Rotation(yaw, 4, "Z")
    if upside_down:
        m = m @ Matrix.Translation((0, 0, 0.0152)) @ Matrix.Rotation(math.pi, 4, "X")
    mb.transform(st, m)


def grapes(mb, top, r):
    stem = [top + Vector((0.01, -0.01, 0.02)), top, top + Vector((-0.015, 0.012, -0.03)), top + Vector((-0.03, 0.02, -0.08))]
    mk.sweep(mb, mk.catmull(stem, 4), 0.0018, 5, "Food_Stem")
    axis = (stem[-1] - stem[1]).normalized()
    for k in range(30):
        t = k / 29
        ring_r = 0.024 * (1 - t) ** 0.6 + 0.004
        a = k * 2.4
        side = axis.orthogonal().normalized()
        other = axis.cross(side)
        p = stem[1] + axis * (0.008 + 0.085 * t) + (side * math.cos(a) + other * math.sin(a)) * ring_r
        dull, elem = (0.25 if r.random() < 0.15 else 0.0), r.random()
        mk.ico(mb, p, r.uniform(0.0085, 0.0105), "Food_Grape", subdiv=1,
               matrix=Matrix.Diagonal((1, 1, 1.12, 1)), col=lambda co, cc, _d=dull, _e=elem: (0.0, 0.0, _d, _e))


def build_bread():
    mb = MeshBuilder("gh_props_bread")
    off = mk.offset_for(mb.name)
    L, W = 0.140, 0.065
    slashes = [(-0.075 + 0.05 * k, 0.6) for k in range(4)]

    def slash_info(x, y):
        best, side = 9.0, 0.0
        for cx, ang in slashes:
            dx, dy = x - cx, y
            u = dx * math.cos(ang) + dy * math.sin(ang)
            v = -dx * math.sin(ang) + dy * math.cos(ang)
            if abs(u) < 0.042:
                if abs(v) < abs(best):
                    best, side = v, u
        return best

    def disp(d, co):
        co.y *= 1 - 0.12 * d.x ** 4
        co.z = d.z * 0.012 if d.z < 0 else d.z ** 0.75 * 0.088
        v = slash_info(co.x, co.y)
        if d.z > 0.35:
            w = 0.0075
            if abs(v) < w:
                co.z -= 0.009 * (1 - (v / w) ** 2)
            elif 0 < v < 2.4 * w:
                co.z += 0.0035 * math.sin(math.pi * (v - w) / (1.4 * w))   # the raised "ear"
        co += d * (0.0012 * noise.noise(co * 70 + off) + 0.0006 * noise.noise(co * 200 + off))
        return co

    def col(co, cc):
        v = slash_info(co.x, co.y)
        in_cut = abs(v) < 0.007 and co.z > 0.05
        flour = smoothstep(0.2, 0.6, fbm(co * 30 + off, 3)) * smoothstep(0.04, 0.08, co.z)
        brown = 0.35 if in_cut else clamp01(0.55 + 0.6 * (co.z / 0.09) + 0.2 * fbm(co * 40, 2))
        return (flour * (0.0 if in_cut else 1.0), 0.6 if in_cut else 0.0, brown, 0.0)

    st = mk.sphere(mb, (0, 0, 0), (L, W, 1.0), 110, 40, "Food_Bread", disp=disp, col=col)
    remat(mb, st, lambda c, f: "Food_Crumb" if abs(slash_info(c.x, c.y)) < 0.0055 and c.z > 0.055 else None)
    scaled(mb, st, BREAD_LENGTH / 0.28)
    return mb, dict()


def build_candlestick():
    mb = MeshBuilder("gh_props_candlestick")
    off = mk.offset_for(mb.name)
    sr = CANDLESTICK_SOCKET_R
    prof = [(0, 0.003), (0.060, 0.003), (0.064, 0.0), (0.068, 0.0), (0.070, 0.004), (0.068, 0.010), (0.058, 0.014),
            (0.056, 0.020), (0.045, 0.026), (0.030, 0.032), (0.018, 0.042), (0.013, 0.060), (0.012, 0.085), (0.020, 0.095),
            (0.0205, 0.099), (0.020, 0.103), (0.012, 0.112), (0.011, 0.140), (0.016, 0.150), (0.011, 0.160), (0.011, 0.178),
            (0.018, 0.184), (0.045, 0.190), (0.048, 0.194), (0.047, 0.197), (0.040, 0.196), (0.028, 0.195),
            (sr + 0.0035, 0.198), (sr + 0.0032, 0.222), (sr + 0.0040, 0.225), (sr, 0.225), (sr, 0.205), (0, 0.205)]

    def col(co, a, row):
        soot = 0.7 if row >= len(prof) - 4 else 0.0
        splash = 0.8 * smoothstep(0.55, 0.75, noise.noise(co * 60 + off)) if row in (5, 6, 7, 22, 23, 26) else 0.0
        rub = 0.8 if row in (13, 14, 15, 18, 3, 4) else 0.0
        return (rub, soot, splash, 0.0)

    mk.lathe(mb, prof, 40, "Brass", col=col)
    mb.curvature_wear(convex=(150.0, 700.0), concave=(120.0, 600.0), noise_scale=80.0)
    # wax pooled on the drip pan + runs over its lip and down the socket
    pool = [(0.0275, 0.1950), (0.031, 0.1985), (0.037, 0.1990), (0.0415, 0.1966), (0.0425, 0.1955)]
    mk.lathe(mb, pool, 32, "Wax", disp=lambda co, a, row: co + Vector((0, 0, -0.0035 * max(0.0, -noise.noise(Vector((math.cos(a), math.sin(a), 0)) * 2 + off)) * (row in (1, 2, 3)))),
             col=lambda co, a, row: (0.0, 0.0, 1.0, 0.0))
    for a, length in ((0.7, 0.018), (2.9, 0.010)):
        pts = [Vector((0.046 * math.cos(a), 0.046 * math.sin(a), 0.1975)), Vector((0.0485 * math.cos(a), 0.0485 * math.sin(a), 0.194)),
               Vector((0.0475 * math.cos(a), 0.0475 * math.sin(a), 0.194 - length))]
        mk.sweep(mb, pts, [0.0035, 0.003, 0.004], 6, "Wax", cap_start=False, aspect=0.6,
                 normal_ref=Vector((-math.sin(a), math.cos(a), 0)), col=lambda co, i, j: (0.0, 0.0, 1.0, 0.0))
    a = 4.4
    pts = [Vector(((sr + 0.004) * math.cos(a), (sr + 0.004) * math.sin(a), 0.2255)),
           Vector(((sr + 0.0045) * math.cos(a + 0.05), (sr + 0.0045) * math.sin(a + 0.05), 0.212)),
           Vector(((sr + 0.0042) * math.cos(a), (sr + 0.0042) * math.sin(a), 0.2005))]
    mk.sweep(mb, pts, [0.003, 0.0028, 0.0038], 6, "Wax", cap_start=False, aspect=0.5,
             normal_ref=Vector((-math.sin(a), math.cos(a), 0)), col=lambda co, i, j: (0.0, 0.0, 1.0, 0.0))
    scaled(mb, (0, 0), CANDLESTICK_HEIGHT / 0.225)
    return mb, dict(candle_seat_z=round(0.205 * CANDLESTICK_HEIGHT / 0.225, 4))


def build_tureen():
    mb = MeshBuilder("gh_props_tureen")
    off = mk.offset_for(mb.name)
    body = [(0, 0.004), (0.070, 0.004), (0.073, 0.0), (0.078, 0.0), (0.080, 0.006), (0.072, 0.016), (0.075, 0.022),
            (0.095, 0.032), (0.115, 0.050), (0.124, 0.075), (0.122, 0.100), (0.115, 0.115), (0.119, 0.1195),
            (0.1195, 0.1235), (0.1135, 0.1245), (0.111, 0.118), (0.111, 0.105), (0.097, 0.062), (0, 0.040)]
    drip_a = 1.2

    def body_col(co, a, row):
        tarnish = 0.6 * smoothstep(0.1, 0.5, fbm(co * 20 + off, 3))
        drip = math.exp(-(ang_diff(a, drip_a) / 0.05) ** 2) * smoothstep(0.06, 0.1, co.z) * (row <= 13)
        return (0.0, tarnish, drip, 0.0)

    mk.lathe(mb, body, 56, "Silver", col=body_col)
    lid = [(0, 0.168), (0.06, 0.158), (0.105, 0.130), (0.112, 0.1248), (0.1195, 0.1245), (0.1205, 0.128),
           (0.110, 0.142), (0.090, 0.162), (0.060, 0.176), (0.030, 0.183), (0.014, 0.186), (0.009, 0.192),
           (0.016, 0.200), (0.020, 0.210), (0.016, 0.222), (0.006, 0.228), (0, 0.229)]
    mk.lathe(mb, lid, 56, "Silver", col=lambda co, a, row: (0.7 if row >= 12 else 0.0, 0.4 * smoothstep(0.1, 0.5, fbm(co * 20 + off, 3)), 0.0, 0.0))
    for sgn in (1, -1):
        loop = [Vector((sgn * 0.118, 0, 0.104)), Vector((sgn * 0.150, 0, 0.112)), Vector((sgn * 0.168, 0, 0.096)),
                Vector((sgn * 0.158, 0, 0.078)), Vector((sgn * 0.121, 0, 0.074))]
        mk.sweep(mb, mk.catmull(loop, 6), 0.0058, 8, "Silver", col=lambda co, i, j: (0.6, 0.0, 0.0, 0.0))
    mb.curvature_wear(convex=(80.0, 400.0), concave=(80.0, 400.0))
    scaled(mb, (0, 0), TUREEN_DIAMETER / 0.30 * 1.0)
    return mb, dict()


def blade_outline(length, width, n=10):
    pts = [(0.0, -width * 0.5)]
    for i in range(1, n + 1):
        t = i / n
        pts.append((length * t, -width * 0.5 + width * 0.85 * t ** 2.4))      # cutting edge rises to the tip
    pts.append((length, width * 0.38))
    for i in range(n, -1, -1):
        t = i / n
        pts.append((length * t * 0.98, width * 0.5 - width * 0.15 * t ** 3))   # spine
    return pts


def build_knife():
    mb = MeshBuilder("gh_props_knife")
    off = mk.offset_for(mb.name)
    k = KNIFE_LENGTH / 0.23
    st = mk.extrude_outline(mb, blade_outline(0.125, 0.022), 0.0022, "Steel", bevel_center=0.0006,
                            col=lambda co, cc: (0.6 * smoothstep(0.3, 0.8, noise.noise(co * 200 + off)), 0.3, 0.0, 0.0))
    mb.transform(st, Matrix.Translation((0.012, 0, 0.0045)) @ Matrix.Rotation(0.05, 4, "Y"))
    handle = mb.mark()
    mk.lathe(mb, [(0, 0), (0.0075, 0), (0.0085, 0.006), (0.0075, 0.012), (0, 0.012)], 12, "Steel",
             col=lambda co, a, row: (0.6, 0.3, 0.0, 0.0))                             # bolster
    hp = [(0, 0.012), (0.0085, 0.012), (0.0095, 0.04), (0.0098, 0.08), (0.0088, 0.105), (0, 0.107)]
    mk.lathe(mb, hp, 12, "Wood", col=lambda co, a, row: (0.5 if row in (1, 4) else 0.0, 0.3 * smoothstep(0.2, 0.6, fbm(co * 40 + off, 2)), 0.0, 0.0))
    for z in (0.035, 0.08):   # iron rivets through the handle
        mk.sphere(mb, (0.0, 0.0098, z), 0.0022, 6, 4, "Steel")
    mb.transform(handle, Matrix.Translation((0.012, 0, 0.0095)) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Diagonal((1, 0.75, 1, 1)))
    scaled(mb, (0, 0), k)
    return mb, dict()


def build_fork():
    mb = MeshBuilder("gh_props_fork")
    off = mk.offset_for(mb.name)
    handle = [(-0.112, 0.0)] + [(-0.108, 0.010), (-0.06, 0.007), (0.0, 0.004), (0.0, -0.004), (-0.06, -0.007), (-0.108, -0.010)]
    mk.extrude_outline(mb, list(reversed(handle)), 0.0028, "Silver", bevel_center=0.0006)
    head = [(0.0, -0.004), (0.018, -0.011), (0.025, -0.012), (0.025, 0.012), (0.018, 0.011), (0.0, 0.004)]
    mk.extrude_outline(mb, head, 0.0024, "Silver")
    for t in range(4):
        y = -0.009 + t * 0.006
        mk.sweep(mb, [Vector((0.024, y, 0.0012)), Vector((0.05, y, 0.0016)), Vector((0.068, y, 0.0035))],
                 [0.0016, 0.0013, 0.0007], 4, "Silver")
    # gentle lengthwise arch: handle end and tines lift off the table
    for i in range(len(mb.verts)):
        v = mb.verts[i]
        v.z += 9.0 * max(0.0, -v.x - 0.05) ** 2 + 6.0 * max(0.0, v.x - 0.02) ** 2
    mb.paint((0, 0), lambda co, c: (0.6 * smoothstep(0.4, 0.8, noise.noise(co * 150 + off)), 0.3, 0.0, 0.0))
    mb.curvature_wear(convex=(300.0, 1500.0), concave=(300.0, 1500.0), noise_scale=120.0)
    scaled(mb, (0, 0), FORK_LENGTH / 0.18)
    return mb, dict()


def build_spoon():
    mb = MeshBuilder("gh_props_spoon")
    off = mk.offset_for(mb.name)

    def bowl(d, co):
        if d.z > 0:
            co.z = -d.z * 0.0085 * 0.82 + 0.0012
        return co

    st = mk.sphere(mb, (0.0, 0, 0.0088), (0.032, 0.021, 0.0088), 20, 12, "Silver", disp=bowl)
    handle = [(-0.03, -0.0035), (-0.075, -0.004), (-0.135, -0.0075), (-0.142, 0.0), (-0.135, 0.0075), (-0.075, 0.004), (-0.03, 0.0035)]
    hs = mk.extrude_outline(mb, list(reversed(handle)), 0.0026, "Silver", bevel_center=0.0005)
    for i in range(hs[0], len(mb.verts)):
        v = mb.verts[i]
        v.z += 0.0095 + 1.2 * max(0.0, -v.x - 0.03) ** 1.6 * 0.4
    mb.paint((0, 0), lambda co, c: (0.6 * smoothstep(0.4, 0.8, noise.noise(co * 150 + off)), 0.3, 0.0, 0.0))
    mb.curvature_wear(convex=(300.0, 1500.0), concave=(300.0, 1500.0), noise_scale=120.0)
    scaled(mb, (0, 0), SPOON_LENGTH / 0.174)
    return mb, dict()


# =========================================================================== hall props
def build_brazier():
    mb = MeshBuilder("gh_props_brazier")
    off = mk.offset_for(mb.name)
    r = mk.rng(mb.name)
    zb = 0.62
    bowl = [(0, zb), (0.10, zb + 0.005), (0.20, zb + 0.03), (0.27, zb + 0.08), (0.30, zb + 0.14), (0.31, zb + 0.18),
            (0.318, zb + 0.19), (0.322, zb + 0.198), (0.318, zb + 0.206), (0.308, zb + 0.202), (0.302, zb + 0.18),
            (0.293, zb + 0.14), (0.262, zb + 0.085), (0.19, zb + 0.04), (0.10, zb + 0.016), (0, zb + 0.012)]
    n_outer = 10

    def disp(co, a, row):
        rr = math.hypot(co.x, co.y)
        if rr > 1e-6:
            k = 1 + 0.006 * noise.noise(co * 9 + off) / max(rr, 0.1)
            co.x *= k
            co.y *= k
        return co

    def col(co, a, row):
        inside = row > n_outer - 2
        soot = 1.0 if inside else smoothstep(zb + 0.08, zb + 0.2, co.z) * 0.7
        rust = 0.7 * smoothstep(0.2, 0.6, fbm(co * 12 + off, 3)) * (0.3 if inside else 1.0)
        return (0.0, rust, soot, 0.0)

    mk.lathe(mb, bowl, 48, "Iron", disp=disp, col=col)
    for k in range(28):     # rivets on the band under the lip
        a = TAU * k / 28
        p = Vector((0.312 * math.cos(a), 0.312 * math.sin(a), zb + 0.165))
        mk.sphere(mb, p, 0.0065, 6, 4, "Iron", col=lambda co, cc: (0.6, 0.9, 0.2, 0.0))
    for k in range(3):
        a = math.pi / 2 + TAU * k / 3
        radial = Vector((math.cos(a), math.sin(a), 0))
        ctrl = [(0.27, zb + 0.10), (0.36, zb - 0.02), (0.395, 0.32), (0.37, 0.07), (0.405, 0.02), (0.445, 0.035),
                (0.455, 0.07), (0.428, 0.083), (0.418, 0.062)]
        pts = [radial * rr + Vector((0, 0, z)) for rr, z in ctrl]
        mk.sweep(mb, mk.catmull(pts, 6), 0.016, 4, "Iron", normal_ref=Vector((0, 0, 1)),
                 col=lambda co, i, j: (0.6 if j % 2 else 0.2, 0.6 * smoothstep(0.2, 0.6, fbm(co * 15 + off, 2)), 0.0, 0.0))
    ring = [(0.388 + 0.011 * math.cos(t), 0.30 + 0.011 * math.sin(t)) for t in np.linspace(-math.pi, math.pi, 7)]
    mk.lathe(mb, ring, 48, "Iron", col=lambda co, a, row: (0.4, 0.5, 0.0, 0.0))
    mb.curvature_wear(convex=(30.0, 150.0), concave=(30.0, 150.0), noise_scale=20.0)
    # fire bed: ash mound, crossed split logs, glowing coals
    ash = [(0, zb + 0.07), (0.10, zb + 0.068), (0.20, zb + 0.06), (0.262, zb + 0.083)]
    mk.lathe(mb, ash, 32, "Ash", disp=lambda co, a, row: co + Vector((0, 0, 0.006 * noise.noise(co * 14 + off))),
             col=lambda co, a, row: (0.0, 1.0, 0.3 * smoothstep(0.3, 0.7, noise.noise(co * 10 + off)), 0.0))
    for k, (yaw, z, tilt) in enumerate(((0.3, 0.035, 0.06), (1.9, 0.07, -0.05), (1.1, 0.105, 0.1), (2.6, 0.12, -0.08))):
        d = Vector((math.cos(yaw), math.sin(yaw), tilt)).normalized()
        c = Vector((r.uniform(-0.03, 0.03), r.uniform(-0.03, 0.03), zb + 0.07 + z))
        pts = [c - d * 0.2, c - d * 0.07, c + d * 0.07, c + d * 0.2]
        elem = r.random()
        mk.sweep(mb, pts, [0.036, 0.042, 0.04, 0.033], 7, "Wood", roll=k,
                 col=lambda co, i, j, _e=elem: (0.0, 0.3, clamp01(0.78 + 0.3 * (i in (0, 3)) + 0.25 * noise.noise(co * 20)), _e))
    for k in range(46):
        a = r.uniform(0, TAU)
        rr = 0.22 * math.sqrt(r.random())
        p = Vector((rr * math.cos(a), rr * math.sin(a), zb + 0.07 + 0.012 + 0.025 * (1 - rr / 0.22)))
        heat, elem = clamp01(1.0 - rr / 0.25 + r.uniform(-0.3, 0.3)), r.random()
        mk.ico(mb, p, r.uniform(0.016, 0.034), "Ember", subdiv=1,
               disp=lambda d, co, _k=k: Vector((co.x, co.y, co.z * 0.7)) * (0.75 + 0.45 * abs(noise.noise(d * 2.5 + Vector((_k, 0, 0))))),
               col=lambda co, cc, _h=heat, _e=elem: (0.0, clamp01(1 - _h) * 0.8, _h, _e))
    return mb, dict()


def holly_leaf(mb, base, direction, normal, length, col):
    """Spiny holly leaf: midrib ridge + wavy spined margin, single sided (two-sided material)."""
    direction = direction.normalized()
    normal = (normal - direction * normal.dot(direction)).normalized()
    side = direction.cross(normal)
    n = 7
    mid, left, right = [], [], []
    for i in range(n + 1):
        t = i / n
        w = length * 0.24 * math.sin(math.pi * min(1.0, t * 1.05)) ** 0.8
        spine = 1.0 if i in (2, 4, 6) else 0.0
        p = base + direction * (length * t)
        mid.append(mb.vert(p + normal * 0.0035 * math.sin(math.pi * t), col))
        for sgn, lst in ((1, left), (-1, right)):
            wave = normal * (0.004 * spine * (1 if sgn > 0 else -1))
            q = p + side * sgn * (w * (1.25 if spine else 0.9)) + wave - normal * 0.002
            lst.append(mb.vert(q, col))
    for i in range(n):
        mb.face((mid[i], mid[i + 1], left[i + 1], left[i]), "Leaves")
        mb.face((mid[i], right[i], right[i + 1], mid[i + 1]), "Leaves")
    mk.sweep(mb, [base - direction * 0.012, base], 0.0015, 3, "Leaves", cap_start=False)


def foliage_rope(mb, path_pts, thickness, density, r, wall_back_y=0.0, dry_rate=0.12):
    """Fir sprig cards wound along a path (wreath, swag). Cards swirl one way like a real wreath."""
    total = sum((b - a).length for a, b in zip(path_pts, path_pts[1:]))
    count = int(total * density)
    cum = [0.0]
    for a, b in zip(path_pts, path_pts[1:]):
        cum.append(cum[-1] + (b - a).length)
    for k in range(count):
        s_ = r.uniform(0, total)
        i = max(0, min(len(path_pts) - 2, next(j for j in range(len(cum) - 1) if cum[j + 1] >= s_)))
        f = (s_ - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
        p = path_pts[i].lerp(path_pts[i + 1], f)
        tang = (path_pts[i + 1] - path_pts[i]).normalized()
        front = Vector((0, -1, 0))
        out = tang.cross(front).normalized()
        psi = r.uniform(-1.9, 1.9)                         # around the rope, front-weighted
        nrm = (out * math.sin(psi) + front * math.cos(psi)).normalized()
        base = p + nrm * thickness * r.uniform(0.15, 0.45)
        if base.y > wall_back_y - 0.01:
            base.y = wall_back_y - 0.01
        d = (tang * 0.8 + nrm * 0.55 + Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(-.2, .2)))).normalized()
        side = d.cross(nrm).normalized()
        interior = clamp01(1 - abs(psi) / 1.9) * 0.0 + clamp01((abs(psi) - 1.2) / 0.7)
        dry = r.uniform(0.5, 1.0) if r.random() < dry_rate else 0.0
        mk.card(mb, base, d, side, thickness * r.uniform(1.2, 1.7), thickness * r.uniform(0.7, 0.9), "Needles",
                bend=0.15, segments=2, col=(r.uniform(0.3, 1.0), interior, dry, r.random()), normal_hint=nrm, taper=0.6)


def berry_cluster(mb, center, outward, r, count):
    for k in range(count):
        off = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * 0.009
        dull = r.uniform(0.5, 1.0) if r.random() < 0.12 else 0.0
        mk.ico(mb, center + off + outward * 0.006, r.uniform(0.0065, 0.0085), "Berries", subdiv=1,
               col=(lambda co, cc, _d=dull, _a=r.random(): (0.0, 0.0, _d, _a)))


def ribbon_bow(mb, center, size, r):
    """Faded velvet bow: two loops + two V-cut tails hanging down. Front faces -Y."""
    def strip(pts, width):
        mk.sweep(mb, mk.catmull(pts, 5), width, 4, "Ribbon", aspect=0.08, normal_ref=Vector((0, -1, 0)),
                 col=lambda co, i, j: (0.0, clamp01(0.5 * smoothstep(0.2, 0.7, noise.noise(co * 25))), 0.0, 0.0))
    w = size * 0.10
    for sgn in (-1, 1):
        loop = [center, center + Vector((sgn * size * 0.25, -0.02, size * 0.18)), center + Vector((sgn * size * 0.48, -0.03, size * 0.12)),
                center + Vector((sgn * size * 0.45, -0.03, -size * 0.05)), center + Vector((sgn * size * 0.2, -0.02, -size * 0.04)), center]
        strip(loop, w)
        tail = [center, center + Vector((sgn * size * 0.12, -0.03, -size * 0.3)), center + Vector((sgn * size * 0.2, -0.025, -size * 0.65)),
                center + Vector((sgn * size * 0.28, -0.02, -size * 1.0))]
        strip(tail, w * 0.9)
    mk.sphere(mb, center + Vector((0, -0.012, 0)), (w * 0.9, w * 0.5, w * 0.9), 10, 6, "Ribbon")


def build_wreath():
    mb = MeshBuilder("gh_props_wreath")
    r = mk.rng(mb.name)
    k = WREATH_DIAMETER / 1.6
    Rw, tube = 0.62, 0.16
    zc = Rw + tube
    ring = [Vector((Rw * math.cos(t), -tube * 0.55, zc + Rw * math.sin(t))) for t in np.linspace(0, TAU, 97)]
    ring = [Vector((p.x, p.y, p.z)) for p in ring]
    # path tangents should run in the XZ plane; foliage_rope uses -Y as "front"
    foliage_rope(mb, ring, tube, density=520, r=r, wall_back_y=0.0)
    # holly + berries clusters
    for c in range(34):
        t = TAU * c / 34 + r.uniform(-0.05, 0.05)
        psi = r.uniform(-0.9, 0.9)
        radial = Vector((math.cos(t), 0, math.sin(t)))
        nrm = (radial * math.sin(psi) + Vector((0, -1, 0)) * math.cos(psi)).normalized()
        centre = Vector((Rw * math.cos(t), -tube * 0.55, zc + Rw * math.sin(t))) + nrm * tube * 0.75
        for j in range(3):
            ang = TAU * j / 3 + r.uniform(-0.3, 0.3)
            tang = Vector((-math.sin(t), 0, math.cos(t)))
            d = (tang * math.cos(ang) + radial * math.sin(ang) * 0.7 + nrm * 0.25).normalized()
            brown = r.uniform(0.3, 0.9) if r.random() < 0.15 else 0.0
            holly_leaf(mb, centre + d * 0.01, d, nrm, r.uniform(0.065, 0.085), (0.0, 0.0, brown, r.random()))
        berry_cluster(mb, centre, nrm, r, r.randint(3, 6))
    ribbon_bow(mb, Vector((0, -tube * 0.55 - tube * 0.9, zc - Rw - 0.02)), 0.36, r)
    scaled(mb, (0, 0), k)
    return mb, dict()


def build_swag():
    mb = MeshBuilder("gh_props_swag")
    r = mk.rng(mb.name)
    half = SWAG_SPAN / 2
    tube = 0.11
    rope = [Vector((x, -tube * 0.6, -SWAG_SAG * (1 - (x / half) ** 2))) for x in np.linspace(-half, half, 61)]
    foliage_rope(mb, rope, tube, density=430, r=r)
    for sgn in (-1, 1):
        tail = [Vector((sgn * half, -tube * 0.6, 0.0)) + Vector((sgn * 0.03 * t, 0, -SWAG_TAIL * t)) for t in np.linspace(0, 1, 13)]
        foliage_rope(mb, tail, tube * 0.8, density=380, r=r)
        ribbon_bow(mb, Vector((sgn * half, -tube * 1.6, -0.02)), 0.24, r)
    for c in range(9):
        x = -half + SWAG_SPAN * (c + 0.5) / 9
        p = Vector((x, -tube * 1.3, -SWAG_SAG * (1 - (x / half) ** 2)))
        for j in range(3):
            ang = TAU * j / 3 + r.uniform(-0.3, 0.3)
            d = Vector((math.cos(ang), -0.2, math.sin(ang))).normalized()
            holly_leaf(mb, p, d, Vector((0, -1, 0)), r.uniform(0.06, 0.08),
                       (0.0, 0.0, r.uniform(0.3, 0.9) if r.random() < 0.15 else 0.0, r.random()))
        berry_cluster(mb, p, Vector((0, -1, 0)), r, r.randint(3, 5))
    return mb, dict()


def build_fallen_needles():
    mb = MeshBuilder("gh_props_fallen_needles")
    r = mk.rng(mb.name)
    W, D = FALLEN_NEEDLES_PATCH
    for k in range(700):
        x = r.gauss(0, W * 0.25)
        y = r.gauss(0, D * 0.22)
        if abs(x) > W / 2 or abs(y) > D / 2:
            continue
        a = r.uniform(0, TAU)
        d = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-d.y, d.x, 0))
        L = r.uniform(0.018, 0.03)
        p = Vector((x, y, 0.0006))
        bend = r.uniform(-0.002, 0.002)
        brown = r.uniform(0.5, 1.0)
        c = (0.0, 0.0, brown, r.random())
        v = [mb.vert(p - side * 0.0007, c), mb.vert(p + side * 0.0007, c),
             mb.vert(p + d * L + side * 0.0004 + Vector((0, 0, bend)), c), mb.vert(p + d * L - side * 0.0004 + Vector((0, 0, bend)), c)]
        mb.face(v, "Needles_Fallen")
    return mb, dict()


# =========================================================================== heightfield props (crest, banner)
def decimated_object(mb, name, target_tris):
    obj = mb.to_object(name)
    tris = mb.tri_count()
    if tris > target_tris:
        mod = obj.modifiers.new("decimate", "DECIMATE")
        mod.ratio = target_tris / tris
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = obj
        with bpy.context.temp_override(object=obj, active_object=obj):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def resample_fields(obj, fields, x0, z0, step, slot_fn):
    """After decimation, rebuild UVs, colours and slots from the dense numpy fields."""
    mesh = obj.data
    n = len(mesh.vertices)
    co = np.zeros(n * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    nz, nx = next(iter(fields.values())).shape
    ix = np.clip(np.round((co[:, 0] - x0) / step).astype(int), 0, nx - 1)
    iz = np.clip(np.round((co[:, 2] - z0) / step).astype(int), 0, nz - 1)
    cols = np.zeros((n, 4))
    for c, key in enumerate(("R", "G", "B", "A")):
        if key in fields:
            cols[:, c] = fields[key][iz, ix]
    for name in [a.name for a in mesh.color_attributes]:
        mesh.color_attributes.remove(mesh.color_attributes[name])
    attr = mesh.color_attributes.new(mk.WEAR_ATTR, "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", cols.ravel())
    mesh.color_attributes.active_color = attr
    mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index
    # slots by face centre
    names = [m.name for m in mesh.materials]
    mats = []
    for poly in mesh.polygons:
        c = poly.center
        jx = int(np.clip(round((c.x - x0) / step), 0, nx - 1))
        jz = int(np.clip(round((c.z - z0) / step), 0, nz - 1))
        slot = slot_fn(jx, jz, c)
        if slot not in names:
            mesh.materials.append(mk.get_material(slot))
            names.append(slot)
        mats.append(names.index(slot))
    mesh.polygons.foreach_set("material_index", mats)
    # world-scaled planar UV (XZ), 1 UV = 1 m
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    loop_v = np.zeros(len(mesh.loops), dtype=np.int64)
    mesh.loops.foreach_get("vertex_index", loop_v)
    uvs = np.stack([co[loop_v, 0], co[loop_v, 2]], axis=1)
    uv.data.foreach_set("uv", uvs.ravel())
    mesh.update()


def curvature_grid(h, step):
    lap = (np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1) - 4 * h) / (step * step)
    return lap


def blur(a, passes=2):
    for _ in range(passes):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a


def build_crest():
    """Carved limestone panel: moulded frame, heater shield, lion rampant and star (gilded mane,
    star and bordure). Back plane y = 0, relief toward -Y, base at z = 0."""
    name = "gh_props_crest"
    W, Hc = CREST_WIDTH, CREST_HEIGHT
    step = 0.0042
    xs = np.arange(-W / 2, W / 2 + 1e-9, step)
    zs = np.arange(0.0, Hc + 1e-9, step)
    X, Z = np.meshgrid(xs, zs)
    T0 = 0.10
    edge = np.minimum(np.minimum(X + W / 2, W / 2 - X), np.minimum(Z, Hc - Z))
    frame = T0 + 0.055 * (smooth_np(0.0, 0.028, edge)) + 0.008 * np.exp(-((edge - 0.058) / 0.006) ** 2)
    frame = np.where(edge < 0.075, frame, T0 + 0.055 - 0.045 * smooth_np(0.075, 0.095, edge))
    height = np.where(edge < 0.095, frame, T0 + 0.01)
    # shield: 1.2 shield units -> shield_h metres, centred, sitting 0.14 m above the frame bottom
    shield_h = Hc - 0.38
    k = shield_h / heraldry.SHIELD_H
    sx, sy = X / k, (Z - 0.17) / k
    arms = heraldry.arms(sx, sy)
    relief = arms["height"] * k * 1.05
    height = np.where(arms["inside"], np.maximum(height, T0 + 0.01 + relief), height)
    # chips on the frame edge and the bordure, weathering and tool marks
    n1 = mk.fbm2(X * 9 + 3.1, Z * 9 + 7.7, 4, seed=5)
    chip_zone = (edge < 0.035) | (arms["bordure"] & (arms["sdf"] > -heraldry.BORDURE * 0.9))
    chip = np.clip((n1 - 0.62) / 0.2, 0, 1) * chip_zone
    height -= 0.022 * chip ** 0.7
    height += 0.0025 * (mk.fbm2(X * 3, Z * 3, 3, seed=9) - 0.5) + 0.0009 * (mk.fbm2(X * 60, Z * 60, 2, seed=2) - 0.5)
    lap = curvature_grid(blur(height, 1), step)
    convex = np.clip(-lap / 60.0, 0, 1)
    concave = np.clip(lap / 60.0, 0, 1)
    soot = (1 - smooth_np(0.0, Hc * 0.75, Z)) * 0.55 * mk.fbm2(X * 4, Z * 4, 3, seed=4) * 1.4
    peel = (mk.fbm2(X * 22, Z * 22, 3, seed=8) > 0.42).astype(float)
    gilt = arms["gilded"] & (chip < 0.05)
    fields = dict(
        R=np.clip(blur(convex, 1) * 0.9 + chip * 0.8, 0, 1),
        G=np.clip(blur(concave, 2) * 0.9 + soot, 0, 1),
        B=np.where(gilt, 0.25 + 0.75 * peel, 0.0),
        A=np.zeros_like(X),
    )
    mb = MeshBuilder(name)
    mk.heightfield_mesh(mb, xs, zs, height, lambda ix, iz: "Stone")
    obj = decimated_object(mb, name, CREST_TRI_TARGET)
    resample_fields(obj, fields, xs[0], zs[0], step,
                    lambda jx, jz, c: "Gold" if gilt[jz, jx] and c.y < -0.001 else "Stone")
    return obj, dict(dense_tris=mb.tri_count())


def smooth_np(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def build_banner():
    """Unbleached linen banner, gold-embroidered arms, pointed hem with fringe, oak pole with
    gilt finials and a hanging cord. Pivot: the cord's hook point (top centre)."""
    name = "gh_props_banner"
    W, L = BANNER_WIDTH, BANNER_LENGTH
    r = mk.rng(name)
    step = 0.013
    hang = 0.55                                    # cord hook above the pole
    pole_z = -hang
    top = pole_z - 0.03
    xs = np.arange(-W / 2, W / 2 + 1e-9, step)
    point = 0.26
    hem = lambda x: L + point * (1 - np.abs(x) / (W / 2))                  # noqa: E731
    n_rows = int((L + point) / step) + 1
    vs = np.linspace(0, 1, n_rows)
    # parametric grid: each column runs from the sleeve down to its own hem
    X = np.tile(xs, (n_rows, 1))
    frayed = 0.012 * (mk.fbm2(xs * 40, np.zeros_like(xs), 2, seed=3) - 0.5)
    Lc = hem(xs) + frayed
    Z = top - vs[:, None] * Lc[None, :]
    depth = (-(Z - top)) / L
    phase1, phase2 = r.uniform(0, TAU), r.uniform(0, TAU)
    amp = 0.012 + 0.04 * np.clip(depth, 0, 1.1) ** 1.3
    Y = -amp * (np.sin(TAU * X / 0.37 + phase1) * 0.65 + np.sin(TAU * X / 0.17 + phase2) * 0.25 +
                0.3 * np.sin(TAU * (X * 0.6 + Z * 0.35) / 0.5))
    Y -= 0.03
    # embroidery: arms on the upper middle + a border band inset from the edges
    shield_h = 1.05
    k = shield_h / heraldry.SHIELD_H
    sx, sy = X / k, (Z - (top - 0.30 - shield_h)) / k
    arms = heraldry.arms(sx, sy)
    emb = (arms["figure"] | arms["bordure"]) & arms["inside"]
    inset = np.minimum(np.minimum(X + W / 2, W / 2 - X), top - Z - 0.02)
    hem_dist = (top - Z)
    border = (np.abs(inset - 0.07) < 0.008) & (hem_dist < Lc[None, :] - 0.06)
    stars = np.zeros_like(X, dtype=bool)
    for cz in np.arange(top - 1.62, top - Lc.max() + 0.1, -0.22):
        h_, m_ = heraldry.star_relief(X, Z, center=(0.0, cz), r_out=0.045, r_in=0.02, peak=0.002)
        stars |= m_ & (hem_dist < Lc[None, :] - 0.08)
    emb_all = emb | border | stars
    Y = Y - 0.0018 * blur(emb_all.astype(float), 1)
    # vertex fields
    fade = np.clip(blur(np.clip(-(Y + 0.03) / (amp + 1e-6), 0, 1), 2), 0, 1)
    edge_d = np.minimum(np.minimum(X + W / 2, W / 2 - X), Lc[None, :] - hem_dist)
    fields = dict(
        R=np.clip(1 - edge_d / 0.04, 0, 1) * (0.5 + 0.5 * mk.fbm2(X * 50, Z * 50, 2, seed=1)),
        G=np.clip(0.6 * depth ** 2 + 0.3 * np.clip((Y + 0.03) / (amp + 1e-6), 0, 1), 0, 1),
        B=np.clip(blur(emb_all.astype(float), 1) * 1.3, 0, 1),
        A=np.clip(fade * 0.8, 0, 1),
    )
    mb = MeshBuilder(name)
    nz, nx = X.shape
    idx = np.zeros((nz, nx), dtype=np.int64)
    for iz in range(nz):
        for ix in range(nx):
            idx[iz, ix] = mb.vert((X[iz, ix], Y[iz, ix], Z[iz, ix]),
                                  (fields["R"][iz, ix], fields["G"][iz, ix], fields["B"][iz, ix], fields["A"][iz, ix]))
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a, b, c, d = idx[iz, ix], idx[iz, ix + 1], idx[iz + 1, ix + 1], idx[iz + 1, ix]
            slot = "Gold_Thread" if emb_all[iz:iz + 2, ix:ix + 2].sum() >= 3 else "Linen"
            mb.face((a, d, c, b), slot, [(X[iz, ix], Z[iz, ix]), (X[iz + 1, ix], Z[iz + 1, ix]),
                                          (X[iz + 1, ix + 1], Z[iz + 1, ix + 1]), (X[iz, ix + 1], Z[iz, ix + 1])])
    cloth = mb.to_object()          # no Decimate: collapsing cloth folds tore holes in round 2
    dense_tris = None
    mb = MeshBuilder(name + "_extras")
    # sleeve around the pole, pole, finials, cord
    mk.sweep(mb, [Vector((-W / 2, -0.03, pole_z)), Vector((W / 2, -0.03, pole_z))], 0.034, 12, "Linen",
             cap_start=False, cap_end=False, col=lambda co, i, j: (0.6, 0.3, 0.0, 0.0))
    mk.sweep(mb, [Vector((-W / 2 - 0.12, -0.03, pole_z)), Vector((W / 2 + 0.12, -0.03, pole_z))], 0.021, 10, "Wood",
             col=lambda co, i, j: (0.3, 0.4, 0.0, 0.0))
    for sgn in (-1, 1):
        st = mb.mark()
        fin = [(0, 0), (0.026, 0.0), (0.03, 0.012), (0.022, 0.02), (0.036, 0.05), (0.014, 0.085), (0, 0.105)]
        mk.lathe(mb, fin, 10, "Gold", col=lambda co, a, row: (0.6 if row in (2, 4) else 0.1, 0.3, 0.0, 0.0))
        mb.transform(st, Matrix.Translation((sgn * (W / 2 + 0.12), -0.03, pole_z)) @ Matrix.Rotation(sgn * math.pi / 2, 4, "Y"))
        cord = [Vector((sgn * (W / 2 + 0.07), -0.03, pole_z)), Vector((sgn * W * 0.25, -0.03, pole_z + hang * 0.55)),
                Vector((0, -0.03, 0.0))]
        mk.sweep(mb, mk.catmull(cord, 6), 0.0045, 5, "Cord", col=lambda co, i, j: (0.3, 0.3, 0.0, 0.0))
    # fringe: twisted linen tassels along the pointed hem, a few missing / short
    for ix in range(0, nx, 1):
        if r.random() < 0.08:
            continue
        x = xs[ix]
        zh = top - Lc[ix]
        L_f = 0.085 * (0.45 if r.random() < 0.1 else r.uniform(0.85, 1.1))
        base = Vector((x, Y[-1, ix], zh + 0.004))
        sway = r.uniform(-0.01, 0.01)
        pts = [base, base + Vector((sway * 0.5, 0, -L_f * 0.5)), base + Vector((sway, 0.003, -L_f))]
        mk.sweep(mb, pts, [0.003, 0.0026, 0.0016], 3, "Linen", cap_start=False,
                 col=lambda co, i, j: (1.0, 0.5, 0.0, 0.0))
    # one loose gold thread sagging out of the embroidery
    p0 = Vector((0.06, -0.035, top - 0.9))
    thread = [p0, p0 + Vector((0.01, -0.012, -0.03)), p0 + Vector((0.025, -0.01, -0.055)), p0 + Vector((0.035, -0.004, -0.03))]
    mk.sweep(mb, mk.catmull(thread, 5), 0.0009, 4, "Gold_Thread")
    extras = mb.to_object()
    for o in bpy.context.scene.objects:
        o.select_set(o in (cloth, extras))
    bpy.context.view_layer.objects.active = cloth
    with bpy.context.temp_override(active_object=cloth, selected_editable_objects=[cloth, extras]):
        bpy.ops.object.join()
    return cloth, dict()


# =========================================================================== registry
def candle_factory(v):
    return lambda: build_candle(v)


ASSETS = []          # (short name, builder, kind) kind: floor | wall | hang
for _v in CANDLE_VARIANTS:
    ASSETS.append((f"candle_{_v}", candle_factory(_v), "floor"))
ASSETS += [("candle_flame", build_flame, "floor")]
for _t in TREE_HEIGHTS:
    ASSETS.append((f"tree_{_t}", (lambda t: (lambda: build_tree(t)))(_t), "floor"))
ASSETS += [
    ("goblet", build_goblet, "floor"), ("plate", build_plate, "floor"), ("cracker", build_cracker, "floor"),
    ("jug", build_jug, "floor"), ("roast_bird", build_roast_bird, "floor"), ("pie", build_pie, "floor"),
    ("fruit_bowl", build_fruit_bowl, "floor"), ("bread", build_bread, "floor"), ("candlestick", build_candlestick, "floor"),
    ("tureen", build_tureen, "floor"), ("knife", build_knife, "floor"), ("fork", build_fork, "floor"),
    ("spoon", build_spoon, "floor"), ("brazier", build_brazier, "floor"), ("wreath", build_wreath, "wall"),
    ("swag", build_swag, "hang"), ("crest", build_crest, "wall"), ("banner", build_banner, "hang"),
    ("fallen_needles", build_fallen_needles, "floor"),
]


def build_selected(only):
    """Returns list of (obj, kind, notes)."""
    out = []
    for short, fn, kind in ASSETS:
        if only and not any(fnmatch.fnmatch(short, pat) for pat in only):
            continue
        res = fn()
        if short.startswith("tree_"):
            mb, lights, notes = res
            # tree base already sits on z = 0 at the origin; lights share that frame untouched
            out.append((mb.to_object(), kind, notes))
            out.append((lights.to_object(), kind, dict(aligned_with=mb.name)))
            continue
        obj_or_mb, notes = res
        if isinstance(obj_or_mb, MeshBuilder):
            mb = obj_or_mb
            if kind == "floor":
                # candles keep their axis at the origin (wick above it); the rest centre the footprint
                mb.drop_to_floor(center_xy=not short.startswith("candle"))
            elif kind == "wall":
                lo, hi = mb.bounds()
                mb.transform((0, 0), Matrix.Translation((-(lo.x + hi.x) / 2, 0, -lo.z)))
            obj = mb.to_object()
        else:
            obj = obj_or_mb
        out.append((obj, kind, notes))
        print("BUILT", obj.name, flush=True)
    return out


# =========================================================================== export + manifest
def tri_count(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    m = ev.to_mesh()
    m.calc_loop_triangles()
    n = len(m.loop_triangles)
    ev.to_mesh_clear()
    return n


def export_fbx(obj):
    os.makedirs(FBX_DIR, exist_ok=True)
    path = os.path.join(FBX_DIR, obj.name + ".fbx")
    tri = obj.modifiers.get("triangulate") or obj.modifiers.new("triangulate", "TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    tri.keep_custom_normals = True
    for o in bpy.context.scene.objects:
        o.select_set(o is obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, apply_scale_options="FBX_SCALE_NONE",
        bake_space_transform=True, axis_forward="Y", axis_up="Z",
        mesh_smooth_type="FACE", use_mesh_modifiers=True, colors_type="LINEAR",
        add_leaf_bones=False, bake_anim=False, use_tspace=False,
    )
    return path


def describe(obj, kind, notes):
    vs = np.zeros(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", vs)
    vs = vs.reshape(-1, 3)
    lo, hi = vs.min(0), vs.max(0)
    return dict(name=obj.name, kind=kind, size=tuple(hi - lo), lo=tuple(lo), hi=tuple(hi),
                tris=tri_count(obj), slots=[m.name for m in obj.data.materials], notes=notes)


def main():
    args = parse_args()
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    built = build_selected(only)
    infos = []
    for obj, kind, notes in built:
        if not args.no_export:
            export_fbx(obj)
        info = describe(obj, kind, notes)
        infos.append(info)
        print("ASSET {name}: {tris} tris, size {sx:.3f} x {sy:.3f} x {sz:.3f} m, slots {slots}".format(
            sx=info["size"][0], sy=info["size"][1], sz=info["size"][2], **info), flush=True)
    import manifest
    manifest.update(os.path.join(FBX_DIR, "MANIFEST.md"), infos)
    if not args.no_preview:
        import preview
        preview.render_all(built, PREVIEW_DIR, samples=args.samples, vignette=args.vignette)


main()
