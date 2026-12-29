"""Model the solid parts in Blender: crystals with pre-cut shatter pieces, rocks, bedrock, a stone sword and a katana.

    blender -b --factory-startup --python-exit-code 1 --python build_meshes.py -- OUT.glb

Units are studs. Crystals stand on y=0 with height 1, so a kit scales them. UVs put faces in u 0..0.86 of the atlas
and the pale bevel lines in u 0.92..1.0, so one texture per mesh carries both paint and edge light.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
TAU = math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("Painted")


def publish(name, bm, origin=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    c = Vector(origin) if origin is not None else Vector()
    for v in bm.verts:
        v.co -= c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = c
    bpy.context.scene.collection.objects.link(ob)
    return ob


def paint_uv(bm, scale, rng, edge=0.0, patch=False, hard=0.0, vein=None):
    """Unwrap every face flat onto the paint, lined up with world up. Then inset it and send the border to the pale strip.
    With `patch` each face takes its own random piece of the paint, which keeps large objects sharp.
    With `hard` only edges that turn by more degrees than that get the pale strip. Edges for which `vein` is true glow instead."""
    uv = bm.loops.layers.uv.verify()
    faces = list(bm.faces)
    bm.edges.ensure_lookup_table()
    sharp = {e for e in bm.edges if len(e.link_faces) != 2 or math.degrees(e.calc_face_angle(3.2)) > hard}
    molten = {e for e in sharp if vein and vein(e)}
    maps = {}
    if edge > 0:
        # Inset width follows each face, so a sliver keeps a thin line instead of vanishing.
        for f in faces:
            w = edge * min(1.0, 2.2 * f.calc_area() / max(f.calc_perimeter(), 1e-6) / edge * 0.35)
            if w > 1e-4:
                bmesh.ops.inset_region(bm, faces=[f], thickness=w, use_even_offset=True)
    core = {f for f in faces if f.is_valid}
    for f in bm.faces:
        n = f.normal
        t = Vector((-n.y, n.x, 0))
        t = t.normalized() if t.length > 1e-4 else Vector((1, 0, 0))
        b = n.cross(t)
        lift = rng.random() * 0.02
        if patch and f in core:
            a, c = [v.co.dot(t) for v in f.verts], [v.co.dot(b) for v in f.verts]
            k = min(scale, 0.80 / max(max(a) - min(a), 1e-6), 0.92 / max(max(c) - min(c), 1e-6))
            u0, v0 = 0.02 + rng.random() * (0.82 - k * (max(a) - min(a))), 0.03 + rng.random() * (0.94 - k * (max(c) - min(c)))
            maps[f] = lambda p, t=t, b=b, k=k, u0=u0, v0=v0, a0=min(a), c0=min(c): (min(0.88, max(0.01, u0 + k * (p.dot(t) - a0))), min(0.99, max(0.01, v0 + k * (p.dot(b) - c0))))
            for l in f.loops:
                l[uv].uv = maps[f](l.vert.co)
            continue
        for l in f.loops:
            p = l.vert.co
            if f in core:
                l[uv].uv = (0.02 + 0.82 * min(1, max(0, 0.5 + p.dot(t) * scale)), 0.03 + 0.94 * min(1, max(0, p.z * 0.92 + 0.02 + lift)))
            else:
                l[uv].uv = (0.96, 0.5)
    # Borders along soft edges go back to the paint of the face they frame, borders along veins to the glowing corner.
    for f in bm.faces:
        if f in core or not maps:
            continue
        if any(e in molten for e in f.edges):
            for l in f.loops:
                l[uv].uv = (0.96, 0.04)
        elif not any(e in sharp for e in f.edges):
            home = next((q for e in f.edges for q in e.link_faces if q in maps), None)
            if home:
                for l in f.loops:
                    l[uv].uv = maps[home](l.vert.co)


def crystal(rng, name, sides=6, waist=0.15, shoulder=0.66):
    bm = bmesh.new()
    a0 = rng.uniform(0, TAU)
    ang = [a0 + TAU * (i + rng.uniform(-0.16, 0.16)) / sides for i in range(sides)]
    r = [waist * rng.uniform(0.78, 1.15) for _ in range(sides)]
    tip = Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 1.0))
    low = [bm.verts.new((math.cos(a) * k * 0.78, math.sin(a) * k * 0.78, 0)) for a, k in zip(ang, r)]
    top = [bm.verts.new((math.cos(a) * k, math.sin(a) * k, shoulder * rng.uniform(0.82, 1.14))) for a, k in zip(ang, r)]
    t = bm.verts.new(tip)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((low[i], low[j], top[j], top[i]))
        bm.faces.new((top[i], top[j], t))
    bm.faces.new(low[::-1])
    bmesh.ops.connect_verts_concave(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    whole = bm.copy()
    paint_uv(whole, 1.6, rng, 0.014)
    publish(name, whole)
    # Shatter pieces: Voronoi cells inside the solid, longer than they are wide.
    sites = [Vector((rng.uniform(-1, 1) * waist * 0.6, rng.uniform(-1, 1) * waist * 0.6, (i + rng.uniform(0.15, 0.85)) / 8)) for i in range(8)]
    k = 0
    for i, s in enumerate(sites):
        cell = bm.copy()
        for j, q in enumerate(sites):
            if i == j:
                continue
            geom = cell.verts[:] + cell.edges[:] + cell.faces[:]
            if not geom:
                break
            cut = bmesh.ops.bisect_plane(cell, geom=geom, plane_co=(s + q) / 2, plane_no=(q - s).normalized(), clear_outer=True)["geom_cut"]
            edges = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
            if edges:
                bmesh.ops.contextual_create(cell, geom=edges)
        if len(cell.verts) < 4:
            cell.free()
            continue
        bmesh.ops.recalc_face_normals(cell, faces=cell.faces)
        c = sum((v.co for v in cell.verts), Vector()) / len(cell.verts)
        paint_uv(cell, 1.6, rng, 0.012)
        publish(f"{name}_p{k}", cell, c)
        k += 1
    bm.free()
    return k


def rock(rng, name):
    bm = bmesh.new()
    for _ in range(16):
        d = Vector(rng.normal(size=3)).normalized()
        bm.verts.new((d.x * 0.5 * rng.uniform(0.75, 1), d.y * 0.5 * rng.uniform(0.75, 1), d.z * 0.36 * rng.uniform(0.75, 1)))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = list({e for e in res["geom_interior"] + res["geom_unused"] if isinstance(e, bmesh.types.BMVert)})
    bmesh.ops.delete(bm, geom=junk, context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.22, verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    paint_uv(bm, 0.8, rng, 0.022)
    publish(name, bm)


def slab(rng, name):
    """Broken floor tile, about 2 studs across: flat painted top, rough tapered sides."""
    n = int(rng.integers(5, 8))
    a = np.sort((np.arange(n) + rng.uniform(-0.32, 0.32, n)) / n * TAU)
    r = rng.uniform(0.72, 1.12, n)
    bm = bmesh.new()
    top = [bm.verts.new((r[i] * math.cos(a[i]), r[i] * math.sin(a[i]), 0.16)) for i in range(n)]
    mid = [bm.verts.new((r[i] * 1.04 * math.cos(a[i]), r[i] * 1.04 * math.sin(a[i]), 0.02 * rng.uniform(-1, 1))) for i in range(n)]
    low = [bm.verts.new((r[i] * rng.uniform(0.50, 0.80) * math.cos(a[i]), r[i] * rng.uniform(0.50, 0.80) * math.sin(a[i]), -0.30 * rng.uniform(0.7, 1.3))) for i in range(n)]
    bm.faces.new(top)
    bm.faces.new(low[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((mid[i], mid[j], top[j], top[i]))
        bm.faces.new((low[i], low[j], mid[j], mid[i]))
    bmesh.ops.connect_verts_nonplanar(bm, faces=bm.faces, angle_limit=0.02)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    paint_uv(bm, 0.42, rng, 0.03)
    publish(name, bm)


def colossus(rng, name):
    """A giant stone sword, tip down on z=0, height 1. Chipped blade, blunt guard, round pommel, pre-cut for its end."""
    def prism(rings, sides):
        bm = bmesh.new()
        rows = [[bm.verts.new((x, y, z)) for x, y in ring] for z, ring in rings]
        for a, b in zip(rows, rows[1:]):
            for i in range(sides):
                bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
        bmesh.ops.connect_verts_nonplanar(bm, faces=bm.faces, angle_limit=0.02)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return bm

    def blade(z, w):
        chip = lambda k=0.12: rng.uniform(1 - k, 1 + k * 0.4)
        t = 0.044 * min(1, w / 0.05)
        half = [(w * chip(0.22), 0.0), (w * 0.70 * chip(0.06), t * 0.80 * chip(0.1)), (w * 0.22 * chip(0.06), t * chip(0.06)), (0.0, t * 0.42), (-w * 0.22 * chip(0.06), t * chip(0.06)), (-w * 0.70 * chip(0.06), t * 0.80 * chip(0.1)), (-w * chip(0.22), 0.0)]
        return z, half + [(x * chip(0.04), -y * chip(0.08)) for x, y in half[1:-1]][::-1]
    parts = [prism([blade(0.0, 0.004)] + [blade(z, 0.034 + 0.092 * min(1, z / 0.17) + 0.012 * (z > 0.5)) for z in np.r_[0.05, 0.10 + np.sort(rng.uniform(-0.012, 0.012, 13) + np.arange(13) * 0.0535), 0.775]], 12)]
    ring = lambda z, a, b, n: (z, [(a * math.cos(TAU * i / n + 0.2), b * math.sin(TAU * i / n + 0.2)) for i in range(n)])
    parts.append(prism([ring(0.742, 0.215, 0.050, 8), ring(0.762, 0.262, 0.062, 8), ring(0.784, 0.225, 0.050, 8)], 8))
    parts.append(prism([ring(0.79, 0.034, 0.034, 6), ring(0.93, 0.030, 0.030, 6)], 6))
    parts.append(prism([ring(0.92, 0.030, 0.030, 7), ring(0.955, 0.062, 0.055, 7), ring(1.0, 0.030, 0.030, 7)], 7))
    whole = bmesh.new()
    for p in parts:
        me = bpy.data.meshes.new("tmp")
        p.to_mesh(me)
        whole.from_mesh(me)
        bpy.data.meshes.remove(me)
    # The groove down the middle of the blade is the vein.
    vein = lambda e: all(abs(v.co.x) < 1e-3 and v.co.z < 0.74 for v in e.verts) and abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-3
    look = dict(scale=5.0, rng=rng, edge=0.0042, patch=True, hard=33.0, vein=vein)
    paint_uv(whole, **look)
    publish(name, whole)
    cells = []
    marks = [0.0, 0.13, 0.24, 0.37, 0.47, 0.60, 0.775]
    for a, b in zip(marks, marks[1:]):
        cell = parts[0].copy()
        for z, up in ((a, -1), (b, 1)):
            tilt = Vector((rng.uniform(-0.5, 0.5), 0, up)).normalized()
            geom = cell.verts[:] + cell.edges[:] + cell.faces[:]
            if z in (0.0, 0.775) or not geom:
                continue
            cut = bmesh.ops.bisect_plane(cell, geom=geom, plane_co=(0, 0, z), plane_no=tilt, clear_outer=True)["geom_cut"]
            edges = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
            if edges:
                bmesh.ops.contextual_create(cell, geom=edges)
        cells.append(cell)
    for k, cell in enumerate(cells + parts[1:]):
        bmesh.ops.recalc_face_normals(cell, faces=cell.faces)
        c = sum((v.co for v in cell.verts), Vector()) / len(cell.verts)
        paint_uv(cell, **look)
        publish(f"{name}_p{k}", cell, c)
    parts[0].free()
    return len(cells) + len(parts) - 1


def crag(rng, name, blocks=11):
    """A bank of broken bedrock, height 1: blunt blocks tipped the same way along +Y, the tallest near the front, seams that glow.
    One mesh made for this size. A rock scaled up twenty times would show smeared paint."""
    whole = bmesh.new()
    seams = []
    for i in range(blocks):
        u = i / (blocks - 1)
        tall = (0.42 + 0.58 * math.exp(-((u - 0.30) / 0.30) ** 2)) * rng.uniform(0.78, 1.0) * (1 if i % 2 == 0 else 0.62)
        wide, deep = rng.uniform(0.15, 0.23) * (0.6 + 0.5 * tall), rng.uniform(0.11, 0.16) * (0.6 + 0.5 * tall)
        foot = Vector((rng.uniform(-0.10, 0.10) + (0.17 if i % 4 == 1 else -0.17 if i % 4 == 3 else 0), -0.62 + 1.30 * u, 0))
        tip, roll, yaw = rng.uniform(0.30, 0.52), rng.uniform(-0.16, 0.16), rng.uniform(-0.35, 0.35)
        n = int(rng.integers(6, 9))
        ang = [TAU * (j + rng.uniform(-0.18, 0.18)) / n + yaw for j in range(n)]
        base = [Vector((math.copysign(abs(math.cos(a)) ** 0.62, math.cos(a)) * wide, math.copysign(abs(math.sin(a)) ** 0.62, math.sin(a)) * deep, 0)) for a in ang]
        slope = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.7, 0.1), 0))
        rows, levels = [], [-0.22, 0.10, 0.34, 0.58, 0.80, 1.0]
        for r, z in enumerate(levels):
            shift = Vector((rng.uniform(-0.016, 0.016), rng.uniform(-0.016, 0.016), 0))
            k = (1.10, 1.06, 1.0, 0.98, 0.93, 0.74)[r]
            row = []
            for q in base:
                p = q * k * rng.uniform(0.90, 1.07) + shift
                h = z * tall + (p.dot(slope) * 0.55 if r >= 4 else 0) + (rng.uniform(-0.012, 0.012) if 0 < r < 4 else 0)
                x, y = p.x + math.sin(roll) * h, p.y + math.sin(tip) * h
                row.append(whole.verts.new(foot + Vector((x, y, h * math.cos(tip) - p.y * math.sin(tip) * 0.8))))
            rows.append(row)
        for r, (lo, up) in enumerate(zip(rows, rows[1:])):
            for j in range(n):
                whole.faces.new((lo[j], lo[(j + 1) % n], up[(j + 1) % n], up[j]))
        whole.faces.new(rows[-1])
        whole.faces.new(rows[0][::-1])
        level, start = int(rng.integers(1, 4)), int(rng.integers(0, n))
        for j in range(start, start + n // 2 + 1):      # a crack that runs part of the way round, then climbs a corner
            seams.append((rows[level][j % n], rows[level][(j + 1) % n]))
        seams.append((rows[level][start % n], rows[level + 1][start % n]))
    glow = {frozenset(tuple(round(c, 5) for c in v.co) for v in pair) for pair in seams}
    bmesh.ops.connect_verts_nonplanar(whole, faces=whole.faces, angle_limit=0.02)
    bmesh.ops.recalc_face_normals(whole, faces=whole.faces)
    top = max(v.co.z for v in whole.verts)
    vein = lambda e: frozenset(tuple(round(c, 5) for c in v.co) for v in e.verts) in glow
    paint_uv(whole, scale=2.6, rng=rng, edge=0.0065, patch=True, hard=24.0, vein=vein)
    for v in whole.verts:
        v.co /= top
    publish(name, whole)


def sweep(name, length, sections, bend, uv_u, z0=0.0, seg=26):
    """Loft a cross-section along +Z with a gentle bend toward -Y. sections(v) returns (x, y) points."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    rows = []
    for i in range(seg + 1):
        v = i / seg
        pts = sections(v)
        y = bend * (v * v)
        rows.append([bm.verts.new((x, yy + y, z0 + v * length)) for x, yy in pts])
    n = len(rows[0])
    for i in range(seg):
        for j in range(n):
            f = bm.faces.new((rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]))
            for l, (a, b) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (uv_u[a % n], b / seg)
    for cap in (rows[0][::-1], rows[-1]):
        f = bm.faces.new(cap)
        for l in f.loops:
            l[uv].uv = (uv_u[0], 0.5)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    publish(name, bm)


