"""Mesh kit for the great-hall-ny props: accumulate-then-bake builder + primitives.

Everything here is deterministic: randomness comes from `rng(name)` (crc32-seeded) and
mathutils Perlin noise sampled at seeded offsets. No images are ever read or written.

Conventions shared by every prop (see assets/great-hall-ny/fbx/MANIFEST.md):
  * metres, +Z up, the prop's front faces -Y;
  * one colour attribute "Wear" (RGBA, linear floats, per vertex):
        R  edge wear   (convex edges, chips, rubbed spots)
        G  cavity/grime (crevices, soot, oxide, scorch, dirt)
        B  per-asset "story" mask (wax runs, grease, burn, gilding, heat, …)
        A  per-element random id 0..1 (leaf, card, fruit, bulb, ornament)
  * UV0 "UVMap": world-scaled (1 UV unit = 1 m) unless the manifest says 0..1 (cards).
"""
import math
import random
import zlib

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

TAU = 2.0 * math.pi
WEAR_ATTR = "Wear"


# --------------------------------------------------------------------------- randomness
def rng(name, salt=0):
    """Deterministic RNG per asset name (Python's str hash is salted per process)."""
    return random.Random(zlib.crc32(name.encode()) * 7919 + salt)


def offset_for(name):
    """A seeded noise-space offset so two assets never share the same noise pattern."""
    r = rng(name, 17)
    return Vector((r.uniform(-500, 500), r.uniform(-500, 500), r.uniform(-500, 500)))


def fbm(p, octaves=3, lacunarity=2.0, gain=0.5):
    """Perlin fbm in roughly [-1, 1]."""
    total, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for _ in range(octaves):
        total += amp * noise.noise(Vector(p) * freq)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return total / norm


def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def clamp01(x):
    return min(1.0, max(0.0, x))


def lerp(a, b, t):
    return a + (b - a) * t


