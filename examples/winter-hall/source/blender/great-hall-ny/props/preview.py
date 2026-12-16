"""Cycles look-dev previews for the L2 props (turnarounds, contact sheet, group shots).

Preview materials only: the FBX carries slot names, UE builds its own procedural masters.
These node trees read the same "Wear" vertex colour so the masks are checked by eye here.
Base colours come from the D-07 tokens where one exists (candle, ember, gold, night, moon,
stone, pine, linen); food, wood and metals use preview-only values.
"""
import math
import os
import subprocess

import bpy
from mathutils import Matrix, Vector


def srgb(hex_color):
    h = hex_color.lstrip("#")

    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (ch(int(h[0:2], 16)), ch(int(h[2:4], 16)), ch(int(h[4:6], 16)), 1.0)


TOKENS = dict(candle="#ffb45e", ember="#ff6a1f", gold="#d9a441", night="#0b1630", moon="#9fc2ff",
              stone="#6b5a4c", pine="#1f3d2a", linen="#e9dcc3")

# slot -> preview spec. r/g/b: (colour, amount, roughness delta). palette: colours picked by A.
SPECS = {
    "Wax": dict(color="#efe4cc", rough=0.42, sss=0.8, g=("#2a2420", 0.85, 0.3), b=("#f6eedd", 0.4, -0.18)),
    "Wick": dict(color="#151110", rough=0.9),
    "Flame": dict(flame=True),
    "Gold": dict(color=TOKENS["gold"], metal=1.0, rough=0.2, r=("#a8834a", 0.8, 0.1), g=("#3a2a10", 0.7, 0.35), b=("#c99a3b", 0.3, 0.1)),
    "Gold_Rim": dict(color=TOKENS["gold"], metal=1.0, rough=0.28, r=("#9c7a44", 0.7, 0.2), g=("#3a2a10", 0.7, 0.3)),
    "Brass": dict(color="#b8893e", metal=1.0, rough=0.32, r=("#e2c070", 0.8, -0.18), g=("#2d2414", 0.85, 0.3), b=("#efe4cc", 0.9, 0.3)),
    "Silver": dict(color="#cfcfd2", metal=1.0, rough=0.18, r=("#e8e8ea", 0.5, -0.08), g=("#3b342c", 0.75, 0.3), b=("#8a6a3a", 0.7, 0.2)),
    "Pewter": dict(color="#8b8984", metal=1.0, rough=0.42, r=("#b9b7b2", 0.6, -0.15), g=("#55524c", 0.8, 0.35), b=("#6e6658", 0.6, -0.25)),
    "Tin": dict(color="#9a9894", metal=1.0, rough=0.48, g=("#3d3a35", 0.7, 0.3), b=("#4a3a28", 0.6, 0.0)),
    "Iron": dict(color="#2c2a28", metal=0.85, rough=0.62, r=("#77716a", 0.7, -0.2), g=("#6b3a1e", 0.75, 0.25), b=("#0c0b0a", 0.85, 0.15)),
    "Steel": dict(color="#a7a9ac", metal=1.0, rough=0.3, r=("#d0d2d4", 0.5, -0.1), g=("#4a4640", 0.6, 0.3)),
    "Glass": dict(palette=["#7a0f14", "#c99a3b", "#b8bcc2", "#1f4a35", "#6d1830", "#c99a3b"], metal=0.75, rough=0.1,
                  coat=1.0, r=("#d8d8d8", 0.9, 0.25)),
    "Bulb": dict(emit=(TOKENS["candle"], 14.0), color="#fff0d0", rough=0.1),
    "Wire": dict(color="#16200f", rough=0.5),
    "Needles": dict(color=TOKENS["pine"], rough=0.5, sss=0.2, cards=True, r=("#3c6a3a", 0.35, 0.0),
                    g=("#050d07", 0.9, 0.1), b=("#7a6230", 0.9, 0.15), vary=0.12),
    "Needles_Fallen": dict(color="#6a5530", rough=0.7, b=("#4a3a1e", 0.6, 0.0)),
    "Bark": dict(color="#3b2a1e", rough=0.9, g=("#120c08", 0.8, 0.0)),
    "Wood": dict(color="#5a3a22", rough=0.7, r=("#8a6a48", 0.5, -0.1), g=("#1e140c", 0.7, 0.1), b=("#0d0907", 1.0, 0.2), b_power=0.6),
    "Soil": dict(color="#22180f", rough=1.0),
    "Leaves": dict(color="#12301b", rough=0.22, sss=0.1, b=("#6a4a22", 0.9, 0.35)),
    "Berries": dict(color="#a00f18", rough=0.18, sss=0.4, b=("#4a0c0e", 0.8, 0.25)),
    "Ribbon": dict(color="#7d161c", rough=0.65, g=("#b0705e", 0.6, 0.0)),
    "Linen": dict(color=TOKENS["linen"], rough=0.92, sss=0.15, r=("#f4ead6", 0.5, 0.0), g=("#7a6a50", 0.6, 0.0), a=("#f7efdc", 0.5)),
    "Gold_Thread": dict(color=TOKENS["gold"], metal=0.85, rough=0.45, r=("#8a6a3a", 0.4, 0.1)),
    "Cord": dict(color="#9c7b42", rough=0.8),
    "Stone": dict(color="#a89a86", rough=0.92, r=("#b9aa94", 0.7, 0.0), g=("#1b1714", 0.85, 0.05)),
    "Paper": dict(color="#8d1b22", rough=0.55, r=("#d8c8b0", 0.6, 0.2), g=("#3a0c0e", 0.5, 0.1), b=("#b85a52", 0.55, 0.1)),
    "Paper_Ends": dict(color="#c9a454", metal=0.5, rough=0.4, r=("#e8dcc0", 0.5, 0.2), g=("#3a2a10", 0.5, 0.2)),
    "Food_Skin": dict(color="#9a5a22", rough=0.3, sss=0.1, r=("#c88a48", 0.4, 0.0), g=("#3a1e0a", 0.5, -0.1), b=("#2a1206", 0.75, 0.15), b_power=3.0),
    "Food_Bone": dict(color="#e6d8b8", rough=0.6, b=("#5a3a1a", 0.7, 0.1)),
    "Food_Potato": dict(color="#c08a3a", rough=0.45, b=("#5a2e0e", 0.8, 0.1)),
    "Food_Apple": dict(palette=["#8e1a14", "#b33a1c", "#6a8a2a", "#c9a23a"], rough=0.3, sss=0.1, b=("#5a3a10", 0.8, 0.2)),
    "Food_Crust": dict(color="#c48c45", rough=0.45, g=("#5a3a1a", 0.5, 0.1), b=("#3a1a08", 0.85, 0.2)),
    "Food_Filling": dict(color="#4a0b16", rough=0.12, sss=0.3),
    "Food_Pear": dict(color="#b8a440", rough=0.4, b=("#6a5020", 0.7, 0.1)),
    "Food_Orange": dict(color="#d8721a", rough=0.42, sss=0.2, b=("#8a4a10", 0.5, 0.1)),
    "Food_Grape": dict(color="#3a1530", rough=0.45, sss=0.3, b=("#4a3a2a", 0.6, 0.2)),
    "Food_Nut": dict(color="#7a5530", rough=0.8, r=("#a88a60", 0.5, 0.0), g=("#2a1a0c", 0.6, 0.0)),
    "Food_Kernel": dict(color="#c49a60", rough=0.7),
    "Food_Stem": dict(color="#4a3520", rough=0.8),
    "Food_Bread": dict(color="#b2702e", rough=0.75, r=("#ece4d4", 0.75, 0.15), g=("#3a2010", 0.4, 0.0), b=("#5a2e0e", 0.6, 0.0), b_power=2.0),
    "Food_Crumb": dict(color="#c9a46a", rough=0.9),
    "Ember": dict(color="#140c08", rough=0.9, g=("#6a6560", 0.9, 0.0), emit_b=(TOKENS["ember"], 22.0)),
    "Ash": dict(color="#4a4642", rough=1.0, b=("#2a2522", 0.5, 0.0)),
}


