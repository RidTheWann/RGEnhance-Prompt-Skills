"""Exercise blender_audit's mesh counts without Blender by standing in for its modules."""
import importlib.util
import sys
import types
from pathlib import Path
from types import SimpleNamespace as NS

sys.modules["bpy"] = types.ModuleType("bpy")
mathutils = types.ModuleType("mathutils")
mathutils.Vector = tuple
sys.modules["mathutils"] = mathutils
path = Path(__file__).resolve().parent.parent / "skills" / "roblox-game-dev" / "scripts" / "blender_audit.py"
spec = importlib.util.spec_from_file_location("blender_audit", path)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def face(*verts):
    keys = [tuple(sorted((verts[i], verts[(i + 1) % len(verts)]))) for i in range(len(verts))]
    return NS(vertices=list(verts), edge_keys=keys)


def mesh(count, faces, wires=(), weights=None):
    keys = sorted({k for f in faces for k in f.edge_keys} | {tuple(sorted(e)) for e in wires})
    return NS(
        vertices=[NS(groups=[NS(group=g, weight=w) for g, w in (weights or {}).get(i, [])]) for i in range(count)],
        polygons=faces,
        edges=[NS(key=k) for k in keys],
    )


# A quad, a pentagon on one of its edges, a triangle on the same edge (three faces there),
# a wire edge, an isolated vertex and a separate hexagon.
full = [(g, 0.2) for g in range(5)]
shape = mesh(
    17,
    [face(0, 1, 2, 3), face(1, 4, 5, 6, 2), face(1, 2, 7), face(11, 12, 13, 14, 15, 16)],
    wires=[(8, 9)],
    weights={0: full, 1: full[:4] + [(9, 1.0)], 2: full[:4] + [(4, 0.0)], 3: full},
)
counts = audit.topology(shape)
assert counts == {"ngons": 2, "loose_vertices": 3, "non_manifold_edges": 2}, counts

bones = [NS(name=n, use_deform=True) for n in ("root", "arm", "hand", "leg", "foot")]
rig = NS(type="ARMATURE", data=NS(bones=bones + [NS(name="ik", use_deform=False)]))
names = ["root", "arm", "hand", "leg", "foot", "ik", "x", "y", "z", "mask"]
obj = NS(
    modifiers=[NS(type="ARMATURE", object=None), NS(type="SUBSURF"), NS(type="ARMATURE", object=rig)],
    vertex_groups=[NS(name=n, index=i) for i, n in enumerate(names)],
)
groups = audit.deform_groups(obj)
assert groups == {0, 1, 2, 3, 4}, groups
skin = audit.influences(shape, groups)
assert skin == {"max_influences": 5, "over_4_influences": 2}, skin
assert audit.influences(shape, set()) == {"max_influences": 0, "over_4_influences": 0}
assert audit.deform_groups(NS(modifiers=[], vertex_groups=[])) == set()

empty = mesh(0, [])
assert audit.topology(empty) == {"ngons": 0, "loose_vertices": 0, "non_manifold_edges": 0}
assert audit.influences(empty, groups) == {"max_influences": 0, "over_4_influences": 0}
print("ok")