# --------------------------------------------------------------------------- builder
class MeshBuilder:
    """Collects vertices/faces/slots/UVs/colours, then bakes one Blender mesh object."""

    def __init__(self, name):
        self.name = name
        self.verts = []        # Vector
        self.cols = []         # [r, g, b, a]
        self.normal_hint = {}  # vertex index -> Vector (custom foliage normals)
        self.faces = []        # tuple of vertex indices
        self.face_mat = []     # slot index
        self.face_uv = []      # list of (u, v) per corner, or None -> box projection
        self.slots = []        # slot names in order

    # ---- low level
    def slot(self, name):
        if name not in self.slots:
            self.slots.append(name)
        return self.slots.index(name)

    def vert(self, co, col=(0.0, 0.0, 0.0, 0.0)):
        self.verts.append(Vector(co))
        self.cols.append(list(col))
        return len(self.verts) - 1

    def face(self, idx, mat, uv=None):
        self.faces.append(tuple(idx))
        self.face_mat.append(self.slot(mat))
        self.face_uv.append(uv)

    def tri_count(self):
        return sum(len(f) - 2 for f in self.faces)

    def mark(self):
        """(vertex count, face count) to later address a part that was just added."""
        return len(self.verts), len(self.faces)

    def transform(self, start, matrix):
        for i in range(start[0], len(self.verts)):
            self.verts[i] = matrix @ self.verts[i]
        rot = matrix.to_3x3().normalized()
        for i in list(self.normal_hint):
            if i >= start[0]:
                self.normal_hint[i] = (rot @ self.normal_hint[i]).normalized()

    def set_alpha(self, start, value):
        for i in range(start[0], len(self.verts)):
            self.cols[i][3] = value

    def paint(self, start, fn):
        """fn(co, col) -> col for every vertex added since `start`."""
        for i in range(start[0], len(self.verts)):
            self.cols[i] = list(fn(self.verts[i], self.cols[i]))

    def bounds(self):
        xs = [v.x for v in self.verts]
        ys = [v.y for v in self.verts]
        zs = [v.z for v in self.verts]
        return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))

    def drop_to_floor(self, center_xy=True):
        """Pivot at the base: lowest point on z = 0, footprint centred on the origin."""
        lo, hi = self.bounds()
        shift = Vector(((lo.x + hi.x) / 2 if center_xy else 0, (lo.y + hi.y) / 2 if center_xy else 0, lo.z))
        for i in range(len(self.verts)):
            self.verts[i] = self.verts[i] - shift

    # ---- wear from curvature (numpy, tessellation independent)
    def curvature(self):
        """Signed mean-curvature estimate per vertex in 1/m (convex > 0)."""
        V = np.array([tuple(v) for v in self.verts], dtype=np.float64)
        n = len(V)
        normals = np.zeros((n, 3))
        ei, ej = [], []
        for f in self.faces:
            a = V[f[0]]
            for k in range(1, len(f) - 1):
                b, c = V[f[k]], V[f[k + 1]]
                fn = np.cross(b - a, c - a)
                normals[f[0]] += fn
                normals[f[k]] += fn
                normals[f[k + 1]] += fn
            for k in range(len(f)):
                ei.append(f[k])
                ej.append(f[(k + 1) % len(f)])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        ei = np.array(ei + ej)
        ej_full = np.array(ej + ei[:len(ej)].tolist())
        d = V[ei] - V[ej_full]
        num = np.einsum("ij,ij->i", normals[ei], d)
        den = np.einsum("ij,ij->i", d, d)
        acc_num = np.zeros(n)
        acc_den = np.zeros(n)
        np.add.at(acc_num, ei, num)
        np.add.at(acc_den, ei, den)
        kappa = 2.0 * acc_num / np.maximum(acc_den, 1e-12)
        # two smoothing passes over the edge graph
        for _ in range(2):
            acc = np.zeros(n)
            cnt = np.zeros(n)
            np.add.at(acc, ei, kappa[ej_full])
            np.add.at(cnt, ei, 1)
            kappa = 0.5 * kappa + 0.5 * acc / np.maximum(cnt, 1)
        return kappa

    def curvature_wear(self, convex=(60.0, 300.0), concave=(40.0, 220.0), noise_scale=40.0,
                       r_gain=1.0, g_gain=1.0, start=(0, 0)):
        """R += convex edges, G += crevices, both broken up by noise (max-combined)."""
        kappa = self.curvature()
        off = offset_for(self.name + "wear")
        for i in range(start[0], len(self.verts)):
            p = self.verts[i] * noise_scale + off
            breakup = 0.55 + 0.45 * fbm(p, 3)
            r = smoothstep(*convex, kappa[i]) * breakup * r_gain
            g = smoothstep(*concave, -kappa[i]) * (0.6 + 0.4 * fbm(p * 0.7 + Vector((9, 1, 3)), 2)) * g_gain
            c = self.cols[i]
            c[0] = clamp01(max(c[0], r))
            c[1] = clamp01(max(c[1], g))

    # ---- bake
    def to_object(self, name=None, sharp_angle_deg=40.0, collection=None):
        name = name or self.name
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        mesh.update()
        for slot in self.slots:
            mesh.materials.append(get_material(slot))
        mesh.polygons.foreach_set("material_index", self.face_mat)
        mesh.polygons.foreach_set("use_smooth", [True] * len(self.faces))

        # UV: explicit per-corner or world-scaled box projection.
        uv_layer = mesh.uv_layers.new(name="UVMap")
        flat = []
        for f, uv in zip(self.faces, self.face_uv):
            if uv is None:
                uv = box_uv([self.verts[i] for i in f])
            for u, v in uv:
                flat += (u, v)
        uv_layer.data.foreach_set("uv", flat)

        attr = mesh.color_attributes.new(WEAR_ATTR, "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", [c for col in self.cols for c in col])
        mesh.color_attributes.active_color = attr
        mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index

        mesh.set_sharp_from_angle(angle=math.radians(sharp_angle_deg))
        if self.normal_hint:
            corner = [Vector(cn.vector) for cn in mesh.corner_normals]
            loops = []
            for li, loop in enumerate(mesh.loops):
                hint = self.normal_hint.get(loop.vertex_index)
                loops.append(tuple(hint) if hint is not None else tuple(corner[li]))
            mesh.normals_split_custom_set(loops)
        mesh.validate(clean_customdata=False)

        obj = bpy.data.objects.new(name, mesh)
        (collection or bpy.context.scene.collection).objects.link(obj)
        return obj


def box_uv(points):
    """World-scaled planar UV along the face's dominant axis (1 UV = 1 m)."""
    a, b, c = points[0], points[1], points[2]
    n = (b - a).cross(c - a)
    ax = max(range(3), key=lambda k: abs(n[k]))
    if ax == 0:
        return [(p.y, p.z) for p in points]
    if ax == 1:
        return [(p.x, p.z) for p in points]
    return [(p.x, p.y) for p in points]


