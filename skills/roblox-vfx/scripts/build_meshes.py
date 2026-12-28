"""Model the solid parts in Blender: crystals with pre-cut shatter pieces, rocks and a katana.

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


def paint_uv(bm, scale, rng, edge=0.0):
    """Unwrap every face flat onto the paint, lined up with world up. Then inset it and send the border to the pale strip."""
    uv = bm.loops.layers.uv.verify()
    faces = list(bm.faces)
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
        for l in f.loops:
            p = l.vert.co
            if f in core:
                l[uv].uv = (0.02 + 0.82 * min(1, max(0, 0.5 + p.dot(t) * scale)), 0.03 + 0.94 * min(1, max(0, p.z * 0.92 + 0.02 + lift)))
            else:
                l[uv].uv = (0.96, 0.5)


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
