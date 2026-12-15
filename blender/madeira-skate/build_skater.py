"""Madeira skate, POC S02, phase 1: photoreal skater + board + ollie animation.

Builds the hero from MPFB (MakeHuman for Blender), dresses him with sculpted cloth shells,
builds an 8.0" x 31.75" board, bakes the push + ollie animation onto the armature and renders
Cycles test frames on a neutral asphalt ground. Run headless (user prefs needed: MPFB lives there):

    blender -b -P blender/madeira-skate/build_skater.py -- --out renders/madeira-skate/poc/phase1

MPFB install (once): blender --online-mode --command extension install -s -e mpfb
All paths are relative to the studio root (the folder holding AGENTS.md).
"""
import argparse
import math
import os
import random
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector, noise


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
SEED = 1337
FPS = 30
DURATION = 5.0
GRAVITY = 9.81

# --------------------------------------------------------------------------------------------
# Colours. Palette colours come from threejs/shared/tokens.js (parsed, so they stay in sync).
# Physical material albedos that the palette does not cover are listed in MATERIAL_HEX and
# recorded in projects/madeira-skate/DECISIONS.md.
# --------------------------------------------------------------------------------------------

def hex_to_linear(hex_color):
    """Token hex (sRGB) -> linear RGB, which is what Blender colour inputs expect."""
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_color.lstrip("#")
    return tuple(channel(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def read_tokens():
    source = open(os.path.join(REPO, "threejs", "shared", "tokens.js"), encoding="utf-8").read()
    return {name: hex_to_linear(value) for name, value in re.findall(r"(\w+):\s*'(#[0-9a-fA-F]{6})'", source)}


TOKENS = read_tokens()
MATERIAL_HEX = {
    "grip": "#262628",        # grip tape
    "maple": "#c8a57a",       # deck plies
    "aluminium": "#c9cbce",   # cast trucks
    "steel": "#9a9ca0",       # axles, bolts, bearing shields
    "rubber": "#1e1e20",      # bushings, helmet liner
    "asphalt": "#5c5c5a",     # aged grey asphalt (albedo ~0.1)
    "aggregate": "#8b8a85",   # light stones in the asphalt
    "sky_zenith": "#7f9fcf",
    "sky_horizon": "#d5dde6",
    "sun": "#fff3e2",
}
MAT = {name: hex_to_linear(value) for name, value in MATERIAL_HEX.items()}
# Max albedo for dyed/painted surfaces. Token "main" has a blue channel of 1.0 linear, which no
# real cotton reflects; we keep the hue and scale the value so the cloth stays physically plausible.
MAX_ALBEDO = 0.8


def albedo(color, peak=MAX_ALBEDO):
    top = max(color)
    return tuple(c * peak / top for c in color) if top > peak else tuple(color)


# --------------------------------------------------------------------------------------------
# Timeline (seconds). The ollie is timed so the apex lands on 2.9 and the board is back on the
# ground before 3.4 with real gravity (see DECISIONS.md: pop moved from 2.4 to 2.56).
# --------------------------------------------------------------------------------------------
TIMELINE = {
    "push_lift": 1.18,      # rear foot leaves the tail
    "push_plant": 1.40,     # rear foot hits the asphalt
    "push_release": 1.56,   # rear foot leaves the asphalt
    "push_return": 1.90,    # rear foot back on the tail
    "stance_set": 2.02,     # body turned sideways, ready
    "crouch_low": 2.50,     # deepest crouch before the pop
    "pop": 2.56,            # rear foot snaps the tail
    "strike": 2.62,         # tail hits the asphalt, board leaves the ground
    "takeoff": 2.64,        # body leaves the board's support (ballistic from here)
    "level": 2.84,          # front foot has levelled the board
    "apex": 2.90,
    "land": 3.17,           # wheels touch down
    "absorb_low": 3.32,     # deepest landing crouch
    "recover": 3.85,
}

SPEED_START = 3.4           # m/s cruising speed
SPEED_PUSH_GAIN = 0.65      # m/s added by the push
ROLLING_DECEL = 0.10        # m/s^2

# --------------------------------------------------------------------------------------------
# Board dimensions (metres). Board-local frame: +Y towards the nose, origin on the ground plane
# under the deck centre, wheels touching z = 0 when level.
# --------------------------------------------------------------------------------------------
DECK_WIDTH = 8.0 * 0.0254
DECK_LENGTH = 31.75 * 0.0254
DECK_THICKNESS = 0.012
CONCAVE_DEPTH = 0.005
KICK_START = 0.235          # distance from centre where nose/tail start to bend up
KICK_BLEND = 0.06
NOSE_ANGLE = math.radians(18)
TAIL_ANGLE = math.radians(20)
WHEELBASE = 14.25 * 0.0254
WHEEL_RADIUS = 0.0265
WHEEL_WIDTH = 0.032
AXLE_HALF = 0.105
TRUCK_HEIGHT = 0.058        # axle to baseplate
DECK_BOTTOM = WHEEL_RADIUS + TRUCK_HEIGHT
DECK_TOP = DECK_BOTTOM + DECK_THICKNESS



def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="render directory, relative to repo root")
    p.add_argument("--times", default="1.5,2.2,2.6,2.9,3.4,4.0", help="frame times in seconds")
    p.add_argument("--profile-times", default="2.9", help="times rendered from the side camera")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--res", default="1280x720")
    p.add_argument("--blend", default="blender/madeira-skate/skater.blend")
    p.add_argument("--preview", action="store_true", help="EEVEE low-res instead of Cycles")
    p.add_argument("--no-render", action="store_true")
    p.add_argument("--turnaround", action="store_true", help="debug: rest pose front/side/back renders")
    return p.parse_args(argv)


# --------------------------------------------------------------------------------------------
# Small math helpers
# --------------------------------------------------------------------------------------------

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(e0, e1, x):
    u = clamp((x - e0) / (e1 - e0))
    return u * u * (3 - 2 * u)


def smoother(u):
    u = clamp(u)
    return u * u * u * (u * (u * 6 - 15) + 10)


def lerp(a, b, u):
    return a + (b - a) * u


def track(t, keys):
    """Piecewise smootherstep between (time, value) keys; values may be floats or Vectors."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return lerp(v0, v1, smoother((t - t0) / (t1 - t0)))
    return keys[-1][1]


def hermite(t, t0, p0, v0, t1, p1, v1):
    h = t1 - t0
    u = clamp((t - t0) / h)
    u2, u3 = u * u, u * u * u
    return ((2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * h * v0
            + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * h * v1)


def rot(axis, angle):
    return Matrix.Rotation(angle, 3, axis)


def aim(rest_dir, target_dir):
    return rest_dir.normalized().rotation_difference(Vector(target_dir).normalized()).to_matrix()


def closest_on_polyline(p, points):
    """Returns (closest point, normalised arc position 0..1)."""
    best = None
    total = sum((b - a).length for a, b in zip(points, points[1:]))
    walked = 0.0
    for a, b in zip(points, points[1:]):
        seg = b - a
        u = clamp((p - a).dot(seg) / seg.length_squared)
        q = a + seg * u
        d = (p - q).length
        if best is None or d < best[0]:
            best = (d, q, (walked + seg.length * u) / total)
        walked += seg.length
    return best[1], best[2]


# --------------------------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------------------------

def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    return mat, nodes, mat.node_tree.links, bsdf


def tex_coord(nodes, links, kind="Generated", scale=1.0):
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    links.new(coords.outputs[kind], mapping.inputs["Vector"])
    return mapping.outputs["Vector"]


def add_bump(nodes, links, bsdf, height_socket, strength, distance=0.001):
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    links.new(height_socket, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return bump


def noise_tex(nodes, links, vector, scale, detail=4.0, roughness=0.55):
    tex = nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Roughness"].default_value = roughness
    links.new(vector, tex.inputs["Vector"])
    return tex


def mat_cotton(name, color, rib=False, sheen=0.55):
    """Brushed cotton fleece / twill: no subsurface, sheen for the fuzzy rim, fine bump."""
    mat, nodes, links, bsdf = new_material(name)
    bsdf.inputs["Base Color"].default_value = (*albedo(color), 1)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Subsurface Weight"].default_value = 0.0
    bsdf.inputs["Sheen Weight"].default_value = sheen
    bsdf.inputs["Sheen Roughness"].default_value = 0.45
    bsdf.inputs["Sheen Tint"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    coords = tex_coord(nodes, links, "Object", 1.0)
    fuzz = noise_tex(nodes, links, coords, 900.0, 2.0)
    height = fuzz.outputs["Fac"]
    if rib:
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.inputs["Scale"].default_value = 160.0
        links.new(tex_coord(nodes, links, "Generated", 1.0), wave.inputs["Vector"])
        mix = nodes.new("ShaderNodeMath")
        mix.operation = "ADD"
        links.new(wave.outputs["Fac"], mix.inputs[0])
        links.new(fuzz.outputs["Fac"], mix.inputs[1])
        height = mix.outputs["Value"]
    # Low-frequency wrinkle bump on top of the sculpted folds.
    wrinkle = noise_tex(nodes, links, tex_coord(nodes, links, "Generated", 1.0), 14.0, 3.0, 0.5)
    last_bump = add_bump(nodes, links, bsdf, wrinkle.outputs["Fac"], 0.08, 0.01)
    bump2 = nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.25
    bump2.inputs["Distance"].default_value = 0.0008
    links.new(height, bump2.inputs["Height"])
    links.new(last_bump.outputs["Normal"], bump2.inputs["Normal"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_simple(name, color, roughness, metallic=0.0, bump_scale=0.0, bump_strength=0.0, sheen=0.0, coat=0.0):
    mat, nodes, links, bsdf = new_material(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Sheen Weight"].default_value = sheen
    bsdf.inputs["Coat Weight"].default_value = coat
    if bump_scale:
        tex = noise_tex(nodes, links, tex_coord(nodes, links, "Object", 1.0), bump_scale, 3.0)
        add_bump(nodes, links, bsdf, tex.outputs["Fac"], bump_strength, 0.0005)
    return mat


def mat_grip():
    mat, nodes, links, bsdf = new_material("grip_tape")
    bsdf.inputs["Base Color"].default_value = (*MAT["grip"], 1)
    bsdf.inputs["Roughness"].default_value = 0.95
    coords = tex_coord(nodes, links, "Object", 1.0)
    grit = nodes.new("ShaderNodeTexVoronoi")
    grit.inputs["Scale"].default_value = 2500.0
    links.new(coords, grit.inputs["Vector"])
    fine = noise_tex(nodes, links, coords, 4000.0, 1.0)
    add = nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    links.new(grit.outputs["Distance"], add.inputs[0])
    links.new(fine.outputs["Fac"], add.inputs[1])
    add_bump(nodes, links, bsdf, add.outputs["Value"], 0.7, 0.0004)
    # Sparse lighter grains catch the sun.
    sparkle = nodes.new("ShaderNodeMapRange")
    sparkle.inputs["From Min"].default_value = 0.78
    sparkle.inputs["From Max"].default_value = 0.9
    links.new(fine.outputs["Fac"], sparkle.inputs["Value"])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*MAT["grip"], 1)
    mix.inputs["B"].default_value = (0.09, 0.09, 0.09, 1)
    links.new(sparkle.outputs["Result"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def mat_deck_edge():
    """Seven maple plies: alternate light/dark bands across the thickness."""
    mat, nodes, links, bsdf = new_material("deck_plies")
    bsdf.inputs["Roughness"].default_value = 0.6
    coords = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], sep.inputs["Vector"])
    wave = nodes.new("ShaderNodeMath")
    wave.operation = "SINE"
    scale = nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = math.pi * 7 / DECK_THICKNESS
    links.new(sep.outputs["Z"], scale.inputs[0])
    links.new(scale.outputs["Value"], wave.inputs[0])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*MAT["maple"], 1)
    mix.inputs["B"].default_value = (*[c * 0.45 for c in MAT["maple"]], 1)
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.6
    ramp.inputs["From Max"].default_value = 1.0
    links.new(wave.outputs["Value"], ramp.inputs["Value"])
    links.new(ramp.outputs["Result"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def mat_deck_bottom():
    """Black-painted bottom (token bg, lifted to a paint albedo), worn to maple near the edges."""
    mat, nodes, links, bsdf = new_material("deck_bottom")
    bsdf.inputs["Roughness"].default_value = 0.45
    paint = tuple(max(c, 0.02) for c in TOKENS["bg"])
    coords = tex_coord(nodes, links, "Object", 1.0)
    wear = noise_tex(nodes, links, coords, 60.0, 6.0, 0.65)
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.66
    ramp.inputs["From Max"].default_value = 0.72
    links.new(wear.outputs["Fac"], ramp.inputs["Value"])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*paint, 1)
    mix.inputs["B"].default_value = (*MAT["maple"], 1)
    links.new(ramp.outputs["Result"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def mat_wheel(name, dirty):
    """Polyurethane: slightly translucent, satin. The tread is dusty and rougher."""
    mat, nodes, links, bsdf = new_material(name)
    color = albedo(TOKENS["magenta"], 0.75)
    if dirty:
        color = tuple(c * 0.75 + 0.03 for c in color)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.6 if dirty else 0.45
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Subsurface Radius"].default_value = color
    bsdf.inputs["Subsurface Scale"].default_value = 0.004
    tex = noise_tex(nodes, links, tex_coord(nodes, links, "Object", 1.0), 800.0, 2.0)
    add_bump(nodes, links, bsdf, tex.outputs["Fac"], 0.05 if not dirty else 0.2, 0.0003)
    return mat


def mat_asphalt():
    mat, nodes, links, bsdf = new_material("asphalt")
    coords = tex_coord(nodes, links, "Object", 1.0)
    stones = nodes.new("ShaderNodeTexVoronoi")
    stones.inputs["Scale"].default_value = 140.0
    stones.inputs["Randomness"].default_value = 1.0
    links.new(coords, stones.inputs["Vector"])
    stone_pick = nodes.new("ShaderNodeMapRange")
    stone_pick.inputs["From Min"].default_value = 0.84
    stone_pick.inputs["From Max"].default_value = 0.95
    links.new(stones.outputs["Color"], stone_pick.inputs["Value"])
    blotch = noise_tex(nodes, links, coords, 0.6, 5.0, 0.6)
    base = nodes.new("ShaderNodeMix")
    base.data_type = "RGBA"
    base.inputs["A"].default_value = (*[c * 0.8 for c in MAT["asphalt"]], 1)
    base.inputs["B"].default_value = (*MAT["asphalt"], 1)
    links.new(blotch.outputs["Fac"], base.inputs["Factor"])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    links.new(base.outputs["Result"], mix.inputs["A"])
    mix.inputs["B"].default_value = (*MAT["aggregate"], 1)
    links.new(stone_pick.outputs["Result"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    bump_src = nodes.new("ShaderNodeMath")
    bump_src.operation = "ADD"
    links.new(stones.outputs["Distance"], bump_src.inputs[0])
    fine = noise_tex(nodes, links, coords, 500.0, 2.0)
    links.new(fine.outputs["Fac"], bump_src.inputs[1])
    add_bump(nodes, links, bsdf, bump_src.outputs["Value"], 0.5, 0.002)
    return mat


# --------------------------------------------------------------------------------------------
# Scene helpers
# --------------------------------------------------------------------------------------------

def link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_object(name, bm, materials=(), collection=None):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    for mat in materials:
        mesh.materials.append(mat)
    return link(obj, collection)


def shade_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def parent_to_bone(obj, rig, bone_name):
    """Parent at the rest pose so the object keeps its current world transform."""
    bone = rig.data.bones[bone_name]
    world_obj = obj.matrix_basis.copy()  # objects are unparented here, so basis == world
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    bone_tail_frame = rig.matrix_world @ bone.matrix_local @ Matrix.Translation((0, bone.length, 0))
    obj.matrix_parent_inverse = bone_tail_frame.inverted()
    obj.matrix_basis = world_obj


def bind_rigid(obj, rig, bone_name):
    """Skin an object rigidly to one bone (keeps deformation motion blur consistent)."""
    group = obj.vertex_groups.new(name=bone_name)
    group.add(range(len(obj.data.vertices)), 1.0, "REPLACE")
    obj.parent = rig
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig


def triangles(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = obj.evaluated_get(depsgraph).to_mesh()
    count = sum(len(p.vertices) - 2 for p in mesh.polygons)
    obj.evaluated_get(depsgraph).to_mesh_clear()
    return count


# --------------------------------------------------------------------------------------------
# Human (MPFB)
# --------------------------------------------------------------------------------------------

def load_mpfb():
    import addon_utils
    module = "bl_ext.blender_org.mpfb"
    if module not in bpy.context.preferences.addons:
        addon_utils.enable(module, default_set=True)
    try:
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        from bl_ext.blender_org.mpfb.services.targetservice import TargetService
    except ImportError as err:
        raise RuntimeError("MPFB missing: blender --online-mode --command extension install -s -e mpfb") from err
    return HumanService, TargetService


# CC0 MakeHuman assets, copied into the repo (see assets/madeira-skate/makehuman/SOURCES.txt).
MH_DIR = os.path.join(REPO, "assets", "madeira-skate", "makehuman")
MH_WORN = (("pants", "Clothes", "clothes/cortu_cargo_pants/cortu_cargo_pants.mhclo"),
           ("shoes", "Clothes", "clothes/shoes05/shoes05.mhclo"),
           ("hair", "Hair", "hair/short02/short02.mhclo"))
MH_SKIN = "skins/young_caucasian_male/young_caucasian_male.mhmat"


def build_human():
    """MPFB human + rig + fitted MakeHuman clothes/hair/skin. Returns body, rig, {key: object}."""
    HumanService, TargetService = load_mpfb()
    macro = TargetService.get_default_macro_info_dict()
    # Adult male, average build. height 0.55 gives 1.78 m from sole to crown.
    macro.update(gender=1.0, age=0.5, muscle=0.5, weight=0.5, proportions=0.5, height=0.55)
    body = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True, scale=0.1)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    # Fit while the helper cages still exist: MHCLO assets are positioned against them.
    worn = {}
    for key, asset_type, rel in MH_WORN:
        obj = HumanService.add_mhclo_asset(os.path.join(MH_DIR, rel), body, asset_type=asset_type,
                                           subdiv_levels=0, material_type="MAKESKIN")
        obj.name = "skater_" + key
        for mod in list(obj.modifiers):
            if mod.type == "SUBSURF":
                obj.modifiers.remove(mod)
        worn[key] = obj
    HumanService.set_character_skin(os.path.join(MH_DIR, MH_SKIN), body, skin_type="ENHANCED_SSS")
    TargetService.bake_targets(body)
    for mod in list(body.modifiers):
        if mod.type == "MASK":
            body.modifiers.remove(mod)
    # Drop the MakeHuman helper geometry (proxy-fitting cages, eyes, teeth): only "body" stays.
    body_group = body.vertex_groups["body"].index
    bm = bmesh.new()
    bm.from_mesh(body.data)
    deform = bm.verts.layers.deform.active
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[deform].get(body_group, 0.0) < 0.5], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
    for group in list(body.vertex_groups):
        if group.name not in rig.data.bones and group.name != "scalp":
            body.vertex_groups.remove(group)
    body.name = "skater_body"
    rig.name = "skater_rig"
    rig.data.name = "skater_rig"
    return body, rig, worn


class BodyInfo:
    """Rest-pose per-vertex data used to sculpt clothes from the body surface."""

    def __init__(self, body, rig):
        mesh = body.data
        mesh.update()
        self.co = [v.co.copy() for v in mesh.vertices]
        self.normal = [v.normal.copy() for v in mesh.vertices]
        names = {g.index: g.name for g in body.vertex_groups}
        bones = set(rig.data.bones.keys())
        self.weights = []
        self.dominant = []
        for v in mesh.vertices:
            w = {names[g.group]: g.weight for g in v.groups if names[g.group] in bones}
            self.weights.append(w)
            self.dominant.append(max(w, key=w.get) if w else "")
        scalp = body.vertex_groups.get("scalp")
        self.scalp = set()
        if scalp:
            for v in mesh.vertices:
                if any(g.group == scalp.index and g.weight > 0.5 for g in v.groups):
                    self.scalp.add(v.index)
        b = rig.data.bones
        self.bone_head = {n: b[n].head_local.copy() for n in bones}
        self.bone_tail = {n: b[n].tail_local.copy() for n in bones}
        self.arm_line = {s: [self.bone_head["upperarm_" + s], self.bone_head["lowerarm_" + s],
                             self.bone_tail["lowerarm_" + s]] for s in "lr"}
        self.leg_line = {s: [self.bone_head["thigh_" + s], self.bone_head["calf_" + s],
                             self.bone_tail["calf_" + s]] for s in "lr"}

    def side(self, i):
        return "l" if self.co[i].x >= 0 else "r"

    def is_hand(self, i):
        d = self.dominant[i]
        return d.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))

    def arm_t(self, i):
        """0 at shoulder, 1 at wrist, -1 if not an arm vertex."""
        d = self.dominant[i]
        if not d.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")):
            return -1.0
        return closest_on_polyline(self.co[i], self.arm_line[self.side(i)])[1]


ARM_BONES = ("upperarm", "lowerarm")
HEM_Z = 0.95            # hoodie hem
NECKLINE_Z = 1.50       # hoodie collar
CUFF_T = 0.95           # sleeve end along shoulder->wrist
WAIST_Z = 1.01
PANTS_HEM_Z = 0.075


def in_hoodie(info, i):
    c = info.co[i]
    d = info.dominant[i]
    if info.is_hand(i) or d in ("neck_01", "head"):
        return False
    t = info.arm_t(i)
    if t >= 0:
        return t <= CUFF_T
    return HEM_Z <= c.z <= NECKLINE_Z


def body_hidden(info, i):
    """Body skin that is always covered by clothes (deleted to stop poke-through)."""
    c = info.co[i]
    if info.is_hand(i) or info.dominant[i] in ("neck_01", "head"):
        return False
    t = info.arm_t(i)
    if t >= 0:
        return t < 0.86
    return 0.40 < c.z < NECKLINE_Z - 0.03 or c.z < 0.10


def extract_shell(body, name, keep_vertex):
    """Copy the body (weights + armature modifier included) and keep faces whose verts all pass."""
    obj = body.copy()
    obj.data = body.data.copy()
    obj.name = obj.data.name = name
    link(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    layer = bm.verts.layers.int.new("orig")
    for v in bm.verts:
        v[layer] = v.index
    doomed = [f for f in bm.faces if not all(keep_vertex(v.index) for v in f.verts)]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    obj.data.materials.clear()
    return obj, bm, layer


def smooth_field(bm, field, iterations, factor=0.5, pinned=()):
    """Laplacian smoothing of a per-vertex vector field over the mesh edges."""
    neighbours = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
    for _ in range(iterations):
        new = []
        for i, nbrs in enumerate(neighbours):
            if i in pinned or not nbrs:
                new.append(field[i])
                continue
            avg = sum((field[j] for j in nbrs), Vector()) / len(nbrs)
            new.append(field[i].lerp(avg, factor))
        field = new
    return field


def fbm(p, octaves=3):
    total, amp, freq = 0.0, 1.0, 1.0
    for _ in range(octaves):
        total += amp * noise.noise(p * freq)
        amp *= 0.5
        freq *= 2.1
    return total


def build_hoodie(body, info, rig, mats):
    obj, bm, layer = extract_shell(body, "skater_hoodie", lambda i: in_hoodie(info, i))
    bm.verts.ensure_lookup_table()
    origs = [v[layer] for v in bm.verts]

    # Torso drape: below the chest the fleece hangs straight down from the widest chest radius.
    torso = [k for k, i in enumerate(origs) if info.arm_t(i) < 0]
    bins = {}
    for k in torso:
        c = info.co[origs[k]]
        bins.setdefault(round(c.z / 0.02), []).append(c)
    centre = {z: sum(cs, Vector()) / len(cs) for z, cs in bins.items()}
    chest = {}
    for k in torso:
        c = info.co[origs[k]]
        if 1.22 <= c.z <= 1.36:
            mid = centre[round(c.z / 0.02)]
            ang = round(math.atan2(c.y - mid.y, c.x - mid.x) / math.radians(10))
            chest[ang] = max(chest.get(ang, 0.0), math.hypot(c.x - mid.x, c.y - mid.y))

    offset_torso = 0.024
    disp = []
    for k, i in enumerate(origs):
        c, n = info.co[i], info.normal[i]
        t = info.arm_t(i)
        if t >= 0:
            side = info.side(i)
            axis_pt, tt = closest_on_polyline(c, info.arm_line[side])
            radial = (c - axis_pt)
            radial = radial.normalized() if radial.length > 1e-6 else n
            loose = 0.018 + 0.016 * smoothstep(0.35, 0.8, tt) - 0.012 * smoothstep(0.88, CUFF_T, tt)
            # Fleece bunches on the forearm: rings that wander with noise.
            axial = tt * 0.55
            ring = math.sin(axial * 2 * math.pi / 0.055 + 2.5 * noise.noise(c * 9.0))
            bunch = 0.006 * ring * smoothstep(0.45, 0.75, tt) * (1 - smoothstep(0.86, 0.93, tt))
            disp.append(radial * (loose + bunch) + n * 0.003 * fbm(c * 25.0))
            continue
        mid = centre.get(round(c.z / 0.02), c)
        dx, dy = c.x - mid.x, c.y - mid.y
        r = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        r_chest = chest.get(round(ang / math.radians(10)), r)
        front = max(0.0, -math.sin(ang))  # rest frame: -Y is the belly side
        hang = smoothstep(1.30, 1.10, c.z) * (0.55 - 0.35 * front)
        target = max(r + offset_torso, lerp(r + offset_torso, 0.92 * r_chest + offset_torso, hang))
        # Rib hem band snugs in; just above it the fleece blouses out a little.
        band = smoothstep(HEM_Z + 0.055, HEM_Z + 0.04, c.z)
        blouse = 0.006 * smoothstep(HEM_Z + 0.04, HEM_Z + 0.08, c.z) * smoothstep(HEM_Z + 0.16, HEM_Z + 0.09, c.z)
        target = lerp(target + blouse, r + 0.012, band)
        radial = Vector((dx, dy, 0)).normalized() if r > 1e-6 else n
        hor = radial * (target - r)
        # Vertical drape folds (noise stretched along z) + small random wrinkles.
        fold = 0.007 * fbm(Vector((c.x * 16, c.y * 16, c.z * 3.5))) * hang
        disp.append(hor + n * (0.004 + fold) + n * 0.002 * fbm(c * 30.0))
    disp = smooth_field(bm, disp, 12, 0.5)
    for k, v in enumerate(bm.verts):
        v.co = info.co[origs[k]] + disp[k]
    # The face selection leaves a stair-stepped hem: snap the open edge to one height.
    for k, v in enumerate(bm.verts):
        if v.is_boundary and info.arm_t(origs[k]) < 0 and info.co[origs[k]].z < HEM_Z + 0.06:
            v.co.z = HEM_Z - 0.012

    # Cloth pin weights: shoulders/neckline held by the skin, hem and forearms free to swing.
    pin = []
    for i in origs:
        t = info.arm_t(i)
        if t >= 0:
            pin.append(lerp(1.0, 0.25, smoothstep(0.15, 0.45, t)) if t < 0.8 else lerp(0.25, 0.85, smoothstep(0.82, CUFF_T, t)))
        else:
            pin.append(smoothstep(1.16, 1.36, info.co[i].z))

    # Rib material on hem and cuffs.
    for f in bm.faces:
        ribs = []
        for v in f.verts:
            i = v[layer]
            t = info.arm_t(i)
            ribs.append((t >= 0 and t > CUFF_T - 0.05) or (t < 0 and info.co[i].z < HEM_Z + 0.05))
        f.material_index = 1 if all(ribs) else 0
        f.smooth = True
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.materials.append(mats["hoodie"])
    obj.data.materials.append(mats["hoodie_rib"])
    # No thigh weights on the hoodie: the hem follows the pelvis, not the legs.
    reweight(obj, {"thigh_l": "pelvis", "thigh_r": "pelvis"})
    group = obj.vertex_groups.new(name="cloth_pin")
    for k, w in enumerate(pin):
        group.add([k], w, "REPLACE")
    finish_cloth(obj, 0.004)
    return obj


def make_collider(body):
    """Untrimmed, skinned copy of the body for the cloth solver (never rendered)."""
    obj = body.copy()
    obj.data = body.data.copy()
    obj.name = obj.data.name = "skater_collider"
    link(obj)
    for mod in list(obj.modifiers):
        if mod.type != "ARMATURE":
            obj.modifiers.remove(mod)
    obj.modifiers.new("Collision", "COLLISION")
    obj.collision.thickness_outer = 0.008
    obj.collision.cloth_friction = 5.0
    obj.hide_render = True
    obj.display_type = "WIRE"
    return obj


def add_cloth(obj, frame_end):
    """Cotton fleece on top of the skinned shell: drapes, folds at the joints, swings in the air."""
    cloth = obj.modifiers.new("Cloth", "CLOTH")
    order = [m.name for m in obj.modifiers]
    obj.modifiers.move(order.index("Cloth"), order.index("Volume") + 1)
    st = cloth.settings
    st.quality = 8
    st.mass = 0.35
    st.air_damping = 1.0
    st.tension_stiffness = st.compression_stiffness = 12.0
    st.shear_stiffness = 6.0
    st.bending_stiffness = 1.5
    st.tension_damping = st.compression_damping = 5.0
    st.vertex_group_mass = "cloth_pin"
    st.pin_stiffness = 1.0
    cs = cloth.collision_settings
    cs.use_collision = True
    cs.distance_min = 0.006
    cs.collision_quality = 3
    cs.use_self_collision = False
    cloth.point_cache.frame_start = 0
    cloth.point_cache.frame_end = frame_end
    return cloth


def reweight(obj, mapping):
    groups = obj.vertex_groups
    for src, dst in mapping.items():
        if src not in groups:
            continue
        g_src = groups[src]
        g_dst = groups.get(dst) or groups.new(name=dst)
        for v in obj.data.vertices:
            for g in v.groups:
                if g.group == g_src.index and g.weight > 0:
                    g_dst.add([v.index], g.weight, "ADD")
        groups.remove(g_src)


def finish_cloth(obj, thickness, subdiv=1):
    # Keeps the cloth volume when the spine/hips bend (plain skinning balloons the belly).
    smooth = obj.modifiers.new("Volume", "CORRECTIVE_SMOOTH")
    smooth.rest_source = "ORCO"
    smooth.iterations = 8
    smooth.smooth_type = "LENGTH_WEIGHTED"
    solid = obj.modifiers.new("Thickness", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 1.0
    solid.use_even_offset = True
    sub = obj.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = subdiv
    sub.render_levels = subdiv
    shade_smooth(obj)


def dress_pants(obj, info):
    """Widen the fitted MakeHuman cargo pants into a loose skate cut, keep its texture and weights."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    disp = []
    for v in bm.verts:
        c = v.co
        if c.z > 0.86:
            disp.append(Vector())
            continue
        side = "l" if c.x >= 0 else "r"
        axis_pt, _ = closest_on_polyline(c, info.leg_line[side])
        radial = c - axis_pt
        radial.z = 0.0
        r = radial.length
        if r < 1e-6:
            disp.append(Vector())
            continue
        wide = 0.100 + 0.008 * smoothstep(0.35, PANTS_HEM_Z, c.z)
        target = max(r, lerp(r, wide, smoothstep(0.86, 0.62, c.z)))
        disp.append(radial.normalized() * (target - r))
    disp = smooth_field(bm, disp, 4, 0.5)
    for v, d in zip(bm.verts, disp):
        v.co += d
    bm.to_mesh(obj.data)
    bm.free()
    smooth = obj.modifiers.new("Volume", "CORRECTIVE_SMOOTH")
    smooth.rest_source = "ORCO"
    smooth.iterations = 10
    smooth.smooth_type = "LENGTH_WEIGHTED"
    sub = obj.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 2
    shade_smooth(obj)
    return obj


def sole_centres(shoes):
    """Centre of each shoe's outsole (rest frame) - the point that stands on the deck."""
    out = {}
    for side, sign in (("l", 1), ("r", -1)):
        pts = [v.co for v in shoes.data.vertices if v.co.x * sign > 0.02]
        bottom = min(p.z for p in pts)
        low = [p for p in pts if p.z < bottom + 0.006]
        out[side] = Vector((sum(p.x for p in low) / len(low), sum(p.y for p in low) / len(low), bottom))
    return out


def ordered_boundary(bm):
    """Vertices of the single open boundary loop of a cut sphere, in walking order."""
    edges = [e for e in bm.edges if e.is_boundary]
    nxt = {}
    for e in edges:
        a, b = e.verts
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    start = edges[0].verts[0]
    loop, prev, cur = [start], None, start
    while True:
        options = [v for v in nxt[cur] if v is not prev]
        if not options or options[0] is start:
            break
        prev, cur = cur, options[0]
        loop.append(cur)
    return loop


def tube_along(bm, points, radius, sides=8, closed=True, up=Vector((0, 0, 1))):
    rings = []
    n = len(points)
    for k, p in enumerate(points):
        tangent = (points[(k + 1) % n] - points[k - 1]) if closed else (points[min(k + 1, n - 1)] - points[max(k - 1, 0)])
        tangent.normalize()
        side = tangent.cross(up)
        if side.length < 1e-4:
            side = tangent.cross(Vector((1, 0, 0)))
        side.normalize()
        normal = side.cross(tangent)
        rings.append([bm.verts.new(p + (side * math.cos(a) + normal * math.sin(a)) * radius)
                      for a in (2 * math.pi * j / sides for j in range(sides))])
    count = n if closed else n - 1
    for k in range(count):
        a, b = rings[k], rings[(k + 1) % n]
        for j in range(sides):
            bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def build_helmet(info, rig, mats):
    """Skate helmet: ABS shell with a rolled rim, vents and a chin strap. Returns (objects, cut_z)."""
    # Above the brow only, so the nose does not stretch the shell forward.
    skull = [info.co[i] for i in range(len(info.co)) if info.dominant[i] == "head" and info.co[i].z > 1.70]
    lo = Vector((min(p.x for p in skull), min(p.y for p in skull), min(p.z for p in skull)))
    hi = Vector((max(p.x for p in skull), max(p.y for p in skull), max(p.z for p in skull)))
    centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2 + 0.008, hi.z - 0.14))
    shell = 0.022
    radii = Vector(((hi.x - lo.x) / 2 + 0.022 + shell, (hi.y - lo.y) / 2 + 0.016 + shell, hi.z - centre.z + 0.012 + shell))

    def cut_z(p):
        """Rim height: just above the brow, down over the ears and the nape."""
        front = clamp((centre.y - p.y) / radii.y, -1, 1)
        return centre.z + 0.012 + 0.040 * front - 0.018 * (1 - abs(front)) - 0.03 * max(-front, 0)

    def surface(direction):
        d = direction.normalized()
        return centre + Vector((d.x * radii.x, d.y * radii.y, d.z * radii.z))

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    for v in bm.verts:
        v.co = surface(v.co)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut_z(v.co)], context="VERTS")
    rim_pts = []
    for v in ordered_boundary(bm):
        outward = Vector(((v.co.x - centre.x) / radii.x ** 2, (v.co.y - centre.y) / radii.y ** 2, (v.co.z - centre.z) / radii.z ** 2)).normalized()
        rim_pts.append(v.co - outward * (shell * 0.5) + Vector((0, 0, 0.002)))
    for f in bm.faces:
        f.smooth = True
    helmet = mesh_object("skater_helmet", bm, [mats["helmet"], mats["liner"]])
    solid = helmet.modifiers.new("Shell", "SOLIDIFY")
    solid.thickness = shell
    solid.offset = -1.0
    solid.material_offset_rim = 1
    solid.use_rim = True
    sub = helmet.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 1

    # Vents: rounded slots through the crown, plus two at the back.
    cutters = bmesh.new()
    vents = [(-0.28, 0.0, 1.0), (0.28, 0.0, 1.0), (-0.32, -0.45, 0.85), (0.32, -0.45, 0.85), (-0.34, 0.45, 0.83),
             (0.34, 0.45, 0.83), (0.0, -0.62, 0.78), (-0.45, 0.78, 0.45), (0.45, 0.78, 0.45)]
    for vx, vy, vz in vents:
        d = Vector((vx, vy, vz)).normalized()
        p = surface(d)
        normal = Vector((d.x / radii.x, d.y / radii.y, d.z / radii.z)).normalized()
        along = Vector((0, 1, 0)) - normal * normal.y
        along.normalize()
        across = normal.cross(along)
        geom = bmesh.ops.create_uvsphere(cutters, u_segments=16, v_segments=8, radius=1.0)
        for v in geom["verts"]:
            local = v.co.copy()
            v.co = p + along * local.x * 0.022 + across * local.y * 0.008 + normal * local.z * 0.05
    cutter = mesh_object("skater_helmet_vents", cutters)
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    boolean = helmet.modifiers.new("Vents", "BOOLEAN")
    boolean.operation = "DIFFERENCE"
    boolean.object = cutter
    boolean.solver = "EXACT"

    # Rolled rim: a bead running round the cut edge, slightly proud of the shell.
    bm_rim = bmesh.new()
    tube_along(bm_rim, rim_pts, shell * 0.62, sides=10)
    for f in bm_rim.faces:
        f.smooth = True
    rim = mesh_object("skater_helmet_rim", bm_rim, [mats["helmet_rim"]])

    # Chin strap: rim in front of the ear -> under the jaw corner -> under the chin, both sides.
    head = [info.co[i] for i in range(len(info.co)) if info.dominant[i] in ("head", "neck_01")]
    from mathutils.kdtree import KDTree
    tree = KDTree(len(head))
    for k, p in enumerate(head):
        tree.insert(p, k)
    tree.balance()
    face = [info.co[i] for i in range(len(info.co))
            if info.dominant[i] == "head" and info.co[i].y < centre.y - 0.05 and abs(info.co[i].x) < 0.015]
    chin = min(face, key=lambda p: p.z)
    jaw_band = [p for p in head if chin.z + 0.02 < p.z < chin.z + 0.05 and p.y < centre.y + 0.01]
    straps = bmesh.new()
    for sign in (1, -1):
        jaw = max(jaw_band, key=lambda p: p.x * sign)
        anchor_dir = Vector((sign * 1.0, -0.25, 0.0))
        anchor = surface(anchor_dir)
        anchor.z = cut_z(anchor) + 0.006
        under = Vector((chin.x + sign * 0.035, chin.y + 0.03, chin.z - 0.012))
        mid = Vector((0.0, chin.y + 0.035, chin.z - 0.016))
        control = [anchor, jaw + Vector((sign * 0.004, -0.005, -0.01)), under, mid]
        path = []
        for a, b in zip(control, control[1:]):
            for k in range(8):
                path.append(a.lerp(b, k / 8))
        path.append(control[-1])
        clear = []
        for p in path:
            q, _, dist = tree.find(p)
            if dist < 0.007:
                p = q + (p - q).normalized() * 0.007
            clear.append(p)
        tube_along(straps, clear, 0.0032, sides=6, closed=False, up=Vector((0, 1, 0)))
    bevel_box(straps, (chin.x + 0.03, chin.y + 0.03, chin.z - 0.014), (0.022, 0.012, 0.006))  # buckle
    strap = mesh_object("skater_helmet_strap", straps, [mats["liner"]])
    shade_smooth(strap)

    for obj in (helmet, cutter, rim, strap):
        parent_to_bone(obj, rig, "head")
    return [helmet, rim, strap], cut_z


