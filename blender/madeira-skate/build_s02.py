"""Madeira skate, POC S02 phase 2: the skater composited into the photo plate.

Plate camera solved from the near road lines, plate camera-projected onto proxy geometry
(road, parapet, wall, tunnel ceiling, far backdrop), hero rendered in Cycles with a shadow
catcher on the sunlit asphalt, then composited over the re-projected plate (linear light),
with grain, vignette and chromatic aberration. Run headless (MPFB lives in the user prefs):

    blender -b -P blender/madeira-skate/build_s02.py -- --out renders/madeira-skate/poc/phase2

All paths are relative to the studio root (the folder holding AGENTS.md).
"""
import argparse
import importlib.util
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

_spec = importlib.util.spec_from_file_location(
    "build_skater", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_skater.py"))
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)

REPO = bs.REPO
FPS, DURATION, SEED = bs.FPS, bs.DURATION, bs.SEED
PLATE = os.path.join(REPO, "assets", "madeira-skate", "plate-empty.png")

# --------------------------------------------------------------------------------------------
# Plate measurements (pixels in the 1664x936 plate, measured from the near road section).
# --------------------------------------------------------------------------------------------
PLATE_W, PLATE_H = 1664, 936
CENTRE_LINE_PX = [(890, 680), (856, 700), (821, 720), (786, 740), (753, 760), (721, 780), (689, 800), (657, 820)]
EDGE_LINE_PX = [(1176, 700), (1217, 720), (1266, 760), (1293, 780), (1321, 800)]
PORTAL_FOOT_PX = (1395, 745)       # foot of the white portal pillar on the right
SEA_HORIZON_ROW = 498
CAMERA_HEIGHT = 1.3                # brief: ~1.3 m
LENS_MM = 26.0                     # phone main camera equivalent, 36 mm sensor width
SENSOR_MM = 36.0

DOLLY = 1.5                        # metres of push-in over the shot
POP_Y = 7.0                        # board centre at the pop: on the tunnel-shadow line (world Y, plate camera at Y=0)
DOLLY_TIME = 4.2                   # the push-in settles before the end of the shot
LANE_OFFSET = 0.35                 # skater right of the plate camera's line
ARC_HEADING = math.radians(9)      # gentle left arc after the landing


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--times", default="0.5,1.5,2.2,2.6,2.9,3.2,4.5")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--res", default="1280x720")
    p.add_argument("--blend", default="blender/madeira-skate/s02.blend")
    p.add_argument("--no-cloth", action="store_true")
    p.add_argument("--no-render", action="store_true")
    p.add_argument("--fit-only", action="store_true")
    return p.parse_args(argv)


# --------------------------------------------------------------------------------------------
# Plate camera solve
# --------------------------------------------------------------------------------------------

def focal_px(lens=LENS_MM):
    return PLATE_W * lens / SENSOR_MM


def camera_rotation(yaw, pitch, roll):
    """Blender camera: (90 deg + pitch) about X looks along +Y and up; yaw turns left."""
    return Euler((math.pi / 2 + pitch, roll, yaw), "XYZ").to_matrix()


def pixel_ray(params, u, v):
    cam_x, yaw, pitch, roll = params[:4]
    f = focal_px()
    R = camera_rotation(yaw, pitch, roll)
    d = R @ Vector(((u - PLATE_W / 2) / f, -(v - PLATE_H / 2) / f, -1.0))
    return Vector((cam_x, 0.0, CAMERA_HEIGHT)), d


def ground_hit(params, u, v):
    origin, d = pixel_ray(params, u, v)
    t = -origin.z / d.z
    return origin + d * t


def project(params, point):
    cam_x, yaw, pitch, roll = params[:4]
    f = focal_px()
    R = camera_rotation(yaw, pitch, roll)
    p = R.transposed() @ (Vector(point) - Vector((cam_x, 0.0, CAMERA_HEIGHT)))
    return PLATE_W / 2 + f * p.x / -p.z, PLATE_H / 2 - f * p.y / -p.z


