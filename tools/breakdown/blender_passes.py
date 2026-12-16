"""Breakdown passes from a Blender scene: Workbench clay and clay + wireframe overlay.

    blender -b scene.blend -P tools/breakdown/blender_passes.py -- --out renders/<p>/<shot>/passes
        [--pass clay|wire|both] [--camera CameraName] [--start F --end F] [--res 1280x720]
        [--wire-thickness 0.01] [--video] [--demo]

Writes <out>/clay/####.png and/or <out>/wire/####.png (and clay.mp4 / wire.mp4 with --video,
needs ffmpeg on PATH). The .blend is never saved: every change lives only in this process.

- clay: Workbench, studio light, cavity, every object one neutral gray (object color mode).
- wire: the same clay plus a dark wireframe. Each mesh gets a linked twin with a Wireframe
  modifier at the end of its stack, so deformation, armatures and animation follow.
  Freestyle is not used: in Blender 5.x Workbench does not draw Freestyle strokes.
- --demo builds a small animated test scene instead of loading a file (for tests and smoke).

Limits: geometry-nodes instances and particle hair are clay but get no wire twins; volumes and
grease pencil render as Workbench draws them. Colors match threejs/shared/tokens.js `pass`.
"""

import argparse
import math
import os
import shutil
import subprocess
import sys

import bpy

CLAY_HEX = '#9b9ba1'        # TOKENS.pass.clay
BACKGROUND_HEX = '#26262c'  # TOKENS.pass.background
WIRE_HEX = '#16161b'        # TOKENS.pass.wire
WIRE_FRACTION = 0.0012      # default wire thickness as a fraction of the scene's bounding diagonal
WIRE_TWIN_SUFFIX = '__breakdown_wire'


def srgb_to_linear(channel):
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def hex_rgb(value, linear=False):
    rgb = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [srgb_to_linear(c) for c in rgb] if linear else rgb


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(prog='blender_passes.py')
    parser.add_argument('--out', required=True, help='output folder (clay/ and wire/ go inside)')
    parser.add_argument('--pass', dest='passes', default='both', choices=('clay', 'wire', 'both'))
    parser.add_argument('--camera', help='camera object name (default: scene camera)')
    parser.add_argument('--start', type=int)
    parser.add_argument('--end', type=int)
    parser.add_argument('--res', help='WxH, default: scene resolution')
    parser.add_argument('--wire-thickness', type=float, help='world units (default: scene size × %.4f)' % WIRE_FRACTION)
    parser.add_argument('--video', action='store_true', help='also encode <pass>.mp4 with ffmpeg')
    parser.add_argument('--demo', action='store_true', help='build a test scene instead of using the loaded file')
    return parser.parse_args(argv)