def trim_hair(hair, cut_z):
    """Keep only the hair that shows below the helmet rim (nape and sides)."""
    bm = bmesh.new()
    bm.from_mesh(hair.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > cut_z(v.co) + 0.004], context="VERTS")
    bm.to_mesh(hair.data)
    bm.free()


def build_hood_and_collar(info, rig, mats):
    neck = [info.co[i] for i in range(len(info.co)) if NECKLINE_Z - 0.02 < info.co[i].z < NECKLINE_Z + 0.02 and info.arm_t(i) < 0]
    neck_c = sum(neck, Vector()) / len(neck)
    neck_r = sum(math.hypot(p.x - neck_c.x, p.y - neck_c.y) for p in neck) / len(neck)
    back = [info.co[i] for i in range(len(info.co)) if 1.30 < info.co[i].z < 1.42 and abs(info.co[i].x) < 0.05]
    back_y = max(p.y for p in back)

    # Collar: a thick ring hugging the neck, lower at the front, standing up at the back.
    bm = bmesh.new()
    seg_u, seg_v = 48, 10
    minor = 0.028
    grid = []
    for a in range(seg_u):
        phi = 2 * math.pi * a / seg_u
        row = []
        for b in range(seg_v):
            th = 2 * math.pi * b / seg_v
            radial = Vector((math.cos(phi), math.sin(phi), 0))
            front = -math.sin(phi)  # rest frame: -Y is the front
            lift = 0.03 * max(-front, 0) - 0.03 * max(front, 0)
            centre = Vector((neck_c.x, neck_c.y, NECKLINE_Z - 0.008 + lift)) + radial * (neck_r + 0.024)
            p = centre + radial * (minor * math.cos(th)) + Vector((0, 0, minor * 0.9 * math.sin(th)))
            p += radial * 0.004 * noise.noise(p * 40)
            row.append(bm.verts.new(p))
        grid.append(row)
    for a in range(seg_u):
        for b in range(seg_v):
            bm.faces.new((grid[a][b], grid[(a + 1) % seg_u][b], grid[(a + 1) % seg_u][(b + 1) % seg_v], grid[a][(b + 1) % seg_v]))

    # Hood down: an open fabric pouch hanging from the back of the collar. Built as a bowl
    # (half ellipsoid) whose opening faces up towards the neck; Solidify gives it a visible lip.
    hood = bmesh.new()
    sphere = bmesh.ops.create_uvsphere(hood, u_segments=40, v_segments=24, radius=1.0)
    bmesh.ops.delete(hood, geom=[v for v in sphere["verts"] if v.co.z > 0.35 - 0.25 * v.co.y], context="VERTS")
    top = NECKLINE_Z - 0.01
    for v in hood.verts:
        x, y, z = v.co
        taper = 0.5 + 0.5 * smoothstep(-1.0, 0.2, z)          # pointed tip at the bottom
        p = Vector((x * 0.16 * taper, y * 0.06, z * 0.15))
        p.y -= 0.035 * (p.x / 0.16) ** 2                       # wraps round the shoulders
        p.y += 0.02 * smoothstep(-0.15, 0.1, p.z)              # lip leans off the back
        p += Vector((0.0, 0.007, 0.0)) * fbm(p * 26.0)          # fleece folds
        p.z -= 0.012 * math.exp(-(p.x / 0.03) ** 2) * smoothstep(0.0, 0.1, p.z)  # centre seam sag
        v.co = Vector((0.0, back_y + 0.05, top - 0.12)) + p
    for f in hood.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(hood, faces=hood.faces)
    hood_obj = mesh_object("skater_hood", hood, [mats["hoodie"]])
    solid = hood_obj.modifiers.new("Thickness", "SOLIDIFY")
    solid.thickness = 0.009
    solid.offset = -1.0
    sub = hood_obj.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 1
    for f in bm.faces:
        f.smooth = True
    collar = mesh_object("skater_collar", bm, [mats["hoodie_rib"]])
    sub = collar.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 1
    for obj in (hood_obj, collar):
        group = obj.vertex_groups.new(name="spine_03")
        group.add(range(len(obj.data.vertices)), 1.0, "REPLACE")
        neck_group = obj.vertex_groups.new(name="neck_01")
        for v in obj.data.vertices:
            w = 0.35 * smoothstep(NECKLINE_Z - 0.05, NECKLINE_Z + 0.02, v.co.z)
            neck_group.add([v.index], w, "REPLACE")
            group.add([v.index], 1.0 - w, "REPLACE")
        obj.parent = rig
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        obj.modifiers.move(obj.modifiers.find("Armature"), 0)
    return [hood_obj, collar]