def solve_plate_camera():
    """Least squares: centre line is x=0, edge line is x=W (both on the road plane).

    Two parallel lines cannot fix the roll; the sea horizon is level in the plate, so roll = 0."""
    def full(q):
        return [q[0], q[1], q[2], 0.0, q[3]]

    def residuals(q):
        p = full(q)
        out = [ground_hit(p, u, v).x for u, v in CENTRE_LINE_PX]
        out += [ground_hit(p, u, v).x - p[4] for u, v in EDGE_LINE_PX]
        return np.array(out)
    f = focal_px()
    q = np.array([2.2, math.atan((1036 - PLATE_W / 2) / f), math.atan((592 - PLATE_H / 2) / f), 4.0])
    lam = 1e-3
    for _ in range(60):
        r = residuals(q)
        J = np.zeros((len(r), len(q)))
        for k in range(len(q)):
            dq = np.zeros(len(q))
            dq[k] = 1e-6
            J[:, k] = (residuals(q + dq) - r) / 1e-6
        step = np.linalg.solve(J.T @ J + lam * np.eye(len(q)), -J.T @ r)
        q = q + step
        if np.linalg.norm(step) < 1e-10:
            break
    rms = float(np.sqrt(np.mean(residuals(q) ** 2)))
    return list(map(float, full(q))), rms