rng = np.random.default_rng(12)
pieces = {}
for i, (sides, waist, sh) in enumerate(((6, 0.150, 0.68), (5, 0.125, 0.74), (6, 0.180, 0.60), (5, 0.105, 0.80), (7, 0.200, 0.55))):
    pieces[f"crystal_{i}"] = crystal(rng, f"crystal_{i}", sides, waist, sh)
for i in range(5):
    rock(rng, f"rock_{i}")
for i in range(6):
    slab(rng, f"slab_{i}")
pieces["colossus"] = colossus(np.random.default_rng(77), "colossus")
for i, seed in enumerate((5, 31)):
    crag(np.random.default_rng(seed), f"crag_{i}")
# Katana: edge toward +Y, spine toward -Y, origin at the guard, blade up +Z
taper = lambda v: 1 - 0.18 * v - 0.80 * max(0, (v - 0.93) / 0.07) ** 1.6
sweep("katana_blade", 3.5, lambda v: [(0.0, 0.085 * taper(v)), (0.026 * taper(v), -0.02), (0.018, -0.075 * taper(v)), (-0.018, -0.075 * taper(v)), (-0.026 * taper(v), -0.02)], -0.32, (0.97, 0.55, 0.25, 0.25, 0.55))
ell = lambda a, b, n=10: [(a * math.cos(TAU * i / n), b * math.sin(TAU * i / n)) for i in range(n)]
sweep("katana_guard", 0.055, lambda v: ell(0.17, 0.20, 12), 0, [0.8] * 12, -0.06, 1)
sweep("katana_grip", 1.0, lambda v: ell(0.055 + 0.008 * math.sin(v * 40), 0.075 + 0.008 * math.sin(v * 40)), 0.02, [0.12, 0.3] * 5, -1.05, 40)
sweep("katana_sheath", 3.55, lambda v: ell(0.062, 0.115), -0.32, [0.1, 0.18] * 5, 0.0)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True, export_animations=False, export_materials="PLACEHOLDER")
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects for p in o.data.polygons)
print("MESHES", len(bpy.data.objects), "objects", tris, "triangles", pieces)