# --------------------------------------------------------------------------------------------
# Board
# --------------------------------------------------------------------------------------------

def deck_half_width(y):
    end = DECK_LENGTH / 2 - DECK_WIDTH / 2
    a = abs(y)
    if a <= end:
        return DECK_WIDTH / 2
    u = clamp((a - end) / (DECK_WIDTH / 2), 0, 0.999)
    return DECK_WIDTH / 2 * math.sqrt(1 - u * u)


def kick_rise(y):
    d = abs(y) - KICK_START
    if d <= 0:
        return 0.0
    angle = NOSE_ANGLE if y > 0 else TAIL_ANGLE
    if d < KICK_BLEND:
        return math.tan(angle) * d * d / (2 * KICK_BLEND)
    return math.tan(angle) * (d - KICK_BLEND / 2)


def deck_top_z(x, y):
    concave = CONCAVE_DEPTH * (x / (DECK_WIDTH / 2)) ** 2 * (1 - smoothstep(KICK_START, KICK_START + 0.08, abs(y)))
    return DECK_TOP + concave + kick_rise(y)


def build_deck(mats):
    bm = bmesh.new()
    rows, cols = 120, 18
    grid = []
    half = DECK_LENGTH / 2 - 0.0005
    for r in range(rows + 1):
        u = -1 + 2 * r / rows
        y = half * math.sin(u * math.pi / 2)  # denser rows near nose and tail
        w = max(deck_half_width(y), 0.004)
        row = []
        for c in range(cols + 1):
            x = w * (-1 + 2 * c / cols)
            row.append(bm.verts.new((x, y, deck_top_z(x, y))))
        grid.append(row)
    for r in range(rows):
        for c in range(cols):
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    obj = mesh_object("board_deck", bm, [mats["grip"], mats["deck_bottom"], mats["deck_plies"]])
    solid = obj.modifiers.new("Plies", "SOLIDIFY")
    solid.thickness = DECK_THICKNESS
    solid.offset = -1.0
    solid.use_even_offset = True
    solid.material_offset = 1
    solid.material_offset_rim = 2
    bevel = obj.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.0025
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.harden_normals = True
    return obj