# --------------------------------------------------------------------------- node helpers
def _mix(nt, fac, a, b):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    nt.links.new(fac, node.inputs[0])
    for sock, src in ((node.inputs[6], a), (node.inputs[7], b)):
        if isinstance(src, tuple):
            sock.default_value = src
        else:
            nt.links.new(src, sock)
    return node.outputs[2]


def _math(nt, op, a, b=None, c=None, clamp=False):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    node.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            node.inputs[i].default_value = v
        else:
            nt.links.new(v, node.inputs[i])
    return node.outputs[0]


def needle_alpha(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    x = _math(nt, "ABSOLUTE", _math(nt, "MULTIPLY_ADD", u, 2.0, -1.0))
    stem = _math(nt, "LESS_THAN", x, _math(nt, "MULTIPLY_ADD", v, -0.03, 0.06))
    phase = _math(nt, "FRACT", _math(nt, "MULTIPLY_ADD", v, 22.0, _math(nt, "MULTIPLY", x, 4.0)))
    line = _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", phase, 0.5)), 0.24)
    env_w = _math(nt, "MULTIPLY_ADD", _math(nt, "POWER", v, 2.0), -0.4, 0.95)
    env = _math(nt, "LESS_THAN", x, env_w)
    return _math(nt, "MAXIMUM", stem, _math(nt, "MULTIPLY", line, env))


def dress_material(mat):
    spec = SPECS.get(mat.name, dict(color="#808080", rough=0.5))
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Wear"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep.inputs[0])
    R, G, B = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    A = attr.outputs["Alpha"]

    if spec.get("flame"):
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(R, ramp.inputs[0])
        els = ramp.color_ramp.elements
        els[0].position, els[0].color = 0.0, srgb("#3a56ff")
        els[1].position, els[1].color = 0.25, srgb(TOKENS["candle"])
        mid = els.new(0.6)
        mid.color = srgb("#ffe2a8")
        emis = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(ramp.outputs[0], emis.inputs[0])
        strength = _math(nt, "MULTIPLY_ADD", G, 6.0, 5.0)
        nt.links.new(strength, emis.inputs[1])
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        fade = _math(nt, "MULTIPLY_ADD", R, -0.5, 0.95, clamp=True)
        nt.links.new(fade, mix.inputs[0])
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(emis.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        return

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    if "palette" in spec:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        pal = spec["palette"]
        els = ramp.color_ramp.elements
        els[0].position, els[0].color = 0.0, srgb(pal[0])
        els[1].position, els[1].color = 1.0 / len(pal), srgb(pal[1])
        for i, c in enumerate(pal[2:], start=2):
            e = els.new(i / len(pal))
            e.color = srgb(c)
        nt.links.new(A, ramp.inputs[0])
        color = ramp.outputs[0]
    else:
        color = srgb(spec["color"])
        if spec.get("vary"):
            color = _mix(nt, _math(nt, "MULTIPLY", A, spec["vary"]), color, srgb("#5c7a3a"))
    rough = spec.get("rough", 0.5)
    rough_sock = None
    for key, chan in (("r", R), ("g", G), ("b", B)):
        if key not in spec:
            continue
        c, amount, dr = spec[key]
        fac = chan
        if key == "b" and spec.get("b_power"):
            fac = _math(nt, "POWER", chan, 1.0 / spec["b_power"])
        color = _mix(nt, _math(nt, "MULTIPLY", fac, amount), color, srgb(c))
        if dr:
            term = _math(nt, "MULTIPLY", fac, dr)
            rough_sock = _math(nt, "ADD", rough_sock if rough_sock is not None else rough, term)
    if "a" in spec:
        c, amount = spec["a"]
        color = _mix(nt, _math(nt, "MULTIPLY", A, amount), color, srgb(c))
    if isinstance(color, tuple):
        bsdf.inputs["Base Color"].default_value = color
    else:
        nt.links.new(color, bsdf.inputs["Base Color"])
    if rough_sock is not None:
        nt.links.new(_math(nt, "ADD", rough_sock, 0.0, clamp=True), bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    if spec.get("sss"):
        bsdf.inputs["Subsurface Weight"].default_value = spec["sss"]
        bsdf.inputs["Subsurface Radius"].default_value = (0.012, 0.006, 0.003)
        bsdf.inputs["Subsurface Scale"].default_value = 0.5
    if spec.get("coat"):
        bsdf.inputs["Coat Weight"].default_value = spec["coat"]
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    if spec.get("emit"):
        c, s = spec["emit"]
        bsdf.inputs["Emission Color"].default_value = srgb(c)
        dim = _math(nt, "MULTIPLY_ADD", G, -0.85 * s, s)
        nt.links.new(dim, bsdf.inputs["Emission Strength"])
    if spec.get("emit_b"):
        c, s = spec["emit_b"]
        bsdf.inputs["Emission Color"].default_value = srgb(c)
        nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", B, 2.2), s), bsdf.inputs["Emission Strength"])
    if spec.get("cards"):
        nt.links.new(needle_alpha(nt), bsdf.inputs["Alpha"])


# --------------------------------------------------------------------------- scene
def setup_scene(samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        # background specialised-kernel compiles crash Metal in 5.3.1 headless: keep generic kernels
        if hasattr(prefs, "kernel_optimization_level"):
            prefs.kernel_optimization_level = "OFF"
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception as exc:  # CPU fallback keeps the script working anywhere
        print("Cycles GPU unavailable:", exc)
        scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 7
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 48
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("preview_world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = srgb("#140d09")
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    for mat in bpy.data.materials:
        dress_material(mat)

    # studio: oak floor / table, stone wall (hidden per shot), three soft lights
    def plane(name, size, loc, rot, color, rough):
        bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
        p = bpy.context.object
        p.name = name
        m = bpy.data.materials.new(name + "_mat")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = srgb(color)
        b.inputs["Roughness"].default_value = rough
        p.data.materials.append(m)
        return p
    floor = plane("pv_floor", 400, (0, 0, -0.0005), (0, 0, 0), "#2a1a10", 0.55)
    wall = plane("pv_wall", 400, (0, 0.003, 0), (math.pi / 2, 0, 0), "#2e2b29", 0.9)
    lights = {}
    for name, color, energy in (("key", TOKENS["candle"], 1.0), ("rim", TOKENS["moon"], 0.55), ("fill", "#ffd9b0", 0.18)):
        data = bpy.data.lights.new("pv_" + name, "AREA")
        data.color = srgb(color)[:3]
        obj = bpy.data.objects.new("pv_" + name, data)
        scene.collection.objects.link(obj)
        lights[name] = (obj, energy)
    cam = bpy.data.objects.new("pv_cam", bpy.data.cameras.new("pv_cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 50
    return dict(floor=floor, wall=wall, lights=lights, cam=cam)


def bounds(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def place_rig(rig, lo, hi, yaw_deg, elev_deg, margin=1.08, look_bias=0.0):
    center = (lo + hi) / 2
    center.z += (hi.z - lo.z) * look_bias
    radius = max((hi - lo).length / 2, 0.02)
    cam = rig["cam"]
    fov = 2 * math.atan(18 / cam.data.lens)
    dist = radius / math.sin(fov / 2) * margin
    yaw, el = math.radians(yaw_deg), math.radians(elev_deg)
    d = Vector((math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)))
    cam.location = center + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_start = dist * 0.01
    cam.data.clip_end = dist * 20
    for name, (obj, k) in rig["lights"].items():
        if name == "key":
            ld = Vector((math.sin(yaw - 0.9), -math.cos(yaw - 0.9), 0.9)).normalized()
        elif name == "rim":
            ld = Vector((math.sin(yaw + 2.6), -math.cos(yaw + 2.6), 0.6)).normalized()
        else:
            ld = Vector((math.sin(yaw + 0.7), -math.cos(yaw + 0.7), 0.25)).normalized()
        obj.location = center + ld * radius * 3.2
        obj.rotation_euler = (-ld).to_track_quat("-Z", "Y").to_euler()
        obj.data.size = radius * 2.2
        obj.data.energy = 650 * k * radius * radius


def render(path, res):
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def show_only(objs):
    keep = set(o.name for o in objs)
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.name.startswith("pv_"):
            o.hide_render = o.name not in keep


def instance(obj, loc, rot_z=0.0, name=None):
    dup = bpy.data.objects.new(name or (obj.name + "_pv"), obj.data)
    bpy.context.scene.collection.objects.link(dup)
    dup.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(rot_z, 4, "Z")
    return dup


VIEWS = {"floor": [(-35, 16), (40, 22), (150, 14)], "wall": [(-28, 8), (0, 4), (32, 8)], "hang": [(-28, 6), (0, 2), (32, 6)]}
FLAT = ("plate", "knife", "fork", "spoon", "fallen_needles", "cracker", "pie")


def ffmpeg(args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def render_all(built, out_dir, samples=64, vignette=False):
    os.makedirs(out_dir, exist_ok=True)
    rig = setup_scene(samples)
    objs = {o.name: o for o, _, _ in built}
    notes = {o.name: n for o, _, n in built}
    flame = objs.get("gh_props_candle_flame")
    hero_cells = []
    for obj, kind, n in built:
        short = obj.name.replace("gh_props_", "")
        group = [obj]
        if short.startswith("candle_") and short != "candle_flame" and flame:
            tip = Vector(n["wick_tip"]) - Vector((0, 0, 0.003))
            group.append(instance(flame, tip, name=obj.name + "_flame_pv"))
        if short.startswith("tree_lights"):
            tree = objs.get(obj.name.replace("tree_lights", "tree"))
            if tree:
                continue                                   # shown together with its tree
        if short.startswith("tree_") and not short.startswith("tree_lights"):
            lights = objs.get(obj.name.replace("tree_", "tree_lights_"))
            if lights:
                group.append(lights)
        show_only(group)
        rig["wall"].hide_render = kind not in ("wall", "hang")
        rig["floor"].hide_render = kind != "floor"
        lo, hi = bounds(group)
        cells = []
        for i, (yaw, el) in enumerate(VIEWS[kind]):
            if short in FLAT:
                el += 22
            place_rig(rig, lo, hi, yaw, el)
            cells.append(render(os.path.join(out_dir, f"{short}_v{i}.png"), (480, 480)))
        strip = os.path.join(out_dir, f"{short}_turn.jpg")
        ffmpeg([*sum((["-i", c] for c in cells), []), "-filter_complex",
                "".join(f"[{i}:v]" for i in range(len(cells))) + f"hstack=inputs={len(cells)},scale=960:-1",
                "-q:v", "3", strip])
        for c in cells:
            os.remove(c) if c != cells[0] else None
        hero_cells.append(cells[0])
        print("PREVIEW", strip, flush=True)
        for g in group[1:]:
            if g.name.endswith("_pv"):
                bpy.data.objects.remove(g)
    if hero_cells:
        contact_sheet(hero_cells, os.path.join(out_dir, "contact_sheet.jpg"))
    if vignette:
        render_vignettes(objs, notes, rig, out_dir)


def contact_sheet(cells, out, cols=6, cell=160):
    rows = (len(cells) + cols - 1) // cols
    inputs, filt = [], []
    for i, c in enumerate(cells):
        inputs += ["-i", c]
        filt.append(f"[{i}:v]scale={cell}:{cell}[c{i}]")
    blank = len(cells)
    pad = rows * cols - len(cells)
    if pad:
        inputs += ["-f", "lavfi", "-i", f"color=c=black:s={cell}x{cell}:d=1"]
        filt.append(f"[{blank}:v]split={pad}" + "".join(f"[p{k}]" for k in range(pad)))
    labels = [f"[c{i}]" for i in range(len(cells))] + [f"[p{k}]" for k in range(pad)]
    layout = "|".join(f"{(k % cols) * cell}_{(k // cols) * cell}" for k in range(rows * cols))
    filt.append("".join(labels) + f"xstack=inputs={rows * cols}:layout={layout}")
    ffmpeg([*inputs, "-filter_complex", ";".join(filt), "-frames:v", "1", "-q:v", "3", out])
    for c in cells:
        os.remove(c)


def render_vignettes(objs, notes, rig, out_dir):
    """Festive set dressing checks: a corner of the feast table, candles, the tree, a wall."""
    made = []
    flame = objs.get("gh_props_candle_flame")

    def put(name, loc, rz=0.0):
        o = objs.get("gh_props_" + name)
        return instance(o, Vector(loc), rz) if o else None

    def flame_on(candle_name, base, seat=0.0):
        if not flame or "gh_props_" + candle_name not in notes:
            return None
        tip = Vector(notes["gh_props_" + candle_name]["wick_tip"]) + Vector(base) + Vector((0, 0, seat - 0.003))
        return instance(flame, tip)

    # 1. feast table corner, low over the plates
    seat = notes.get("gh_props_candlestick", {}).get("candle_seat_z", 0.205)
    items = [put("plate", (0, 0, 0)), put("goblet", (0.19, 0.12, 0)), put("knife", (-0.17, 0.0, 0), math.pi / 2),
             put("fork", (0.17, -0.02, 0), math.pi / 2), put("spoon", (0.21, -0.03, 0), math.pi / 2),
             put("cracker", (0.02, -0.21, 0), 0.25), put("roast_bird", (-0.05, 0.45, 0)), put("pie", (0.42, 0.38, 0)),
             put("fruit_bowl", (-0.48, 0.35, 0)), put("bread", (0.40, 0.05, 0), 0.6), put("jug", (0.62, 0.28, 0)),
             put("tureen", (-0.30, 0.78, 0)), put("candlestick", (-0.30, 0.05, 0)), put("plate", (0.55, -0.25, 0)),
             put("goblet", (0.72, -0.12, 0)), put("candlestick", (0.25, 0.70, 0))]
    for base in ((-0.30, 0.05, seat), (0.25, 0.70, seat)):
        items.append(put("candle_mid" if base[0] < 0 else "candle_tall", base))
        items.append(flame_on("candle_mid" if base[0] < 0 else "candle_tall", base[:2] + (0,), seat))
    items = [i for i in items if i]
    if items:
        show_only(items)
        rig["floor"].hide_render, rig["wall"].hide_render = False, True
        lo, hi = bounds(items)
        place_rig(rig, lo, hi, -20, 20, margin=0.62, look_bias=-0.15)
        cam = rig["cam"]
        cam.location = Vector((-0.05, -1.05, 0.55))
        cam.rotation_euler = (Vector((0.08, 0.32, 0.16)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 30
        made.append(render(os.path.join(out_dir, "vignette_feast.png"), (960, 540)))
        cam.data.lens = 50
        for i in items:
            bpy.data.objects.remove(i)
    # 2. candles + candlestick close-up
    items = [put("candle_tall", (-0.07, 0, 0)), put("candle_mid", (0.0, 0.03, 0)), put("candle_stub", (0.06, -0.01, 0)),
             put("candlestick", (0.17, 0.02, 0)), put("candle_stub", (0.17, 0.02, seat))]
    items += [flame_on("candle_tall", (-0.07, 0, 0)), flame_on("candle_mid", (0.0, 0.03, 0)),
              flame_on("candle_stub", (0.06, -0.01, 0)), flame_on("candle_stub", (0.17, 0.02, 0), seat)]
    items = [i for i in items if i]
    if items:
        show_only(items)
        lo, hi = bounds(items)
        place_rig(rig, lo, hi, -15, 10, margin=0.75)
        for k in ("key", "rim", "fill"):
            rig["lights"][k][0].data.energy *= 0.35
        made.append(render(os.path.join(out_dir, "vignette_candles.png"), (960, 540)))
        for i in items:
            bpy.data.objects.remove(i)
    # 3. each tree with its lights, dark room
    for label in ("9m",):
        tree, lights = objs.get(f"gh_props_tree_{label}"), objs.get(f"gh_props_tree_lights_{label}")
        if tree and lights:
            show_only([tree, lights])
            rig["floor"].hide_render = False
            lo, hi = bounds([tree])
            place_rig(rig, lo, hi, 0, 6, margin=1.0)
            for k in ("key", "rim", "fill"):
                rig["lights"][k][0].data.energy *= 0.3
            made.append(render(os.path.join(out_dir, f"vignette_tree_{label}.png"), (540, 960)))
    for m in made:
        ffmpeg(["-i", m, "-vf", "scale=960:960:force_original_aspect_ratio=decrease", "-q:v", "3", m[:-4] + ".jpg"])
        os.remove(m)
        print("VIGNETTE", m[:-4] + ".jpg", flush=True)
