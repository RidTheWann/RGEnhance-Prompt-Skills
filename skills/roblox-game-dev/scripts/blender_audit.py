"""Read-only Blender mesh and rig inventory for the active view layer."""

import json
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector


def topology(mesh):
    """Count faces over four sides, vertices in no face and edges shared by no face or more than two."""
    used = set()
    faces_per_edge = Counter()
    for polygon in mesh.polygons:
        used.update(polygon.vertices)
        faces_per_edge.update(polygon.edge_keys)
    return {
        "ngons": sum(len(polygon.vertices) > 4 for polygon in mesh.polygons),
        "loose_vertices": len(mesh.vertices) - len(used),
        "non_manifold_edges": sum(faces_per_edge[edge.key] not in (1, 2) for edge in mesh.edges),
    }


def deform_groups(obj):
    """Indices of vertex groups named after deforming bones of the object's armature modifiers."""
    bones = set()
    for modifier in obj.modifiers:
        rig = getattr(modifier, "object", None) if modifier.type == "ARMATURE" else None
        if rig is not None and rig.type == "ARMATURE":
            bones.update(bone.name for bone in rig.data.bones if bone.use_deform)
    return {group.index for group in obj.vertex_groups if group.name in bones}


def influences(mesh, groups):
    """Largest number of weighted deform groups on one vertex, and vertices above four."""
    counts = [sum(g.group in groups and g.weight > 0 for g in vertex.groups) for vertex in mesh.vertices]
    return {"max_influences": max(counts, default=0), "over_4_influences": sum(c > 4 for c in counts)}


def inspect_mesh(obj, graph):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        raise RuntimeError(f"Cannot evaluate {obj.name}")
    try:
        mesh.calc_loop_triangles()
        bounds = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
        spans = [max(v[i] for v in bounds) - min(v[i] for v in bounds) for i in range(3)]
        return {
            "name": obj.name,
            "vertices": len(mesh.vertices),
            "triangles": len(mesh.loop_triangles),
            "zero_area_triangles": sum(t.area == 0 for t in mesh.loop_triangles),
            "world_box_span": spans,
            "world_determinant": evaluated.matrix_world.to_3x3().determinant(),
            "local_scale": list(obj.scale),
            "uv_layers": [uv.name for uv in mesh.uv_layers],
            "material_slots": [s.name for s in evaluated.material_slots],
            "armature_modifiers": [
                m.object.name if m.object else None
                for m in obj.modifiers if m.type == "ARMATURE"
            ],
            **topology(mesh),
            **influences(mesh, deform_groups(obj)),
        }
    finally:
        evaluated.to_mesh_clear()


def audit():
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    objects = sorted(bpy.context.view_layer.objects, key=lambda o: o.name)
    meshes = [inspect_mesh(obj, graph) for obj in objects if obj.type == "MESH"]
    return {
        "blender": bpy.app.version_string,
        "scene": scene.name,
        "layer": bpy.context.view_layer.name,
        "unit_system": scene.unit_settings.system,
        "unit_scale": scene.unit_settings.scale_length,
        "frame": scene.frame_current,
        "range_inclusive": [scene.frame_start, scene.frame_end],
        "fps": scene.render.fps / scene.render.fps_base,
        "markers": [{"name": m.name, "frame": m.frame} for m in scene.timeline_markers],
        "armatures": [
            {"name": obj.name, "bones": len(obj.data.bones),
             "roots": [b.name for b in obj.data.bones if b.parent is None],
             "deform_bones": sum(b.use_deform for b in obj.data.bones)}
            for obj in objects if obj.type == "ARMATURE"
        ],
        "meshes": meshes,
        "triangles": sum(mesh["triangles"] for mesh in meshes),
    }


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1 or Path(args[0]).suffix.lower() != ".json":
        raise SystemExit("Pass one new .json output path after --")
    payload = json.dumps(audit(), ensure_ascii=False, allow_nan=False, indent=2)
    with Path(args[0]).open("x", encoding="utf-8") as report:
        report.write(payload + "\n")