def bevel_box(bm, centre, size, matrix=None):
    geom = bmesh.ops.create_cube(bm, size=1.0)
    verts = geom["verts"]
    for v in verts:
        p = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        v.co = (matrix @ p if matrix else p) + Vector(centre)
    return verts


def cylinder_x(bm, centre, radius, length, segments=24):
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=length)
    m = rot("Y", math.pi / 2)
    for v in geom["verts"]:
        v.co = m @ v.co + Vector(centre)
    return geom["verts"]


def cylinder_z(bm, centre, radius, length, segments=16):
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=length)
    for v in geom["verts"]:
        v.co = v.co + Vector(centre)
    return geom["verts"]


def build_truck(mats, y_axle, name):
    sign = 1 if y_axle > 0 else -1  # kingpin leans towards the board centre
    bm_alu = bmesh.new()
    # Baseplate under the deck.
    bevel_box(bm_alu, (0, y_axle - sign * 0.008, DECK_BOTTOM - 0.004), (0.064, 0.088, 0.008))
    # Pivot cup / kingpin housing.
    tilt = rot("X", sign * math.radians(40))
    bevel_box(bm_alu, (0, y_axle - sign * 0.022, DECK_BOTTOM - 0.024), (0.03, 0.022, 0.036), tilt)
    # Hanger: tapered beam around the axle plus the body reaching up to the bushings.
    bevel_box(bm_alu, (0, y_axle, WHEEL_RADIUS + 0.006), (0.13, 0.028, 0.026))
    bevel_box(bm_alu, (0, y_axle - sign * 0.008, WHEEL_RADIUS + 0.022), (0.05, 0.032, 0.03), tilt)
    alu = mesh_object(name + "_hanger", bm_alu, [mats["aluminium"]])
    bev = alu.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.004
    bev.segments = 3
    bev.harden_normals = True
    shade_smooth(alu)

    bm_steel = bmesh.new()
    cylinder_x(bm_steel, (0, y_axle, WHEEL_RADIUS), 0.004, AXLE_HALF * 2)
    for sx in (-1, 1):
        cylinder_x(bm_steel, (sx * (AXLE_HALF - 0.003), y_axle, WHEEL_RADIUS), 0.0065, 0.006, 6)  # axle nuts
    # Kingpin + nut, and the four mounting bolt heads on the grip side.
    kp = bmesh.ops.create_cone(bm_steel, cap_ends=True, segments=12, radius1=0.005, radius2=0.005, depth=0.05)
    for v in kp["verts"]:
        v.co = tilt @ v.co + Vector((0, y_axle - sign * 0.02, DECK_BOTTOM - 0.03))
    for bx in (-0.02, 0.02):
        for by in (-0.027, 0.027):
            y = y_axle - sign * 0.008 + by
            cylinder_z(bm_steel, (bx, y, deck_top_z(bx, y) + 0.0008), 0.0045, 0.002, 12)
    steel = mesh_object(name + "_steel", bm_steel, [mats["steel"]])
    shade_smooth(steel)

    bm_bush = bmesh.new()
    for dz in (-0.012, 0.004):
        b = bmesh.ops.create_cone(bm_bush, cap_ends=True, segments=20, radius1=0.014, radius2=0.013, depth=0.011)
        for v in b["verts"]:
            v.co = tilt @ (v.co + Vector((0, 0, dz))) + Vector((0, y_axle - sign * 0.02, DECK_BOTTOM - 0.03))
    bush = mesh_object(name + "_bushings", bm_bush, [mats["rubber"]])
    shade_smooth(bush)
    return [alu, steel, bush]