_MATERIALS = {}


def get_material(name):
    """Plain named material; preview.py dresses it, the FBX only carries the slot name."""
    if name not in _MATERIALS:
        _MATERIALS[name] = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    return _MATERIALS[name]


# --------------------------------------------------------------------------- primitives
def lathe(mb, profile, segments, mat, disp=None, col=None, mat_fn=None, phase=0.0):
    """Revolve a (r, z) profile around +Z.

    Order the profile bottom-centre -> outward -> up the outside -> over the rim -> down the
    inside; normals then face outward/into the cavity correctly. r == 0 rows become poles.
    disp(co, angle, row) -> co, col(co, angle, row) -> rgba, mat_fn(row) -> slot of band row..row+1.
    """
    rows = []
    arc = [0.0]
    for k in range(1, len(profile)):
        (r0, z0), (r1, z1) = profile[k - 1], profile[k]
        arc.append(arc[-1] + math.hypot(r1 - r0, z1 - z0))
    u_len = TAU * max(r for r, _ in profile)
    for row, (r, z) in enumerate(profile):
        if r < 1e-7:
            co = Vector((0, 0, z))
            if disp:
                co = disp(co, 0.0, row)
            rows.append([mb.vert(co, col(co, 0.0, row) if col else (0, 0, 0, 0))])
            continue
        ring = []
        for j in range(segments):
            a = phase + TAU * j / segments
            co = Vector((r * math.cos(a), r * math.sin(a), z))
            if disp:
                co = disp(co, a, row)
            ring.append(mb.vert(co, col(co, a, row) if col else (0, 0, 0, 0)))
        rows.append(ring)
    for row in range(len(rows) - 1):
        lo, hi = rows[row], rows[row + 1]
        m = mat_fn(row) if mat_fn else mat
        v0, v1 = arc[row], arc[row + 1]
        for j in range(segments):
            j1 = (j + 1) % segments
            u0, u1 = u_len * j / segments, u_len * (j + 1) / segments
            if len(lo) == 1 and len(hi) == 1:
                continue
            if len(lo) == 1:
                mb.face((lo[0], hi[j1], hi[j]), m, [((u0 + u1) / 2, v0), (u1, v1), (u0, v1)])
            elif len(hi) == 1:
                mb.face((lo[j], lo[j1], hi[0]), m, [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)])
            else:
                mb.face((lo[j], lo[j1], hi[j1], hi[j]), m, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    return rows


def frames_along(points):
    """Parallel-transport frames (tangent, normal, binormal) along a polyline."""
    pts = [Vector(p) for p in points]
    tangents = []
    for i in range(len(pts)):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        t = b - a
        tangents.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = t0.cross(ref).normalized()
    frames = []
    for t in tangents:
        nrm = (nrm - t * nrm.dot(t))
        if nrm.length < 1e-9:
            nrm = t.orthogonal()
        nrm.normalize()
        frames.append((t, nrm, t.cross(nrm)))
    return pts, frames


def sweep(mb, points, radii, sides, mat, cap_start=True, cap_end=True, aspect=1.0, roll=0.0,
          col=None, normal_ref=None, uv_scale=1.0):
    """Tube along points. radii: scalar or per point. aspect squashes the binormal axis.
    normal_ref: optional fixed vector to orient the flat side (ribbons, leaves, bars)."""
    pts, frames = frames_along(points)
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    rings = []
    length = [0.0]
    for i in range(1, len(pts)):
        length.append(length[-1] + (pts[i] - pts[i - 1]).length)
    for i, (p, (t, n, b)) in enumerate(zip(pts, frames)):
        if normal_ref is not None:
            n = (Vector(normal_ref) - t * Vector(normal_ref).dot(t))
            n = n.normalized() if n.length > 1e-6 else frames[i][1]
            b = t.cross(n)
        ring = []
        for j in range(sides):
            a = roll + TAU * j / sides + (math.pi / sides if sides == 4 else 0.0)
            off = n * (math.cos(a) * radii[i]) + b * (math.sin(a) * radii[i] * aspect)
            co = p + off
            ring.append(mb.vert(co, col(co, i, j) if col else (0, 0, 0, 0)))
        rings.append(ring)
    circ = TAU * max(radii) * uv_scale
    for i in range(len(rings) - 1):
        for j in range(sides):
            j1 = (j + 1) % sides
            u0, u1 = circ * j / sides, circ * (j + 1) / sides
            v0, v1 = length[i] * uv_scale, length[i + 1] * uv_scale
            mb.face((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]), mat,
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    if cap_start and radii[0] > 1e-6:
        mb.face(tuple(reversed(rings[0])), mat)
    if cap_end and radii[-1] > 1e-6:
        mb.face(tuple(rings[-1]), mat)
    return rings


def sphere(mb, center, radii, nu, nv, mat, disp=None, col=None, matrix=None):
    """UV ellipsoid. disp(unit_dir, co) -> co lets callers sculpt it. Returns mark."""
    start = mb.mark()
    rx, ry, rz = radii if isinstance(radii, (tuple, list)) else (radii,) * 3
    profile = []
    for i in range(nv + 1):
        th = math.pi * i / nv
        profile.append((math.sin(th), -math.cos(th)))
    rows = []
    for i, (s, c) in enumerate(profile):
        if i in (0, nv):
            d = Vector((0, 0, c))
            co = Vector((0, 0, c * rz))
            if disp:
                co = disp(d, co)
            rows.append([mb.vert(co)])
            continue
        ring = []
        for j in range(nu):
            a = TAU * j / nu
            d = Vector((s * math.cos(a), s * math.sin(a), c))
            co = Vector((d.x * rx, d.y * ry, d.z * rz))
            if disp:
                co = disp(d, co)
            ring.append(mb.vert(co))
        rows.append(ring)
    u_len = TAU * max(rx, ry)
    for i in range(nv):
        lo, hi = rows[i], rows[i + 1]
        v0, v1 = math.pi * rz * i / nv, math.pi * rz * (i + 1) / nv
        for j in range(nu):
            j1 = (j + 1) % nu
            u0, u1 = u_len * j / nu, u_len * (j + 1) / nu
            if len(lo) == 1:
                mb.face((lo[0], hi[j1], hi[j]), mat, [((u0 + u1) / 2, v0), (u1, v1), (u0, v1)])
            elif len(hi) == 1:
                mb.face((lo[j], lo[j1], hi[0]), mat, [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)])
            else:
                mb.face((lo[j], lo[j1], hi[j1], hi[j]), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    m = Matrix.Translation(Vector(center))
    if matrix is not None:
        m = m @ matrix
    mb.transform(start, m)
    if col:
        mb.paint(start, col)
    return start


def ico(mb, center, radius, mat, subdiv=1, disp=None, col=None, matrix=None):
    """Icosphere (subdiv 0 = 20 tris, 1 = 80, 2 = 320)."""
    start = mb.mark()
    t = (1 + 5 ** 0.5) / 2
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
          (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    vs = [Vector(v).normalized() for v in vs]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
          (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
          (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(subdiv):
        cache = {}
        nf = []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                vs.append(((vs[a] + vs[b]) / 2).normalized())
                cache[key] = len(vs) - 1
            return cache[key]
        for a, b, c in fs:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        fs = nf
    base = len(mb.verts)
    for d in vs:
        co = d * radius
        if disp:
            co = disp(d, co)
        mb.vert(co)
    for f in fs:
        mb.face(tuple(base + i for i in f), mat)
    m = Matrix.Translation(Vector(center))
    if matrix is not None:
        m = m @ matrix
    mb.transform(start, m)
    if col:
        mb.paint(start, col)
    return start


def extrude_outline(mb, outline, depth, mat, side_mat=None, bevel_center=0.0, matrix=None, col=None):
    """Closed 2D outline (CCW, in XY) -> slab from z=0 to z=depth. bevel_center raises the
    front centre into a faceted pyramid (stars, leaves with a ridge)."""
    start = mb.mark()
    n = len(outline)
    cx = sum(p[0] for p in outline) / n
    cy = sum(p[1] for p in outline) / n
    front = [mb.vert((x, y, depth)) for x, y in outline]
    back = [mb.vert((x, y, 0.0)) for x, y in outline]
    fc = mb.vert((cx, cy, depth + bevel_center))
    bc = mb.vert((cx, cy, -bevel_center * 0.4))
    for i in range(n):
        i1 = (i + 1) % n
        mb.face((front[i], front[i1], fc), mat)
        mb.face((back[i1], back[i], bc), mat)
        mb.face((back[i], back[i1], front[i1], front[i]), side_mat or mat)
    if matrix is not None:
        mb.transform(start, matrix)
    if col:
        mb.paint(start, col)
    return start


def star_outline(points, r_outer, r_inner, phase=math.pi / 2):
    out = []
    for k in range(points * 2):
        a = phase + math.pi * k / points
        r = r_outer if k % 2 == 0 else r_inner
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def card(mb, base, direction, side, length, width, mat, bend=0.0, segments=2, col=(0, 0, 0, 0),
         normal_hint=None, taper=1.0):
    """Alpha card (needle spray). UV 0..1: u across (0.5 = stem), v base->tip.
    bend lowers the tip along -up (droop). normal_hint: outward vector for soft foliage."""
    direction = Vector(direction).normalized()
    side = Vector(side).normalized()
    up = side.cross(direction).normalized()
    if up.z < 0:
        up = -up
    rows = []
    for s in range(segments + 1):
        t = s / segments
        w = width * lerp(1.0, taper, t) * 0.5
        p = Vector(base) + direction * (length * t) - up * (bend * length * t * t)
        rows.append((mb.vert(p - side * w, col), mb.vert(p + side * w, col), t))
    for s in range(segments):
        (a0, b0, t0), (a1, b1, t1) = rows[s], rows[s + 1]
        mb.face((a0, b0, b1, a1), mat, [(0, t0), (1, t0), (1, t1), (0, t1)])
    if normal_hint is not None:
        face_n = side.cross(direction).normalized()
        if face_n.dot(Vector(normal_hint)) < 0:
            face_n = -face_n
        n = (Vector(normal_hint).normalized() * 0.65 + face_n * 0.35).normalized()
        for a, b, _ in rows:
            mb.normal_hint[a] = n
            mb.normal_hint[b] = n


def catmull(points, samples_per_seg):
    """Catmull-Rom resample of a control polyline."""
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


# --------------------------------------------------------------------------- numpy noise (heightfields)
def _hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise2(x, y, seed=0):
    """Value noise on numpy arrays, range [0, 1]."""
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    u = xf * xf * (3 - 2 * xf)
    v = yf * yf * (3 - 2 * yf)
    a = _hash2(xi, yi, seed)
    b = _hash2(xi + 1, yi, seed)
    c = _hash2(xi, yi + 1, seed)
    d = _hash2(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm2(x, y, octaves=4, seed=0):
    total = np.zeros_like(x, dtype=np.float64)
    amp, norm, freq = 1.0, 0.0, 1.0
    for o in range(octaves):
        total += amp * vnoise2(x * freq, y * freq, seed + o * 31)
        norm += amp
        amp *= 0.5
        freq *= 2.03
    return total / norm


def heightfield_mesh(mb, xs, zs, height, mat_of_face, back_y=0.0, col=None, uv_world=True):
    """Relief grid in the XZ plane facing -Y. height[iz, ix] >= 0 is the protrusion toward -Y.
    A closed slab: front relief + rim walls + flat back at y = back_y. Returns mark."""
    start = mb.mark()
    nz, nx = height.shape
    idx = np.zeros((nz, nx), dtype=np.int64)
    for iz in range(nz):
        for ix in range(nx):
            co = (xs[ix], back_y - height[iz, ix], zs[iz])
            idx[iz, ix] = mb.vert(co, col(ix, iz) if col else (0, 0, 0, 0))
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a, b, c, d = idx[iz, ix], idx[iz, ix + 1], idx[iz + 1, ix + 1], idx[iz + 1, ix]
            mb.face((a, b, c, d), mat_of_face(ix, iz))
    # rim walls and back
    ring = [idx[0, ix] for ix in range(nx)] + [idx[iz, nx - 1] for iz in range(1, nz)] + \
           [idx[nz - 1, ix] for ix in range(nx - 2, -1, -1)] + [idx[iz, 0] for iz in range(nz - 2, 0, -1)]
    back = [mb.vert((mb.verts[i].x, back_y, mb.verts[i].z), mb.cols[i]) for i in ring]
    edge_mat = mat_of_face(0, 0)
    for k in range(len(ring)):
        k1 = (k + 1) % len(ring)
        mb.face((ring[k1], ring[k], back[k], back[k1]), edge_mat)
    mb.face(tuple(reversed(back)), edge_mat)
    return start
