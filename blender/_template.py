"""Blender shot/asset template. Run headless:

    blender -b -P blender/<project>/<name>.py -- --out renders/<project>/<name>/preview.png [--glb assets/<project>/<name>.glb] [--final]
"""
import argparse
import os
import random
import sys

import bpy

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

def hex_to_linear(hex_color):
    """Token hex (sRGB) → linear RGB, which is what Blender colour inputs expect."""
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_color.lstrip("#")
    return tuple(channel(int(h[i:i + 2], 16)) for i in (0, 2, 4))


# Studio tokens — keep in sync with threejs/shared/tokens.js.
TOKENS = {name: hex_to_linear(value) for name, value in {
    "bg": "#07070c",
    "main": "#7c5cff",
    "magenta": "#ff4fd8",
    "cyan": "#40c8ff",
    "title": "#f4f2ff",
}.items()}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="PNG path, relative to repo root")
    p.add_argument("--glb", help="optional GLB export path, relative to repo root")
    p.add_argument("--final", action="store_true", help="Cycles at full resolution instead of EEVEE preview")
    return p.parse_args(argv)


def material(name, color, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.35
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def build_scene():
    """Replace with the real scene. Keep it deterministic (seeded random only)."""
    random.seed(SEED)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    hero = bpy.context.object
    hero.name = "hero"
    hero.data.materials.append(material("hero", TOKENS["main"]))
    bpy.ops.object.shade_smooth()

    bpy.ops.object.camera_add(location=(0, -5, 1.2), rotation=(1.35, 0, 0))
    bpy.context.scene.camera = bpy.context.object
    bpy.ops.object.light_add(type="AREA", location=(2, -2, 3))
    bpy.context.object.data.energy = 400
    bpy.context.object.data.color = TOKENS["magenta"]
    return [hero]


def setup_render(final):
    scene = bpy.context.scene
    scene.world = scene.world or bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*TOKENS["bg"], 1)
    # Standard view transform keeps token colours exact (AgX/Filmic would shift them).
    scene.view_settings.view_transform = "Standard"
    scene.render.engine = "CYCLES" if final else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = (1920, 1080) if final else (1280, 720)
    if final:
        scene.cycles.samples = 128
        scene.cycles.seed = SEED


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects = build_scene()
    setup_render(args.final)

    out = os.path.join(REPO, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)

    if args.glb:
        glb = os.path.join(REPO, args.glb)
        os.makedirs(os.path.dirname(glb), exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True)
        print("EXPORTED", glb)


main()