def build_wheel(mats, name, centre):
    """Lathe profile around local X; origin at the axle so rotation_euler.x spins it."""
    half = WHEEL_WIDTH / 2
    profile = [(-half, 0.0105), (-half, 0.021), (-half + 0.0012, 0.0245), (-half + 0.0045, 0.0262),
               (-0.008, WHEEL_RADIUS), (0.008, WHEEL_RADIUS), (half - 0.0045, 0.0262), (half - 0.0012, 0.0245),
               (half, 0.021), (half, 0.0105)]
    bm = bmesh.new()
    steps = 48
    rings = []
    for s in range(steps):
        a = 2 * math.pi * s / steps
        rings.append([bm.verts.new((x, r * math.cos(a), r * math.sin(a))) for x, r in profile])
    for s in range(steps):
        a, b = rings[s], rings[(s + 1) % steps]
        for k in range(len(profile) - 1):
            f = bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
            f.material_index = 1 if 4 <= k <= 4 else 0
            f.smooth = True
        f = bm.faces.new((a[-1], a[0], b[0], b[-1]))  # bore
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    wheel = mesh_object(name, bm, [mats["wheel"], mats["wheel_tread"]])
    # Bearings: steel shields with a black seal ring, set just inside each face.
    bm_b = bmesh.new()
    for sx in (-1, 1):
        cylinder_x(bm_b, (sx * (half - 0.0035), 0, 0), 0.0108, 0.006, 32)
    bearing = mesh_object(name + "_bearings", bm_b, [mats["steel"]])
    shade_smooth(bearing)
    for obj in (wheel, bearing):
        obj.location = centre
    bearing.parent = wheel
    bearing.location = (0, 0, 0)
    return wheel, bearing


def build_board(rig, mats):
    parts = [build_deck(mats)]
    wheels = []
    for y_axle, tag in ((WHEELBASE / 2, "front"), (-WHEELBASE / 2, "rear")):
        parts += build_truck(mats, y_axle, "board_truck_" + tag)
        for sx, side in ((-1, "r"), (1, "l")):
            x = sx * (AXLE_HALF - WHEEL_WIDTH / 2 - 0.005)
            wheel, bearing = build_wheel(mats, "board_wheel_%s_%s" % (tag, side), (x, y_axle, WHEEL_RADIUS))
            wheels.append(wheel)
    for obj in parts + wheels:
        parent_to_bone(obj, rig, "board")
    return parts, wheels


# --------------------------------------------------------------------------------------------
# Rig extras: board bone, IK foot targets, knee poles
# --------------------------------------------------------------------------------------------