def plate_pixels():
    img = bpy.data.images.load(PLATE, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    return img, px


def measure_portal_arch(px):
    """Centre of the orange-red band round the tunnel mouth, rows 0..400."""
    points = []
    for row in range(0, 401, 20):
        line = px[row]
        r, g, b = line[:, 0], line[:, 1], line[:, 2]
        mask = (r > 0.45) & (r - b > 0.25) & (g < r * 0.75) & (np.arange(PLATE_W) > 1100)
        xs = np.where(mask)[0]
        if len(xs) >= 3:
            points.append((float(np.median(xs)), float(row)))
    return points


def measure_shadow_edge(px):
    """Row where the tunnel shadow ends on the asphalt, per column (strongest brightening upward)."""
    lum = px.mean(axis=2)
    rows = []
    for col in range(600, 1250, 50):
        column = np.convolve(lum[760:900, col - 3:col + 4].mean(axis=1), np.ones(5) / 5, mode="same")
        d = np.diff(column)
        rows.append((col, 760 + int(np.argmin(d[3:-3])) + 3))
    return rows


def fit_circle(points):
    A = np.array([[x, z, 1.0] for x, z in points])
    b = np.array([-(x * x + z * z) for x, z in points])
    sol = np.linalg.lstsq(A, b, rcond=None)[0]
    xc, zc = -sol[0] / 2, -sol[1] / 2
    return xc, zc, math.sqrt(xc * xc + zc * zc - sol[2])


# --------------------------------------------------------------------------------------------
# Projection proxies
# --------------------------------------------------------------------------------------------

def projection_material(name, plate_img, projector):
    """Emission of the plate as seen from the plate camera (exact at the plate camera)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.remove(nodes["Principled BSDF"])
    coords = nodes.new("ShaderNodeTexCoord")
    coords.object = projector
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], sep.inputs["Vector"])
    depth = nodes.new("ShaderNodeMath")
    depth.operation = "MULTIPLY"
    depth.inputs[1].default_value = -1.0
    links.new(sep.outputs["Z"], depth.inputs[0])
    scale_u = LENS_MM / SENSOR_MM
    scale_v = scale_u * PLATE_W / PLATE_H

    def axis(socket, scale):
        div = nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        links.new(socket, div.inputs[0])
        links.new(depth.outputs["Value"], div.inputs[1])
        mad = nodes.new("ShaderNodeMath")
        mad.operation = "MULTIPLY_ADD"
        mad.inputs[1].default_value = scale
        mad.inputs[2].default_value = 0.5
        links.new(div.outputs["Value"], mad.inputs[0])
        return mad.outputs["Value"]

    combine = nodes.new("ShaderNodeCombineXYZ")
    links.new(axis(sep.outputs["X"], scale_u), combine.inputs["X"])
    links.new(axis(sep.outputs["Y"], scale_v), combine.inputs["Y"])
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = plate_img
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    links.new(combine.outputs["Vector"], tex.inputs["Vector"])
    emit = nodes.new("ShaderNodeEmission")
    links.new(tex.outputs["Color"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], nodes["Material Output"].inputs["Surface"])
    return mat


def quad(name, corners, mat, segments=(1, 1)):
    bm = bmesh.new()
    a, b, c, d = (Vector(p) for p in corners)
    nu, nv = segments
    grid = [[bm.verts.new(a.lerp(b, i / nu).lerp(d.lerp(c, i / nu), j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    return bs.mesh_object(name, bm, [mat])


def build_proxies(geo, plate_img, projector):
    mat = projection_material("plate_projection", plate_img, projector)
    proxies = {}
    y_portal = geo["portal_y"]
    x_left, x_wall = geo["parapet_x"], geo["wall_x"]
    edge_a, edge_b = geo["shadow_line"]
    def edge_y(x):
        return edge_a + edge_b * x
    # Road: sunlit part is the shadow catcher; the tunnel-shadow part only bounces light.
    # The split follows the plate's own shadow edge (fitted line), so shadows never double up.
    proxies["road_shadowed"] = quad("proxy_road_tunnel", [(x_left, -10, 0), (x_wall + 3, -10, 0), (x_wall + 3, edge_y(x_wall + 3), 0), (x_left, edge_y(x_left), 0)], mat)
    proxies["road_sunlit"] = quad("proxy_road_sun", [(x_left, edge_y(x_left), 0), (x_wall + 3, edge_y(x_wall + 3), 0), (x_wall + 3, 300, 0), (x_left, 300, 0)], mat)
    proxies["parapet"] = quad("proxy_parapet_side", [(x_left, -10, 0), (x_left, 140, 0), (x_left, 140, 16), (x_left, -10, 16)], mat)
    proxies["wall"] = quad("proxy_wall_right", [(x_wall, -10, 0), (x_wall, y_portal, 0), (x_wall, y_portal, 12), (x_wall, -10, 12)], mat)
    proxies["beyond"] = quad("proxy_right_beyond", [(x_wall + 1.0, y_portal, 0), (x_wall + 1.0, 90, 0), (x_wall + 1.0, 90, 12), (x_wall + 1.0, y_portal, 12)], mat)
    # Tunnel ceiling, swept back from the fitted arch. The plate only shows the right-hand part
    # of the arch (sky on the left), so the camera sees just that part; the full vault and the
    # portal face are shadow-only occluders that put the hero in the tunnel shade.
    xc, zc, radius = geo["arch"]
    a0 = math.asin(clamp_unit((geo["spring_z"] - zc) / radius))

    def vault(name, a_start, a_end, steps=48):
        bm = bmesh.new()
        angles = [a_start + (a_end - a_start) * k / steps for k in range(steps + 1)]
        rows = [[bm.verts.new((xc + radius * math.cos(a), y, zc + radius * math.sin(a))) for a in angles] for y in (-12.0, y_portal)]
        for k in range(steps):
            bm.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
        return bs.mesh_object(name, bm, [mat])
    proxies["ceiling"] = vault("proxy_tunnel_ceiling", a0, geo["arch_visible_to"])
    occluders = [vault("occluder_tunnel_vault", a0, math.pi - a0)]
    bm = bmesh.new()
    angles = [a0 + (math.pi - 2 * a0) * k / 48 for k in range(49)]
    outer = [bm.verts.new((xc + (radius + 3) * math.cos(a), y_portal, zc + (radius + 3) * math.sin(a))) for a in angles]
    inner = [bm.verts.new((xc + radius * math.cos(a), y_portal, zc + radius * math.sin(a))) for a in angles]
    for k in range(48):
        bm.faces.new((inner[k], inner[k + 1], outer[k + 1], outer[k]))
    occluders.append(bs.mesh_object("occluder_portal_face", bm, [mat]))
    # Far backdrop: sea, mountains, cloud and sky, square to the plate camera.
    R = projector.matrix_world.to_3x3()
    centre = projector.matrix_world.translation + R @ Vector((0, 0, -900))
    right, up = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))
    half_w, half_h = 900 * 0.75, 900 * 0.45
    proxies["backdrop"] = quad("proxy_backdrop", [centre - right * half_w - up * half_h, centre + right * half_w - up * half_h,
                                                 centre + right * half_w + up * half_h, centre - right * half_w + up * half_h], mat)
    for obj in proxies.values():
        obj.visible_shadow = obj.name == "proxy_wall_right"
    for obj in occluders:
        obj.visible_camera = False
        obj.visible_diffuse = obj.visible_glossy = obj.visible_transmission = False
    return proxies


def clamp_unit(x):
    return max(-1.0, min(1.0, x))


# --------------------------------------------------------------------------------------------
# Trajectory
# --------------------------------------------------------------------------------------------

def make_path(cam_x, y0, s_land):
    """Right lane, from behind the camera, then a gentle left arc after the landing."""
    ds = 0.05
    table = [(cam_x + LANE_OFFSET + 0.25, y0, 0.0)]
    s = 0.0
    while s < 40:
        x, y, h = table[-1]
        heading = ARC_HEADING * bs.smoothstep(s_land + 0.8, s_land + 7.0, s)
        drift = -0.012 * bs.smoothstep(0.0, 6.0, s) * (1 - bs.smoothstep(6.0, 9.0, s))  # settle into the lane
        table.append((x - math.sin(heading) * ds + drift * ds, y + math.cos(heading) * ds, heading))
        s += ds

    def path(dist):
        k = max(0.0, min(dist / ds, len(table) - 2))
        i = int(k)
        u = k - i
        a, b = table[i], table[i + 1]
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
    return path


# --------------------------------------------------------------------------------------------
# Render + composite
# --------------------------------------------------------------------------------------------

def set_visibility(objs, camera):
    for obj in objs:
        obj.visible_camera = camera


def render_png(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return px


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def plate_grain_sigma(plate_px):
    """Std-dev of the plate's fine grain (sky patch minus its 5x5 blur), display units."""
    patch = plate_px[40:200, 40:360].mean(axis=2)
    k = 5
    pad = np.pad(patch, k // 2, mode="edge")
    blur = sum(pad[i:i + patch.shape[0], j:j + patch.shape[1]] for i in range(k) for j in range(k)) / (k * k)
    return float((patch - blur).std())


def composite(hero_path, bg_path, out_path, grain_sigma, frame):
    hero = load_rgba(hero_path)
    bg = load_rgba(bg_path)
    alpha = hero[..., 3:4]
    lin = srgb_to_linear(hero[..., :3]) * alpha + srgb_to_linear(bg[..., :3]) * (1 - alpha)
    out = linear_to_srgb(lin)
    h, w = out.shape[:2]
    rng = np.random.default_rng(SEED + frame)
    # Grain: CG has none, the plate has some. Add plate-matched grain where the hero is.
    grain = rng.normal(0.0, grain_sigma, size=(h, w, 1)).astype(np.float32)
    hero_cover = np.clip(alpha * 1.5, 0, 1) * (hero[..., :3].max(axis=2, keepdims=True) > 0.002)
    out = out + grain * hero_cover + rng.normal(0.0, grain_sigma * 0.35, size=(h, w, 1)).astype(np.float32)
    # Lateral chromatic aberration: red scaled out, blue scaled in about the centre (~0.8 px at the corners).
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2, (h - 1) / 2

    def resample(channel, scale):
        sx = np.clip(cx + (xx - cx) / scale, 0, w - 1)
        sy = np.clip(cy + (yy - cy) / scale, 0, h - 1)
        x0, y0 = np.floor(sx).astype(int), np.floor(sy).astype(int)
        x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
        fx, fy = sx - x0, sy - y0
        return (channel[y0, x0] * (1 - fx) * (1 - fy) + channel[y0, x1] * fx * (1 - fy)
                + channel[y1, x0] * (1 - fx) * fy + channel[y1, x1] * fx * fy)
    corner = math.hypot(cx, cy)
    out[..., 0] = resample(out[..., 0], 1 + 0.8 / corner)
    out[..., 2] = resample(out[..., 2], 1 - 0.8 / corner)
    # Gentle vignette.
    r = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / math.sqrt(2)
    out *= (1 - 0.22 * r ** 2.2)[..., None]
    out = np.clip(out, 0, 1)
    img = bpy.data.images.new("comp", w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.concatenate([out, np.ones((h, w, 1), np.float32)], axis=2)
    img.pixels[:] = rgba.ravel()
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


def side_by_side(left_px, right_px, out_path):
    """Plate (left) next to the comp (right), same height."""
    h = right_px.shape[0]
    src_h, src_w = left_px.shape[:2]
    w = int(src_w * h / src_h)
    ys = (np.arange(h) * src_h / h).astype(int)
    xs = (np.arange(w) * src_w / w).astype(int)
    left = left_px[ys][:, xs]
    gap = np.ones((h, 8, 3), np.float32)
    both = np.concatenate([left, gap, right_px], axis=1)
    hh, ww = both.shape[:2]
    img = bpy.data.images.new("compare", ww, hh, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels[:] = np.concatenate([both[::-1], np.ones((hh, ww, 1), np.float32)], axis=2).ravel()
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# --------------------------------------------------------------------------------------------

def main():
    args = parse_args()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    np.random.seed(SEED)

    # 1. Camera solve and plate geometry.
    params, rms = solve_plate_camera()
    cam_x, yaw, pitch, roll, lane_w = params
    plate_img, plate_px = plate_pixels()
    portal_foot = ground_hit(params, *PORTAL_FOOT_PX)
    portal_y, wall_x = portal_foot.y, portal_foot.x
    arch_px = measure_portal_arch(plate_px)
    arch_world = []
    for u, v in arch_px:
        origin, d = pixel_ray(params, u, v)
        t = (portal_y - origin.y) / d.y
        hit = origin + d * t
        arch_world.append((hit.x, hit.z))
    arch = fit_circle(arch_world)
    edge_rows = measure_shadow_edge(plate_px)
    edge_pts = [ground_hit(params, c, r) for c, r in edge_rows]
    edge_pts = [p for p in edge_pts if abs(p.y - sorted(q.y for q in edge_pts)[len(edge_pts) // 2]) < 1.0]
    shadow_line = np.polyfit([p.x for p in edge_pts], [p.y for p in edge_pts], 1)  # y = b x + a
    shadow_line = (float(shadow_line[1]), float(shadow_line[0]))
    left_edge = ground_hit(params, 90, 780)
    lane_x = cam_x + LANE_OFFSET
    shadow_edge_y = shadow_line[0] + shadow_line[1] * lane_x
    top_u, top_v = arch_px[0]
    origin, d = pixel_ray(params, top_u, top_v)
    top = origin + d * ((portal_y - origin.y) / d.y)
    arch_visible_to = math.atan2(top.z - arch[1], top.x - arch[0]) + 0.25
    geo = {"portal_y": portal_y, "wall_x": wall_x, "arch": arch, "spring_z": 2.6, "arch_visible_to": arch_visible_to,
           "shadow_line": shadow_line, "parapet_x": left_edge.x - 0.4}
    xc, zc, radius = arch
    lintel = zc + math.sqrt(max(radius ** 2 - (lane_x - xc) ** 2, 0.0))
    sun_elev_yz = math.atan2(lintel, portal_y - shadow_edge_y)
    fit = {"cam_x": cam_x, "yaw_deg": math.degrees(yaw), "pitch_deg": math.degrees(pitch), "roll_deg": math.degrees(roll),
           "lane_width_m": lane_w, "rms_m": rms, "lens_mm": LENS_MM, "height_m": CAMERA_HEIGHT,
           "portal_y": portal_y, "wall_x": wall_x, "arch": arch, "arch_px": arch_px, "lintel_z": lintel,
           "shadow_edge_y": shadow_edge_y, "shadow_line": shadow_line, "shadow_rows": edge_rows, "parapet_x": geo["parapet_x"],
           "sun_elevation_deg": math.degrees(sun_elev_yz),
           "sea_horizon_row_pred": project(params, (cam_x, 1e5 * math.cos(0), CAMERA_HEIGHT))[1],
           "check_lines": {"centre": [project(params, (0.0, y, 0.0)) for y in range(4, 61, 2)],
                           "edge": [project(params, (lane_w, y, 0.0)) for y in range(4, 61, 2)],
                           "shadow": [project(params, (x, shadow_line[0] + shadow_line[1] * x, 0.0)) for x in np.linspace(geo["parapet_x"], wall_x, 20)],
                           "portal": [project(params, (xc + radius * math.cos(a), portal_y, zc + radius * math.sin(a)))
                                      for a in np.linspace(0.0, math.pi, 40)]}}
    out_dir = os.path.join(REPO, args.out)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "camera_fit.json"), "w") as fh:
        json.dump(fit, fh, indent=1, default=float)
    print("CAMERA_FIT", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in fit.items() if k not in ("check_lines", "arch_px", "shadow_rows")})
    if args.fit_only:
        return

    # 2. Cameras: plate projector (fixed) and the shot camera (soft push-in along the road).
    def make_camera(name):
        data = bpy.data.cameras.new(name)
        data.lens, data.sensor_width, data.sensor_fit = LENS_MM, SENSOR_MM, "HORIZONTAL"
        data.clip_start, data.clip_end = 0.05, 3000
        cam = bs.link(bpy.data.objects.new(name, data))
        cam.location = (cam_x, 0.0, CAMERA_HEIGHT)
        cam.rotation_euler = Euler((math.pi / 2 + pitch, roll, yaw), "XYZ")
        return cam
    projector = make_camera("cam_plate")
    shot = make_camera("cam_shot")
    for frame in range(0, int(DURATION * FPS) + 1):
        t = frame / FPS
        push = DOLLY * bs.smoother(t / DOLLY_TIME)
        breathe = 0.006 * math.sin(2 * math.pi * t / 3.1)
        shot.location = (cam_x, push, CAMERA_HEIGHT + breathe)
        shot.rotation_euler = Euler((math.pi / 2 + pitch + 0.0012 * math.sin(2 * math.pi * t / 2.3), roll, yaw), "XYZ")
        shot.keyframe_insert("location", frame=frame)
        shot.keyframe_insert("rotation_euler", frame=frame)
    scene.camera = shot

    # 3. Proxies, light.
    bpy.context.view_layer.update()  # projector.matrix_world must be current for the backdrop
    proxies = build_proxies(geo, plate_img, projector)
    sky = plate_px[60:260, 60:500].reshape(-1, 3).mean(axis=0)
    world = bpy.data.worlds.new("plate_sky")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb_to_linear(sky).tolist(), 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 6.0
    sun_data.color = bs.MAT["sun"]
    sun_data.angle = math.radians(0.55)
    sun = bs.link(bpy.data.objects.new("sun", sun_data))
    lateral = math.radians(-12)  # a little from the left: the white wall facing the road is lit
    to_sun = Vector((math.sin(lateral), math.cos(lateral), 0.0)) * math.cos(sun_elev_yz) + Vector((0, 0, math.sin(sun_elev_yz)))
    to_sun.normalize()
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()

    # 4. Hero: start Y so that the pop happens at POP_Y; land, then arc left.
    probe = bs.Motion.__new__(bs.Motion)
    probe.speed_table = bs.Motion._integrate_speed(probe)
    y0 = POP_Y - bs.Motion.distance(probe, bs.TIMELINE["pop"])
    s_land = bs.Motion.distance(probe, bs.TIMELINE["land"])
    path = make_path(cam_x, y0, s_land)
    character = bs.build_character(path=path, cloth=not args.no_cloth)
    motion = character["motion"]
    print("HERO_Y", {t: round(path(motion.distance(t))[1], 2) for t in (0.5, 1.2, 1.5, 2.56, 2.9, 3.17, 4.5)})

    shadow_catcher = proxies["road_sunlit"]
    shadow_catcher.is_shadow_catcher = True
    bg_only = [p for k, p in proxies.items() if k != "road_sunlit"]
    hero_objs = [o for o in scene.objects if o.name.startswith(("skater_", "board_")) and o.type == "MESH"
                 and o.name not in ("skater_collider", "skater_helmet_vents")]

    # 5. Render settings.
    w, h = (int(v) for v in args.res.split("x"))
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps = FPS
    scene.frame_start, scene.frame_end = 0, int(DURATION * FPS)
    r.engine = "CYCLES"
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.5
    r.dither_intensity = 0.0
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = True
        scene.cycles.device = "GPU"
    except (TypeError, ValueError):
        scene.cycles.device = "CPU"
    scene.cycles.seed = SEED
    scene.cycles.use_denoising = True

    blend = os.path.join(REPO, args.blend)
    bpy.ops.wm.save_as_mainfile(filepath=blend, relative_remap=True)
    if not args.no_cloth:
        cloth = character["hoodie"].modifiers["Cloth"]
        cloth.point_cache.use_disk_cache = True
        override = {"scene": scene, "point_cache": cloth.point_cache}
        with bpy.context.temp_override(**override):
            bpy.ops.ptcache.bake(bake=True)
        print("CLOTH_BAKED", cloth.point_cache.is_baked)
    bpy.ops.wm.save_as_mainfile(filepath=blend, relative_remap=True)
    print("SAVED", blend)
    if args.no_render:
        return

    grain = plate_grain_sigma(plate_px)
    print("PLATE_GRAIN_SIGMA", round(grain, 4))
    tmp = os.path.join(out_dir, "passes")
    os.makedirs(tmp, exist_ok=True)
    comp_29 = None
    for t in [float(x) for x in args.times.split(",") if x]:
        frame = int(round(t * FPS))
        scene.frame_set(frame)
        tag = "t%s" % t
        # Background pass: the re-projected plate only, Standard view (plate pixels round-trip exactly).
        set_visibility(hero_objs, False)
        for p in proxies.values():
            p.visible_camera = True
        shadow_catcher.is_shadow_catcher = False
        r.film_transparent = False
        r.use_motion_blur = False
        scene.cycles.samples = 16
        scene.cycles.use_denoising = False
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        render_png(scene, os.path.join(tmp, "bg-%s.png" % tag))
        # Hero pass: proxies light/occlude but are invisible; sunlit road catches the shadow.
        set_visibility(hero_objs, True)
        for p in bg_only:
            p.visible_camera = False
        shadow_catcher.is_shadow_catcher = True
        r.film_transparent = True
        r.use_motion_blur = True
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Base Contrast"
        scene.view_settings.exposure = 0.0
        r.image_settings.color_mode = "RGBA"
        render_png(scene, os.path.join(tmp, "hero-%s.png" % tag))
        r.image_settings.color_mode = "RGB"
        out_png = os.path.join(out_dir, "frame-%s.png" % tag)
        comp = composite(os.path.join(tmp, "hero-%s.png" % tag), os.path.join(tmp, "bg-%s.png" % tag), out_png, grain, frame)
        print("RENDERED", out_png)
        if abs(t - 2.9) < 1e-6:
            comp_29 = comp
    if comp_29 is not None:
        side_by_side(plate_px, comp_29[::-1], os.path.join(out_dir, "compare-t2.9.png"))
        print("RENDERED", os.path.join(out_dir, "compare-t2.9.png"))


if __name__ == "__main__":
    main()