def build_demo_scene():
    """A small animated scene: turning monkey, bouncing cube, ground. 5 s at 24 fps."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 120
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -1))
    bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 0.1))
    monkey = bpy.context.object
    bpy.ops.object.modifier_add(type='SUBSURF')
    monkey.modifiers[-1].levels = 1
    bpy.ops.object.shade_smooth()
    monkey.rotation_euler = (0, 0, 0)
    monkey.keyframe_insert('rotation_euler', frame=1)
    monkey.rotation_euler = (0, 0, math.tau)
    monkey.keyframe_insert('rotation_euler', frame=121)
    bpy.ops.mesh.primitive_cube_add(size=0.6, location=(1.8, 0.4, -0.7))
    cube = bpy.context.object
    for frame, height in ((1, -0.7), (30, 0.4), (60, -0.7), (90, 0.4), (120, -0.7)):
        cube.location.z = height
        cube.keyframe_insert('location', index=2, frame=frame)
    bpy.ops.object.camera_add(location=(0.9, -6.0, 1.2), rotation=(math.radians(80), 0, 0))
    scene.camera = bpy.context.object
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    return scene


def scene_diagonal(scene):
    from mathutils import Vector
    lo, hi = Vector((math.inf,) * 3), Vector((-math.inf,) * 3)
    for obj in scene.objects:
        if obj.type != 'MESH' or not obj.visible_get():
            continue
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            lo = Vector(map(min, lo, world))
            hi = Vector(map(max, hi, world))
    return (hi - lo).length if hi.x >= lo.x else 1.0


def setup_workbench(scene):
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light = 'STUDIO'
    shading.color_type = 'OBJECT'
    shading.show_cavity = True
    shading.cavity_type = 'WORLD'
    shading.show_shadows = False
    shading.show_specular_highlight = False
    shading.show_object_outline = False
    shading.show_xray = False
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    if scene.world is None:
        scene.world = bpy.data.worlds.new('BreakdownWorld')
    scene.world.color = hex_rgb(BACKGROUND_HEX, linear=True)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'


def paint_clay(scene):
    clay = (*hex_rgb(CLAY_HEX, linear=True), 1.0)
    for obj in scene.objects:
        obj.color = clay


def add_wire_twins(scene, thickness):
    wire = (*hex_rgb(WIRE_HEX, linear=True), 1.0)
    twins = []
    for obj in list(scene.objects):
        if obj.type != 'MESH' or obj.hide_render or obj.name.endswith(WIRE_TWIN_SUFFIX):
            continue
        twin = obj.copy()  # shares mesh data, keeps modifiers, parent, constraints and animation
        twin.name = obj.name + WIRE_TWIN_SUFFIX
        for collection in obj.users_collection:
            collection.objects.link(twin)
        scale = sum(abs(s) for s in obj.matrix_world.to_scale()) / 3 or 1.0
        modifier = twin.modifiers.new('BreakdownWire', 'WIREFRAME')
        modifier.thickness = thickness / scale
        modifier.use_replace = True
        modifier.use_even_offset = True
        modifier.use_relative_offset = False
        modifier.offset = 0.0
        modifier.use_boundary = True
        twin.color = wire
        twins.append(twin)
    return twins


def render_pass(scene, folder):
    os.makedirs(folder, exist_ok=True)
    scene.render.filepath = os.path.join(folder, '')
    bpy.ops.render.render(animation=True)


def encode(folder, scene, name):
    if not shutil.which('ffmpeg'):
        print('ffmpeg not found: skipping', name)
        return
    out = os.path.join(os.path.dirname(folder), name)
    fps = scene.render.fps / scene.render.fps_base
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-start_number', str(scene.frame_start),
                    '-i', os.path.join(folder, '%04d.png'), '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', out], check=True)
    print('saved', out)


def main():
    args = parse_args()
    scene = build_demo_scene() if args.demo else bpy.context.scene
    if args.camera:
        scene.camera = bpy.data.objects[args.camera]
    if args.start is not None:
        scene.frame_start = args.start
    if args.end is not None:
        scene.frame_end = args.end
    if args.res:
        width, height = (int(v) for v in args.res.lower().split('x'))
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.resolution_percentage = 100
    out = os.path.abspath(args.out)
    setup_workbench(scene)
    paint_clay(scene)
    print(f'breakdown: {scene.name} frames {scene.frame_start}-{scene.frame_end} '
          f'{scene.render.resolution_x}x{scene.render.resolution_y} camera {scene.camera.name if scene.camera else None}')

    if args.passes in ('clay', 'both'):
        render_pass(scene, os.path.join(out, 'clay'))
        if args.video:
            encode(os.path.join(out, 'clay'), scene, 'clay.mp4')
    if args.passes in ('wire', 'both'):
        thickness = args.wire_thickness or scene_diagonal(scene) * WIRE_FRACTION
        twins = add_wire_twins(scene, thickness)
        print(f'breakdown: {len(twins)} wire twins, thickness {thickness:.4f}')
        render_pass(scene, os.path.join(out, 'wire'))
        if args.video:
            encode(os.path.join(out, 'wire'), scene, 'wire.mp4')


main()