def extend_rig(rig):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    board = eb.new("board")
    board.head, board.tail, board.roll = (0, 0, 0), (0, 0.25, 0), 0.0
    for s in "lr":
        foot = eb["foot_" + s]
        ik = eb.new("ik_foot_" + s)
        ik.head, ik.tail, ik.roll = foot.head.copy(), foot.tail.copy(), foot.roll
        knee = eb["calf_" + s].head.copy()
        pole = eb.new("pole_knee_" + s)
        pole.head = knee + Vector((0, -0.5, 0))
        pole.tail = pole.head + Vector((0, -0.05, 0))
    for name in ("board", "ik_foot_l", "ik_foot_r", "pole_knee_l", "pole_knee_r"):
        eb[name].use_deform = False
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for s in "lr":
        ik = rig.pose.bones["calf_" + s].constraints.new("IK")
        ik.target, ik.subtarget = rig, "ik_foot_" + s
        ik.pole_target, ik.pole_subtarget = rig, "pole_knee_" + s
        ik.chain_count = 2
        ik.use_tail = True
        cr = rig.pose.bones["foot_" + s].constraints.new("COPY_ROTATION")
        cr.target, cr.subtarget = rig, "ik_foot_" + s
    bpy.ops.object.mode_set(mode="OBJECT")


# --------------------------------------------------------------------------------------------
# Choreography: everything is a function of t, evaluated in armature space (+Y = travel).
# --------------------------------------------------------------------------------------------

ARM_LAG = 0.08          # s, time constant of the arms' spring (~2.5 frames behind the body)
HEAD_LAG = 0.07


def straight_path(s):
    """Default trajectory: straight along +Y. Returns (x, y, heading)."""
    return 0.0, s, 0.0


class Motion:
    def __init__(self, rig, info, soles, path=straight_path):
        self.rig = rig
        self.path = path
        bones = rig.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        depth = lambda b: 0 if b.parent is None else 1 + depth(b.parent)
        self.order = [b.name for b in sorted(bones, key=depth)]
        self.leg_length = {s: bones["thigh_" + s].length + bones["calf_" + s].length for s in "lr"}
        # Ankle relative to the centre of the shoe's outsole (rest frame).
        self.ankle_from_sole = {s: bones["foot_" + s].head_local - soles[s] for s in "lr"}
        self.u0 = {s: (bones["upperarm_" + s].tail_local - bones["upperarm_" + s].head_local).normalized() for s in "lr"}
        self.f0 = {s: (bones["lowerarm_" + s].tail_local - bones["lowerarm_" + s].head_local).normalized() for s in "lr"}
        self.knuckle_axis = {}
        for s in "lr":
            axis = (bones["index_01_" + s].head_local - bones["pinky_01_" + s].head_local).normalized()
            tip = bones["middle_03_" + s].tail_local - bones["middle_01_" + s].head_local
            moved = rot(axis, 0.5) @ tip - tip
            toward_body = -1 if s == "l" else 1  # palms face the thighs in the rest pose
            self.knuckle_axis[s] = axis if moved.x * toward_body > 0 else -axis
        self.speed_table = self._integrate_speed()
        self.strike_angle = self._tail_strike_angle()
        self.lag_table, self.lag_dt = self._secondary_motion()

    def place(self, t):
        """World placement of the armature: (location, heading) along the path."""
        x, y, heading = self.path(self.distance(t))
        return Vector((x, y, 0.0)), heading

    def _secondary_motion(self):
        """Arms and head follow the body through critically damped springs (inertia, ~2-3 frames).

        The head also nods with the pelvis' vertical acceleration (pop, landing)."""
        dt = 1 / 240
        steps = int(DURATION / dt) + 2
        def springs(t):
            arms = self.arm_targets(t)
            return [arms["l"][0], arms["l"][1], arms["r"][0], arms["r"][1]]
        pos = springs(0.0)
        vel = [Vector() for _ in pos]
        nod, nod_vel = 0.0, 0.0
        table = []
        for k in range(steps):
            t = k * dt
            target = springs(t)
            w = 1.0 / ARM_LAG
            for i in range(4):
                acc = (target[i] - pos[i]) * w * w - vel[i] * 2 * w
                vel[i] = vel[i] + acc * dt
                pos[i] = pos[i] + vel[i] * dt
            accel_z = (self.pelvis_height(t + dt) - 2 * self.pelvis_height(t) + self.pelvis_height(t - dt)) / (dt * dt)
            nod_target = clamp(-accel_z * 0.004, -0.25, 0.25)  # radians, chin drops on landing
            wh = 1.0 / HEAD_LAG
            nod_vel += ((nod_target - nod) * wh * wh - nod_vel * 2 * wh) * dt
            nod += nod_vel * dt
            table.append(([p.normalized() for p in pos], nod))
        return table, dt

    def lagged(self, t):
        k = clamp(t / self.lag_dt, 0, len(self.lag_table) - 2)
        i = int(k)
        u = k - i
        (a, na), (b, nb) = self.lag_table[i], self.lag_table[i + 1]
        dirs = [pa.lerp(pb, u).normalized() for pa, pb in zip(a, b)]
        return {"l": (dirs[0], dirs[1]), "r": (dirs[2], dirs[3])}, lerp(na, nb, u)

    # --- travel -------------------------------------------------------------------------
    def speed(self, t):
        push = smoothstep(TIMELINE["push_plant"], TIMELINE["push_release"], t) * SPEED_PUSH_GAIN
        return SPEED_START + push - ROLLING_DECEL * t

    def _integrate_speed(self):
        dt = 1 / 600
        table, s = [0.0], 0.0
        for k in range(int(DURATION / dt) + 10):
            s += self.speed(k * dt + dt / 2) * dt
            table.append(s)
        return table, dt

    def distance(self, t):
        table, dt = self.speed_table
        k = clamp(t / dt, 0, len(table) - 2)
        i = int(k)
        return lerp(table[i], table[i + 1], k - i)

    # --- board --------------------------------------------------------------------------
    def _tail_strike_angle(self):
        tip_y = -DECK_LENGTH / 2 + 0.01
        tip = Vector((0, tip_y, deck_top_z(0, tip_y) - DECK_THICKNESS))
        pivot = Vector((0, -WHEELBASE / 2, 0))
        rel = tip - pivot
        return math.atan2(rel.z, -rel.y)

    def board_matrix(self, t):
        T = TIMELINE
        pivot = Vector((0, -WHEELBASE / 2, 0))
        if t < T["pop"]:
            return Matrix.Identity(4)
        if t < T["strike"]:
            u = (t - T["pop"]) / (T["strike"] - T["pop"])
            pitch = self.strike_angle * u * u  # the tail is slammed: accelerating snap
            R = rot("X", pitch).to_4x4()
            return Matrix.Translation(pivot) @ R @ Matrix.Translation(-pivot)
        ts = self.strike_angle
        strike_origin = pivot - rot("X", ts) @ pivot
        if t < T["land"]:
            pitch = track(t, [(T["strike"], ts), (T["strike"] + 0.05, ts * 0.92), (T["level"], 0.0),
                              (T["apex"] + 0.08, math.radians(-2.0)), (T["land"], 0.0)])
            if t < T["apex"]:
                h = hermite(t, T["strike"], strike_origin.z, 2.4, T["apex"], 0.50, 0.0)
            else:
                h = hermite(t, T["apex"], 0.50, 0.0, T["land"], 0.0, -2.6)
            y = track(t, [(T["strike"], strike_origin.y), (T["level"], 0.0)])
            return Matrix.Translation((0, y, h)) @ rot("X", pitch).to_4x4()
        return Matrix.Identity(4)

    # --- body ---------------------------------------------------------------------------
    def pelvis_height(self, t):
        T = TIMELINE
        ride, crouch, absorb = 0.97, 0.78, 0.73
        takeoff_z, v0 = 0.93, GRAVITY * (T["apex"] - T["takeoff"])
        if t < T["push_lift"]:
            return ride
        if t < T["stance_set"]:
            return track(t, [(T["push_lift"], ride), (T["push_plant"], 0.85), (T["push_release"], 0.80),
                             (T["push_return"], 0.95), (T["stance_set"], ride)])
        if t < T["crouch_low"]:
            return track(t, [(T["stance_set"], ride), (T["crouch_low"], crouch)])
        if t < T["takeoff"]:
            return hermite(t, T["crouch_low"], crouch, 0.0, T["takeoff"], takeoff_z, v0)
        if t < T["land"]:
            dt = t - T["takeoff"]
            return takeoff_z + v0 * dt - 0.5 * GRAVITY * dt * dt
        land_dt = T["land"] - T["takeoff"]
        z_land = takeoff_z + v0 * land_dt - 0.5 * GRAVITY * land_dt ** 2
        v_land = v0 - GRAVITY * land_dt
        if t < T["absorb_low"]:
            return hermite(t, T["land"], z_land, v_land, T["absorb_low"], absorb, 0.0)
        return hermite(t, T["absorb_low"], absorb, 0.0, T["recover"], ride, 0.0) if t < T["recover"] else ride

    def body_yaw(self, t):
        T = TIMELINE
        stance, push = math.radians(92), math.radians(162)
        return track(t, [(T["push_lift"] - 0.25, math.radians(120)), (T["push_lift"], push), (T["push_release"] + 0.06, push),
                         (T["stance_set"], stance)])

    def crouch_amount(self, t):
        """0 riding, 1 deepest bend; drives hip tilt and trunk lean."""
        T = TIMELINE
        return track(t, [(T["push_lift"], 0.15), (T["push_plant"], 0.7), (T["push_release"], 0.8), (T["push_return"], 0.25),
                         (T["stance_set"], 0.15), (T["crouch_low"], 1.0), (T["takeoff"], 0.35), (T["apex"], 0.75),
                         (T["land"], 0.55), (T["absorb_low"], 1.0), (T["recover"], 0.15)])

    def arm_targets(self, t):
        """Upper-arm and forearm directions in the rest body frame (-Y front, +X left).

        Balance arms: 30-45 degrees off the body, elbows bent, never a T-pose."""
        T = TIMELINE
        relaxed = {"l": ((0.35, 0.05, -0.94), (0.25, -0.45, -0.86)), "r": ((-0.35, 0.05, -0.94), (-0.25, -0.45, -0.86))}
        push = {"l": ((0.25, -0.45, -0.86), (0.2, -0.85, -0.5)), "r": ((-0.3, 0.45, -0.84), (-0.25, 0.2, -0.95))}
        crouch = {"l": ((0.45, -0.3, -0.84), (0.3, -0.85, -0.45)), "r": ((-0.4, 0.3, -0.87), (-0.35, -0.35, -0.87))}
        air = {"l": ((0.55, -0.25, -0.80), (0.45, -0.80, -0.20)), "r": ((-0.55, 0.10, -0.83), (-0.50, -0.65, -0.45))}
        land = {"l": ((0.60, -0.35, -0.72), (0.40, -0.85, -0.30)), "r": ((-0.60, 0.05, -0.80), (-0.50, -0.60, -0.60))}
        keys = [(T["push_lift"] - 0.2, relaxed), (T["push_plant"], push), (T["push_return"], relaxed), (T["stance_set"] + 0.1, relaxed),
                (T["crouch_low"], crouch), (T["strike"] + 0.06, air), (T["apex"] + 0.1, air), (T["absorb_low"], land),
                (T["recover"] + 0.3, relaxed)]
        out = {}
        for s in "lr":
            up = track(t, [(k, Vector(v[s][0]).normalized()) for k, v in keys]).normalized()
            fo = track(t, [(k, Vector(v[s][1]).normalized()) for k, v in keys]).normalized()
            out[s] = (up, fo)
        return out

    def foot_on_board(self, side, t):
        """(board-local sole centre x, y, foot yaw) while the foot stands on the deck."""
        T = TIMELINE
        if side == "l":  # front foot
            y = track(t, [(T["push_lift"], 0.15), (T["stance_set"], 0.165), (T["pop"], 0.165), (T["strike"] + 0.12, 0.29),
                          (T["apex"] + 0.05, 0.25), (T["land"] - 0.02, 0.17)])
            yaw = track(t, [(T["push_lift"] - 0.2, math.radians(150)), (T["push_lift"], math.radians(172)),
                            (T["push_release"] + 0.1, math.radians(172)), (T["stance_set"], math.radians(112)),
                            (T["pop"], math.radians(112)), (T["strike"] + 0.1, math.radians(100)), (T["land"], math.radians(110))])
            return 0.005, y, yaw
        return 0.0, -0.255, math.radians(track(t, [(T["push_return"] - 0.1, 135.0), (T["push_return"], 90.0)]))

    def sole_on_deck(self, x, y):
        """Height and pitch of a flat sole resting across the deck around y (handles the kick)."""
        ys = [y - 0.045 + 0.009 * k for k in range(11)]
        zs = [deck_top_z(x, yy) for yy in ys]
        n = len(ys)
        my, mz = sum(ys) / n, sum(zs) / n
        slope = sum((a - my) * (b - mz) for a, b in zip(ys, zs)) / sum((a - my) ** 2 for a in ys)
        lift = max(z - (mz + slope * (yy - my)) for yy, z in zip(ys, zs))
        return mz + slope * (y - my) + lift + 0.001, math.atan(slope)

    def foot_target(self, side, t, board):
        """Ankle position and rotation delta (armature space) for the IK target."""
        T = TIMELINE
        on_board = self._foot_board_pose(side, t, board)
        if side == "l" or not (T["push_lift"] < t < T["push_return"]):
            return on_board
        # Rear foot leaves the tail, plants on the asphalt (world-fixed), swings back.
        s_plant = self.distance(T["push_plant"])
        plant_world = Vector((0.20, s_plant + 0.02, 0.0))
        yaw_ground = math.radians(172)
        def ground_pose(tt):
            contact = plant_world - Vector((0, self.distance(tt), 0))
            R = rot("Z", yaw_ground)
            return contact + R @ self.ankle_from_sole[side], R
        if t < T["push_plant"]:
            a_pos, a_rot = self._foot_board_pose(side, T["push_lift"], board)
            b_pos, b_rot = ground_pose(T["push_plant"])
            u = smoother((t - T["push_lift"]) / (T["push_plant"] - T["push_lift"]))
            arc = Vector((0, 0, 0.09 * math.sin(math.pi * u)))
            return a_pos.lerp(b_pos, u) + arc, a_rot.to_quaternion().slerp(b_rot.to_quaternion(), u).to_matrix()
        if t < T["push_release"]:
            return ground_pose(t)
        a_pos, a_rot = ground_pose(T["push_release"])
        b_pos, b_rot = self._foot_board_pose(side, T["push_return"], board)
        u = smoother((t - T["push_release"]) / (T["push_return"] - T["push_release"]))
        arc = Vector((0, 0, 0.14 * math.sin(math.pi * u)))
        return a_pos.lerp(b_pos, u) + arc, a_rot.to_quaternion().slerp(b_rot.to_quaternion(), u).to_matrix()

    def _foot_board_pose(self, side, t, board):
        x, y, yaw = self.foot_on_board(side, t)
        z, pitch = self.sole_on_deck(x, y)
        B = board.to_3x3()
        R = B @ rot("X", pitch) @ rot("Z", yaw)
        contact = board @ Vector((x, y, z))
        return contact + R @ self.ankle_from_sole[side], R

    def pose(self, t):
        """Armature-space pose: per-bone rotation deltas W and driven head positions."""
        T = TIMELINE
        board = self.board_matrix(t)
        yaw = self.body_yaw(t)
        bend = self.crouch_amount(t)
        Y = rot("Z", yaw)
        forward = Y @ Vector((0, -1, 0))  # body front in armature space

        feet = {s: self.foot_target(s, t, board) for s in "lr"}
        z = self.pelvis_height(t)
        mid = (feet["l"][0] + feet["r"][0]) / 2
        pelvis_head = Vector((mid.x, mid.y, z)) - forward * (0.05 * bend) + Vector((0, -0.01, 0))
        if T["push_lift"] < t < T["push_return"]:
            # Weight stays over the front foot while the rear leg pushes.
            front = feet["l"][0]
            w = smoothstep(T["push_lift"], T["push_plant"], t) * (1 - smoothstep(T["push_release"], T["push_return"], t))
            pelvis_head = pelvis_head.lerp(Vector((front.x + 0.06, front.y - 0.10, z)), 0.8 * w)

        W = {"Root": Matrix.Identity(3)}
        lean = math.radians(8 + 22 * bend)
        W["pelvis"] = Y @ rot("X", math.radians(4 + 16 * bend))
        twist = math.radians(6) * smoothstep(TIMELINE["stance_set"] - 0.2, TIMELINE["stance_set"], t)
        W["spine_01"] = W["pelvis"] @ rot("X", lean * 0.25 - math.radians(4 + 16 * bend) * 0.5) @ rot("Z", twist * 0.3)
        W["spine_02"] = W["spine_01"] @ rot("X", lean * 0.3) @ rot("Z", twist * 0.3)
        W["spine_03"] = W["spine_02"] @ rot("X", lean * 0.3) @ rot("Z", twist * 0.4)
        # Head looks down the road (+Y in armature space) whatever the body yaw.
        look = clamp(math.radians(180) - yaw - twist, -math.radians(80), math.radians(80))
        arms, nod = self.lagged(t)
        W["neck_01"] = W["spine_03"] @ rot("Z", look * 0.45) @ rot("X", -lean * 0.35 + nod * 0.4)
        W["head"] = W["neck_01"] @ rot("Z", look * 0.55) @ rot("X", -lean * 0.3 + math.radians(12) + nod * 0.6)
        for s in "lr":
            W["clavicle_" + s] = W["spine_03"]
            up, fo = arms[s]
            W["upperarm_" + s] = W["clavicle_" + s] @ aim(self.u0[s], up)
            W["lowerarm_" + s] = W["clavicle_" + s] @ aim(self.f0[s], fo)
            W["hand_" + s] = W["lowerarm_" + s] @ rot(self.knuckle_axis[s], math.radians(-8))
            axis = self.knuckle_axis[s]
            # Relaxed half-closed hand: curl grows from index to pinky.
            for finger, curl in (("index", 30), ("middle", 36), ("ring", 42), ("pinky", 48)):
                total = 0.0
                for seg, share in (("01", 1.0), ("02", 1.3), ("03", 0.9)):
                    total += math.radians(curl * share)
                    W["%s_%s_%s" % (finger, seg, s)] = W["hand_" + s] @ rot(axis, total)
            total = 0.0
            for seg, curl in (("01", 8), ("02", 14), ("03", 14)):
                total += math.radians(curl)
                W["thumb_%s_%s" % (seg, s)] = W["hand_" + s] @ rot(axis, total)
        heads = {"pelvis": pelvis_head, "board": board.to_translation()}
        W["board"] = board.to_3x3()
        for s in "lr":
            W["ik_foot_" + s] = feet[s][1]
            heads["ik_foot_" + s] = feet[s][0]
            # Knees point over the toes: pole in front of the knee, along the body's front.
            hip = pelvis_head + Y @ Vector(((0.11 if s == "l" else -0.11), 0, -0.02))
            ankle = feet[s][0]
            foot_dir = feet[s][1] @ Vector((0, -1, 0))
            heads["pole_knee_" + s] = (hip + ankle) / 2 + (forward * 0.6 + foot_dir * 0.4).normalized() * 0.6
            W["pole_knee_" + s] = Matrix.Identity(3)
        return W, heads, board, feet, pelvis_head

    def solve(self, W, heads):
        """Forward kinematics -> armature-space matrices -> local basis per bone."""
        P, basis = {}, {}
        for name in self.order:
            if name not in W and name not in heads:
                continue
            L = self.rest[name]
            par = self.parent[name]
            if name in heads:
                head = heads[name]
            elif par in P:
                head = (P[par] @ self.rest[par].inverted() @ L).to_translation()
            else:
                head = L.to_translation()
            rot3 = W.get(name, Matrix.Identity(3)) @ L.to_3x3()
            P[name] = Matrix.Translation(head) @ rot3.to_4x4()
            if par is None:
                basis[name] = L.inverted() @ P[name]
            else:
                parent_matrix = P.get(par, self.rest[par])
                basis[name] = (parent_matrix @ self.rest[par].inverted() @ L).inverted() @ P[name]
        return P, basis


def animate(rig, motion, wheels, scene):
    frames = range(0, int(DURATION * FPS) + 1)
    previous = {}
    report = {"l": 0.0, "r": 0.0}
    worst = {"l": 0.0, "r": 0.0}
    for frame in frames:
        t = frame / FPS
        W, heads, board, feet, pelvis = motion.pose(t)
        _, basis = motion.solve(W, heads)
        for name, m in basis.items():
            pb = rig.pose.bones[name]
            loc, q, _ = m.decompose()
            if name in previous and previous[name].dot(q) < 0:
                q.negate()
            previous[name] = q
            pb.location = loc
            pb.rotation_quaternion = q
            pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        location, heading = motion.place(t)
        rig.location = location
        rig.rotation_euler = (0.0, 0.0, heading)
        rig.keyframe_insert("location", frame=frame)
        rig.keyframe_insert("rotation_euler", frame=frame)
        spin = -motion.distance(t) / WHEEL_RADIUS
        for wheel in wheels:
            wheel.rotation_euler.x = spin
            wheel.keyframe_insert("rotation_euler", index=0, frame=frame)
        for s in "lr":
            hip = pelvis + rot("Z", motion.body_yaw(t)) @ Vector(((0.11 if s == "l" else -0.11), 0, -0.006))
            stretch = (feet[s][0] - hip).length / motion.leg_length[s]
            if stretch > report[s]:
                report[s], worst[s] = stretch, t
    for action_owner in [rig] + wheels:
        anim = action_owner.animation_data
        if anim and anim.action:
            for fc in iter_fcurves(anim.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
    print("LEG_STRETCH_MAX", {k: (round(v, 3), round(worst[k], 2)) for k, v in report.items()})
    return report


def iter_fcurves(action):
    if hasattr(action, "fcurves") and len(getattr(action, "fcurves", [])):
        yield from action.fcurves
        return
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def calibrate_pole_angle(rig, motion):
    """Pick the IK pole angle that makes the knee point at the pole bone."""
    scene = bpy.context.scene
    scene.frame_set(int(2.2 * FPS))
    best = {}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for s in "lr":
        scores = []
        for angle in (-90, 90, 0, 180):
            rig.pose.bones["calf_" + s].constraints["IK"].pole_angle = math.radians(angle)
            bpy.context.view_layer.update()
            pose = rig.evaluated_get(depsgraph).pose.bones
            hip, knee, ankle = pose["thigh_" + s].head, pose["calf_" + s].head, pose["foot_" + s].head
            pole = pose["pole_knee_" + s].head
            line = (ankle - hip).normalized()
            mid = hip + line * (knee - hip).dot(line)
            pole_mid = hip + line * (pole - hip).dot(line)
            scores.append(((knee - mid).normalized().dot((pole - pole_mid).normalized()), angle))
        score, angle = max(scores)
        rig.pose.bones["calf_" + s].constraints["IK"].pole_angle = math.radians(angle)
        best[s] = (angle, round(score, 3))
    print("POLE_ANGLE", best)


# --------------------------------------------------------------------------------------------
# Stage: ground, sky, sun, cameras, render settings
# --------------------------------------------------------------------------------------------

def build_stage(motion, mats):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 400, v.co.y * 400 + 30, 0))
    ground = mesh_object("ground_asphalt", bm, [mats["asphalt"]])

    world = bpy.data.worlds.new("neutral_sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes["Background"]
    coords = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Generated"], sep.inputs["Vector"])
    ramp = nodes.new("ShaderNodeMix")
    ramp.data_type = "RGBA"
    ramp.inputs["A"].default_value = (*MAT["sky_horizon"], 1)
    ramp.inputs["B"].default_value = (*MAT["sky_zenith"], 1)
    curve = nodes.new("ShaderNodeMapRange")
    curve.inputs["From Min"].default_value = 0.0
    curve.inputs["From Max"].default_value = 0.6
    curve.interpolation_type = "SMOOTHSTEP"
    links.new(sep.outputs["Z"], curve.inputs["Value"])
    links.new(curve.outputs["Result"], ramp.inputs["Factor"])
    links.new(ramp.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0

    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 4.5
    sun_data.color = MAT["sun"]
    sun_data.angle = math.radians(0.55)
    sun = link(bpy.data.objects.new("sun", sun_data))
    elevation, azimuth = math.radians(60), math.radians(125)  # light from front-left of the travel
    to_sun = Vector((math.cos(elevation) * math.cos(azimuth), math.cos(elevation) * math.sin(azimuth), math.sin(elevation)))
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    return ground, sun


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_cameras(motion):
    follow_data = bpy.data.cameras.new("cam_follow")
    follow_data.lens = 30
    follow_data.sensor_width = 36
    follow = link(bpy.data.objects.new("cam_follow", follow_data))
    follow.rotation_mode = "XYZ"
    for frame in range(0, int(DURATION * FPS) + 1):
        t = frame / FPS
        s = motion.distance(t)
        follow.location = Vector((-1.5, s - 3.3, 1.3))
        look_at(follow, (0.15, s + 0.6, 0.95))
        follow.keyframe_insert("location", frame=frame)
        follow.keyframe_insert("rotation_euler", frame=frame)

    profile_data = bpy.data.cameras.new("cam_profile")
    profile_data.lens = 35
    profile = link(bpy.data.objects.new("cam_profile", profile_data))
    centre_y = motion.distance(TIMELINE["apex"])
    profile.location = (-6.0, centre_y, 0.75)
    look_at(profile, (0, centre_y, 0.75))
    return follow, profile


def setup_render(scene, args):
    width, height = (int(v) for v in args.res.split("x"))
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 0, int(DURATION * FPS)
    # AgX: filmic highlight roll-off and path-to-white like a real camera; Standard clips the
    # sunlit helmet and over-saturates the violet. Look "Medium High Contrast" ~ film print.
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.3
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    if args.preview:
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_percentage = 50
        return
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = True
        scene.cycles.device = "GPU"
    except (TypeError, ValueError):
        scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = SEED
    scene.cycles.max_bounces = 8
    scene.render.film_transparent = False


# --------------------------------------------------------------------------------------------

def build_materials():
    hoodie_color = TOKENS["main"]
    return {
        "hoodie": mat_cotton("hoodie_fleece", hoodie_color),
        "hoodie_rib": mat_cotton("hoodie_rib", tuple(c * 0.92 for c in hoodie_color), rib=True),
        "helmet": mat_simple("helmet_matte", albedo(TOKENS["title"], 0.8), 0.55, bump_scale=200, bump_strength=0.03, sheen=0.1),
        "liner": mat_simple("helmet_liner", MAT["rubber"], 0.9),
        "helmet_rim": mat_simple("helmet_rim", albedo(TOKENS["title"], 0.72), 0.35, bump_scale=200, bump_strength=0.03),
        "grip": mat_grip(),
        "deck_bottom": mat_deck_bottom(),
        "deck_plies": mat_deck_edge(),
        "aluminium": mat_simple("truck_aluminium", MAT["aluminium"], 0.38, metallic=1.0, bump_scale=600, bump_strength=0.08),
        "steel": mat_simple("steel", MAT["steel"], 0.3, metallic=1.0),
        "rubber": mat_simple("bushing_rubber", MAT["rubber"], 0.7),
        "wheel": mat_wheel("wheel_urethane", False),
        "wheel_tread": mat_wheel("wheel_tread", True),
        "asphalt": mat_asphalt(),
    }


def trim_body(body, info):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    doomed = [f for f in bm.faces if all(body_hidden(info, v.index) for v in f.verts)]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()


def render_turnaround(scene, rig, out_dir):
    """Debug views of the outfit in the rest pose (no board motion)."""
    os.makedirs(out_dir, exist_ok=True)
    rig.data.pose_position = "REST"
    scene.frame_set(0)
    data = bpy.data.cameras.new("cam_turn")
    data.lens = 50
    cam = link(bpy.data.objects.new("cam_turn", data))
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    for name, direction in (("front", (0, -1, 0)), ("side", (1, 0, 0)), ("back", (0.0, 1, 0)), ("threequarter", (-0.7, 0.7, 0))):
        d = Vector(direction).normalized()
        cam.location = Vector((0, 0, 1.0)) + d * 4.2 + Vector((0, 0, 0.0))
        look_at(cam, (0, 0, 1.0))
        scene.render.filepath = os.path.join(out_dir, "turn-%s.png" % name)
        bpy.ops.render.render(write_still=True)
    cam.location = (-0.75, -0.9, 0.45)
    look_at(cam, (0.0, -0.08, 0.08))
    scene.render.filepath = os.path.join(out_dir, "turn-feet.png")
    bpy.ops.render.render(write_still=True)
    rig.data.pose_position = "POSE"


def build_character(path=straight_path, cloth=False):
    """Skater + board, animated. Returns a dict of the parts the shot scripts need."""
    scene = bpy.context.scene
    body, rig, worn = build_human()
    info = BodyInfo(body, rig)
    mats = build_materials()
    extend_rig(rig)
    collider = make_collider(body) if cloth else None
    hoodie = build_hoodie(body, info, rig, mats)
    hood = build_hood_and_collar(info, rig, mats)
    pants = dress_pants(worn["pants"], info)
    helmet, cut_z = build_helmet(info, rig, mats)
    trim_hair(worn["hair"], cut_z)
    trim_body(body, info)
    sub = body.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 1

    bpy.context.view_layer.update()
    board_parts, wheels = build_board(rig, mats)
    motion = Motion(rig, info, sole_centres(worn["shoes"]), path)
    animate(rig, motion, wheels, scene)
    calibrate_pole_angle(rig, motion)
    if cloth:
        add_cloth(hoodie, int(DURATION * FPS))
    # Deformation motion blur for skinned / simulated meshes.
    for obj in scene.objects:
        if obj.type == "MESH" and hasattr(obj, "cycles"):
            obj.cycles.use_motion_blur = True
            obj.cycles.use_deform_motion = True
    return {"rig": rig, "body": body, "hoodie": hoodie, "hood": hood, "pants": pants, "shoes": worn["shoes"],
            "hair": worn["hair"], "helmet": helmet, "board": board_parts, "wheels": wheels, "collider": collider,
            "motion": motion, "mats": mats}


def main():
    args = parse_args()
    random.seed(SEED)
    noise.seed_set(SEED)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene

    character = build_character()
    rig, body, motion = character["rig"], character["body"], character["motion"]
    ground, sun = build_stage(motion, character["mats"])
    follow, profile = build_cameras(motion)
    setup_render(scene, args)

    scene.frame_set(int(2.9 * FPS))
    tri_report = {}
    for obj in sorted(scene.objects, key=lambda o: o.name):
        if obj.type == "MESH" and obj.name != "ground_asphalt":
            tri_report[obj.name] = triangles(obj)
    print("TRIANGLES", tri_report)
    print("TRIANGLES_SKATER", sum(v for k, v in tri_report.items() if k.startswith("skater")))
    print("TRIANGLES_BOARD", sum(v for k, v in tri_report.items() if k.startswith("board")))
    print("TAIL_STRIKE_DEG", round(math.degrees(motion.strike_angle), 1))
    print("HEIGHT_M", round(max(v.co.z for v in body.data.vertices) - 0.0, 3))

    blend = os.path.join(REPO, args.blend)
    os.makedirs(os.path.dirname(blend), exist_ok=True)
    scene.camera = follow
    bpy.ops.wm.save_as_mainfile(filepath=blend, relative_remap=True)
    print("SAVED", blend)
    if args.no_render:
        return
    if args.turnaround:
        render_turnaround(scene, rig, os.path.join(REPO, args.out))
        return

    out_dir = os.path.join(REPO, args.out)
    os.makedirs(out_dir, exist_ok=True)
    jobs = [(follow, float(t), "frame-t%s.png" % t) for t in args.times.split(",") if t]
    jobs += [(profile, float(t), "frame-profile-t%s.png" % t) for t in args.profile_times.split(",") if t]
    for cam, t, name in jobs:
        scene.camera = cam
        scene.frame_set(int(round(t * FPS)))
        scene.render.filepath = os.path.join(out_dir, name)
        bpy.ops.render.render(write_still=True)
        print("RENDERED", scene.render.filepath)


if __name__ == "__main__":
    main()
