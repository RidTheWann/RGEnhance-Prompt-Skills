"""Building blocks for stylised combat VFX in Blender 5.x.

Every piece is an ordinary object whose motion is baked to F-curves and whose look
is driven by three animated object properties that all materials read:

    heat   0 = cold, dark remains   1 = saturated colour   2 = white-hot
    erode  0 = whole                1 = dissolved away through noise
    t      local time in seconds, used to scroll noise

The same three numbers map directly onto colour-over-life, alpha erosion and
UV scrolling in Roblox, Unity, Unreal and Godot.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, geometry

FPS = 30
TAU = math.tau
HORIZON = (0.010, 0.020, 0.080)


# ---------------------------------------------------------------- easing

def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def seg(f, a, b):
    """0..1 progress of frame array f between frames a and b."""
    return clamp01((np.asarray(f, float) - a) / max(b - a, 1e-6))


def out_expo(x):
    x = clamp01(x)
    return np.where(x >= 1, 1.0, 1 - 2.0 ** (-9 * x))


def out_cubic(x):
    return 1 - (1 - clamp01(x)) ** 3


def in_cubic(x):
    return clamp01(x) ** 3


def in_quad(x):
    return clamp01(x) ** 2


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def out_back(x, s=1.9):
    x = clamp01(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def keys(f, pairs):
    """Piecewise linear curve through (frame, value) pairs."""
    return np.interp(np.asarray(f, float), [p[0] for p in pairs], [p[1] for p in pairs])


# ---------------------------------------------------------------- scene and animation

def reset(seed=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    return scene, np.random.default_rng(seed)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def new_obj(name, data, mat=None):
    obj = bpy.data.objects.new(name, data)
    if mat is not None and data is not None and hasattr(data, "materials"):
        if len(data.materials) == 0:
            for m in mat if isinstance(mat, (list, tuple)) else [mat]:
                data.materials.append(m)
    obj["heat"], obj["erode"], obj["t"], obj["seed"] = 1.0, 0.0, 0.0, 0.0
    return link(obj)


def bake(id_block, frames, **channels):
    """Write arrays straight to F-curves. Keys: loc, rot (euler), quat, scale, any '["prop"]' or RNA path."""
    paths = {"loc": "location", "rot": "rotation_euler", "quat": "rotation_quaternion"}
    frames = np.asarray(frames, float)
    ad = id_block.animation_data or id_block.animation_data_create()
    act = ad.action
    if act is None:
        act = bpy.data.actions.new(id_block.name)
        slot = act.slots.new(id_type=id_block.id_type, name=id_block.name)
        act.layers.new("L").strips.new(type="KEYFRAME")
        ad.action = act
        ad.action_slot = slot
    bag = act.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    if "quat" in channels:
        id_block.rotation_mode = "QUATERNION"
    for key, val in channels.items():
        path = paths.get(key, key)
        if path in ("heat", "erode", "t", "seed"):
            path = f'["{path}"]'
        val = np.asarray(val, float)
        if val.ndim == 0:
            val = np.full(len(frames), float(val))
        if key == "scale" and val.ndim == 1:
            val = np.repeat(val[:, None], 3, 1)
        cols = [(val, -1)] if val.ndim == 1 else [(val[:, i], i) for i in range(val.shape[1])]
        for col, idx in cols:
            fc = bag.fcurves.new(path) if idx < 0 else bag.fcurves.new(path, index=idx)
            if np.ptp(col) < 1e-7:
                fr, co = frames[:1], col[:1]
            else:
                # Drop keys that a straight line already explains.
                keep = np.ones(len(col), bool)
                keep[1:-1] = np.abs(col[1:-1] * 2 - col[:-2] - col[2:]) > 1e-5
                fr, co = frames[keep], col[keep]
            fc.keyframe_points.add(len(fr))
            fc.keyframe_points.foreach_set("co", np.stack([fr, co], 1).ravel())
            fc.keyframe_points.foreach_set("interpolation", np.full(len(fr), 1, np.int32))
            fc.update()


def visible(obj, start, end, total):
    """Render only on frames start <= f < end."""
    f, v = [0], [0.0 if start <= 0 < end else 1.0]
    for a, b in ((start, 0.0), (end, 1.0)):
        if 0 < a <= total:
            f.append(a)
            v.append(b)
    ad = obj.animation_data or obj.animation_data_create()
    if ad.action is None:
        bake(obj, [0], t=[0.0])
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    for path in ("hide_render", "hide_viewport"):
        fc = bag.fcurves.new(path)
        fc.keyframe_points.add(len(f))
        fc.keyframe_points.foreach_set("co", np.stack([f, v], 1).ravel())
        fc.keyframe_points.foreach_set("interpolation", np.zeros(len(f), np.int32))
        fc.update()


def quat_from_z(direction, roll=0.0):
    d = Vector(direction)
    if d.length < 1e-6:
        d = Vector((0, 0, 1))
    return d.to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), roll)


# ---------------------------------------------------------------- node helper

class Nodes:
    """Thin arithmetic wrapper so shaders read as expressions."""

    def __init__(self, tree):
        self.tree = tree
        self.n = tree.nodes
        self.l = tree.links

    def put(self, sock, v):
        if hasattr(v, "is_output"):
            self.l.new(v, sock)
        elif isinstance(v, (tuple, list)) and hasattr(sock.default_value, "__len__"):
            v = tuple(v)
            size = len(sock.default_value)
            sock.default_value = (v + (1.0,) * size)[:size]
        else:
            sock.default_value = v

    def node(self, kind, out=0, props=None, **inputs):
        nd = self.n.new(kind)
        for k, v in (props or {}).items():
            setattr(nd, k, v)
        for k, v in inputs.items():
            self.put(nd.inputs[int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")], v)
        return nd if out is None else nd.outputs[out]

    def m(self, op, a, b=0.0, c=0.0, clamp=False):
        nd = self.n.new("ShaderNodeMath")
        nd.operation = op
        nd.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            self.put(nd.inputs[i], v)
        return nd.outputs[0]

    def add(self, a, b): return self.m("ADD", a, b)
    def sub(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def div(self, a, b): return self.m("DIVIDE", a, b)
    def pow(self, a, b): return self.m("POWER", a, b)
    def sat(self, a): return self.m("ADD", a, 0.0, clamp=True)

    def step(self, x, lo, hi):
        """smoothstep(lo, hi, x)"""
        nd = self.n.new("ShaderNodeMapRange")
        nd.interpolation_type = "SMOOTHSTEP"
        for i, v in enumerate((x, lo, hi, 0.0, 1.0)):
            self.put(nd.inputs[i], v)
        return nd.outputs[0]

    def attr(self, name, kind="OBJECT", out="Factor"):
        nd = self.n.new("ShaderNodeAttribute")
        nd.attribute_type = kind
        nd.attribute_name = name
        return nd.outputs[out] if out in nd.outputs else nd.outputs["Fac"]

    def uv(self):
        nd = self.n.new("ShaderNodeUVMap")
        s = self.n.new("ShaderNodeSeparateXYZ")
        self.l.new(nd.outputs[0], s.inputs[0])
        return s.outputs[0], s.outputs[1]

    def xyz(self, x, y, z=0.0):
        nd = self.n.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(nd.inputs[i], v)
        return nd.outputs[0]

    def noise(self, vec, scale=1.0, detail=2.0, rough=0.5, w=None, distort=0.0):
        nd = self.n.new("ShaderNodeTexNoise")
        nd.noise_dimensions = "4D" if w is not None else "3D"
        self.put(nd.inputs["Vector"], vec)
        if w is not None:
            self.put(nd.inputs["W"], w)
        nd.inputs["Scale"].default_value = scale
        nd.inputs["Detail"].default_value = detail
        nd.inputs["Roughness"].default_value = rough
        nd.inputs["Distortion"].default_value = distort
        return nd.outputs[0]

    def ramp(self, fac, stops):
        nd = self.n.new("ShaderNodeValToRGB")
        cr = nd.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (*c, 1.0) if len(c) == 3 else c
        self.put(nd.inputs[0], fac)
        return nd.outputs[0]


def material(name):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.node_tree.nodes.clear()
    for attr, val in (("surface_render_method", "BLENDED"), ("use_backface_culling", False)):
        if hasattr(mat, attr):
            setattr(mat, attr, val)
    try:
        mat.cycles.emission_sampling = "NONE"   # point lights do the lighting, as in a game
    except AttributeError:
        pass
    return mat, Nodes(mat.node_tree)


def finish(N, color, strength, alpha):
    em = N.node("ShaderNodeEmission", Color=color, Strength=strength)
    tr = N.node("ShaderNodeBsdfTransparent")
    mix = N.node("ShaderNodeMixShader", i0=alpha, i1=tr, i2=em)
    N.node("ShaderNodeOutputMaterial", out=None, Surface=mix)


class Palette:
    """Value first, then hue: dark remains -> deep -> hue -> tint -> white core."""

    def __init__(self, dark, deep, hue, tint, core=None):
        # The core keeps some hue. It still clips to white on screen, but the bloom around it comes out coloured.
        self.dark, self.deep, self.hue, self.tint = dark, deep, hue, tint
        self.core = core or tuple(0.42 + 0.58 * c for c in tint)

    def stops(self):
        return [(0.0, self.dark), (0.24, self.deep), (0.50, self.hue), (0.76, self.tint), (0.97, self.core)]


def heat_out(N, pal, heat, gain=1.0):
    """heat 0..2 to (colour, strength). Strength stays near 1 until the tint, so hue survives and only the core clips."""
    k = N.sat(N.mul(heat, 0.5))
    col = N.ramp(k, pal.stops())
    strength = N.add(0.85, N.mul(N.pow(k, 4.0), 6.0 * gain))
    return col, strength


# ---------------------------------------------------------------- materials

def mat_curtain(pal, name="Curtain", streak=9.0, ring=True, scroll=2.6, height_var=0.55, gain=1.0):
    """Rising energy wall: streaks stretched along V, scrolled upward, eaten away from the top."""
    mat, N = material(name)
    u, v = N.uv()
    heat, erode, t, seed = (N.attr(a) for a in ("heat", "erode", "t", "seed"))
    if ring:
        ang = N.mul(u, TAU)
        cx, cy = N.m("COSINE", ang), N.m("SINE", ang)
    else:
        cx, cy = u, 0.37
    wall = N.xyz(N.mul(cx, streak), N.mul(cy, streak), N.sub(N.mul(v, 1.15), N.mul(t, scroll)))
    fine = N.noise(wall, 1.0, 3.0, 0.62, w=seed)
    low = N.noise(N.xyz(N.mul(cx, streak * 0.33), N.mul(cy, streak * 0.33), N.mul(t, 0.9)), 1.0, 1.0, 0.5, w=N.add(seed, 9.0))
    crest = N.add(1.0 - height_var, N.mul(N.step(low, 0.33, 0.68), height_var))
    fall = N.sub(1.0, N.div(v, crest))
    body = N.add(N.mul(fall, 1.05), N.mul(N.sub(fine, 0.5), 1.7))
    lo = N.mul(erode, 1.55)
    alpha = N.step(body, N.add(lo, 0.02), N.add(lo, 0.50))
    alpha = N.mul(alpha, N.step(v, 0.0, 0.02))
    if not ring:
        side = N.mul(N.mul(u, N.sub(1.0, u)), 4.0)
        alpha = N.mul(alpha, N.step(N.add(side, N.mul(N.sub(fine, 0.5), 0.8)), 0.12, 0.55))
    local = N.mul(heat, N.add(0.34, N.add(N.mul(N.pow(N.sat(fall), 1.7), 0.72), N.mul(N.sub(fine, 0.5), 0.75))))
    col, s = heat_out(N, pal, local, gain)
    finish(N, col, s, N.mul(alpha, 0.93))
    return mat


def mat_slash(pal, name="Slash"):
    """Crescent: u runs tail to tip, v runs inner to outer edge. t is the reveal head, erode eats the tail."""
    mat, N = material(name)
    u, v = N.uv()
    heat, erode, t, seed = (N.attr(a) for a in ("heat", "erode", "t", "seed"))
    fibre = N.noise(N.xyz(N.mul(u, 1.6), N.mul(v, 13.0), seed), 1.0, 3.0, 0.65)
    soft = N.noise(N.xyz(N.mul(u, 7.0), N.mul(v, 3.0), N.add(seed, 4.0)), 1.0, 2.0, 0.5)
    head = N.sub(1.0, N.step(u, N.sub(t, 0.03), t))
    tail = N.step(N.add(u, N.mul(N.sub(fibre, 0.5), 0.55)), N.sub(N.mul(erode, 1.5), 0.32), N.mul(erode, 1.5))
    inner = N.step(N.add(v, N.mul(N.sub(fibre, 0.5), 0.9)), 0.10, 0.62)
    alpha = N.mul(N.mul(head, tail), inner)
    rim = N.step(v, 0.45, 0.93)
    local = N.mul(heat, N.add(0.30, N.add(N.mul(rim, 0.62), N.mul(N.sub(soft, 0.5), 0.5))))
    col, s = heat_out(N, pal, local, 1.15)
    finish(N, col, s, alpha)
    return mat


def mat_cut(pal, name="Cut"):
    """Double-edged stroke: white spine, coloured fringe, thins toward the spine as erode grows."""
    mat, N = material(name)
    u, v = N.uv()
    heat, erode, seed = (N.attr(a) for a in ("heat", "erode", "seed"))
    fibre = N.noise(N.xyz(N.mul(u, 2.2), N.mul(v, 15.0), seed), 1.0, 3.0, 0.65)
    d = N.m("ABSOLUTE", N.sub(N.mul(v, 2.0), 1.0))
    spine = N.sub(1.0, d)
    val = N.add(spine, N.mul(N.sub(fibre, 0.5), 0.55))
    alpha = N.step(val, N.mul(erode, 1.2), N.add(N.mul(erode, 1.2), 0.22))
    col, s = heat_out(N, pal, N.mul(heat, N.add(0.28, N.mul(N.pow(N.sat(spine), 1.1), 0.95))), 1.1)
    finish(N, col, s, alpha)
    return mat


def mat_solid(pal, name="Shard", rim=True, gain=1.0):
    """Faceted energy solid. Face tint comes from normals, so flat shading reads as facets."""
    mat, N = material(name)
    heat, erode, seed = (N.attr(a) for a in ("heat", "erode", "seed"))
    geo = N.node("ShaderNodeNewGeometry", out=None)
    facet = N.node("ShaderNodeVectorMath", out=1, props={"operation": "DOT_PRODUCT"},
                   i0=geo.outputs["True Normal"], i1=(0.35, -0.62, 0.70))
    grad = N.attr("k", "GEOMETRY")
    local = N.mul(heat, N.add(N.mul(grad, 0.55), N.add(0.32, N.mul(facet, 0.34))))
    if rim:
        fres = N.node("ShaderNodeLayerWeight", out=1, Blend=0.35)
        local = N.add(local, N.mul(N.mul(N.pow(fres, 2.0), 0.55), heat))
    tc = N.node("ShaderNodeTexCoord", out="Object")
    nz = N.noise(tc, 2.6, 2.0, 0.6, w=seed)
    edge = N.sub(nz, N.sub(N.mul(erode, 1.0), 0.18))
    alpha = N.step(edge, 0.10, 0.13)
    burn = N.mul(N.sub(1.0, N.step(edge, 0.13, 0.24)), N.step(erode, 0.02, 0.15))
    local = N.add(local, N.mul(burn, 1.0))
    col, s = heat_out(N, pal, local, gain)
    finish(N, col, s, alpha)
    return mat


def mat_edge(pal, name="Edge", gain=1.3):
    """Glowing bevel of a shard. Stays one step hotter than the face next to it."""
    mat, N = material(name)
    heat, erode, seed = (N.attr(a) for a in ("heat", "erode", "seed"))
    tc = N.node("ShaderNodeTexCoord", out="Object")
    nz = N.noise(tc, 2.6, 2.0, 0.6, w=seed)
    alpha = N.step(N.sub(nz, N.sub(N.mul(erode, 1.0), 0.18)), 0.10, 0.13)
    col, s = heat_out(N, pal, N.add(N.mul(heat, 0.95), 0.32), gain)
    finish(N, col, s, alpha)
    return mat


def mat_blade(pal, name="Blade"):
    """Dark steel whose cutting edges carry the energy. k marks the edge."""
    mat, N = material(name)
    heat, erode, seed = (N.attr(a) for a in ("heat", "erode", "seed"))
    k = N.attr("k", "GEOMETRY")
    geo = N.node("ShaderNodeNewGeometry", out=None)
    facet = N.node("ShaderNodeVectorMath", out=1, props={"operation": "DOT_PRODUCT"}, i0=geo.outputs["True Normal"], i1=(-0.55, -0.62, 0.55))
    tc = N.node("ShaderNodeTexCoord", out="Object")
    pamor = N.noise(tc, 5.5, 3.0, 0.6, w=seed, distort=1.6)      # damascus pattern
    flat = N.add(0.05, N.add(N.mul(N.sat(facet), 0.30), N.mul(N.step(pamor, 0.52, 0.56), 0.07)))
    local = N.mul(heat, N.add(flat, N.mul(N.step(k, 0.40, 0.95), 1.35)))
    local = N.add(local, N.mul(N.step(heat, 1.5, 2.0), 0.55))    # whole blade flares on a hit
    nz = N.noise(tc, 2.6, 2.0, 0.6, w=seed)
    alpha = N.step(N.sub(nz, N.sub(erode, 0.18)), 0.10, 0.13)
    col, s = heat_out(N, pal, local, 0.9)
    finish(N, col, s, alpha)
    return mat


def mat_spark(pal, name="Spark"):
    """Comet: white head, coloured body, transparent tail. k is 0 at the tail and 1 at the head."""
    mat, N = material(name)
    heat = N.attr("heat")
    k = N.attr("k", "GEOMETRY")
    col, s = heat_out(N, pal, N.mul(heat, N.add(0.26, N.mul(N.pow(k, 2.6), 1.0))), 1.3)
    finish(N, col, s, N.mul(N.pow(k, 0.9), N.step(heat, 0.0, 0.35)))
    return mat


def mat_halo(pal, name="Halo"):
    """Soft coloured sleeve around a white line. Cheap stand-in for bloom where an engine has none."""
    mat, N = material(name)
    heat = N.attr("heat")
    face = N.node("ShaderNodeLayerWeight", out=1, Blend=0.5)
    alpha = N.mul(N.pow(N.sub(1.0, face), 2.4), 0.62)
    col, s = heat_out(N, pal, N.mul(heat, 0.55), 1.0)
    finish(N, col, s, alpha)
    return mat


def mat_flash(pal, name="Flash", points=9.0, thin=6.0):
    """Star burst card. The silhouette for the one or two frames that sell the hit."""
    mat, N = material(name)
    u, v = N.uv()
    heat, erode, seed = (N.attr(a) for a in ("heat", "erode", "seed"))
    x, y = N.mul(N.sub(u, 0.5), 2.0), N.mul(N.sub(v, 0.5), 2.0)
    r = N.m("SQRT", N.add(N.mul(x, x), N.mul(y, y)))
    a = N.m("ARCTAN2", y, x)
    spike = N.noise(N.xyz(N.mul(N.m("COSINE", a), points * 0.62), N.mul(N.m("SINE", a), points * 0.62), seed), 1.0, 1.0, 0.7)
    reach = N.add(0.10, N.mul(N.pow(N.step(spike, 0.34, 0.76), 1.6), 0.88))
    body = N.sub(1.0, N.div(r, reach))
    alpha = N.step(body, N.mul(erode, 0.9), N.add(N.mul(erode, 0.9), 0.30))
    col, s = heat_out(N, pal, N.mul(heat, N.add(0.30, N.mul(N.sat(body), 1.15))), 1.2)
    finish(N, col, s, alpha)
    return mat


def mat_ring(pal, name="Ring"):
    """Ground shock ring on an annulus. v runs from the inner to the outer edge."""
    mat, N = material(name)
    u, v = N.uv()
    heat, erode, t, seed = (N.attr(a) for a in ("heat", "erode", "t", "seed"))
    ang = N.mul(u, TAU)
    cx, cy = N.m("COSINE", ang), N.m("SINE", ang)
    n = N.noise(N.xyz(N.mul(cx, 13.0), N.mul(cy, 13.0), N.sub(N.mul(v, 0.9), N.mul(t, 1.2))), 1.0, 3.0, 0.7, w=seed)
    gap = N.noise(N.xyz(N.mul(cx, 2.3), N.mul(cy, 2.3), 0.0), 1.0, 1.0, 0.5, w=N.add(seed, 5.0))
    band = N.mul(N.pow(v, 2.2), N.sub(1.0, N.step(N.add(v, N.mul(N.sub(n, 0.5), 0.30)), 0.80, 1.0)))
    val = N.add(band, N.add(N.mul(N.sub(n, 0.5), 1.5), N.mul(N.sub(gap, 0.5), 0.9)))
    lo = N.add(0.20, N.mul(erode, 1.1))
    alpha = N.step(val, lo, N.add(lo, 0.42))
    col, s = heat_out(N, pal, N.mul(heat, N.add(0.22, N.mul(val, 0.62))), 0.8)
    finish(N, col, s, N.mul(alpha, 0.9))
    return mat


def mat_cracks(pal, name="Cracks", scale=1.15, reach=4.0):
    """Glowing fissures. t is the radius the crack front has reached, heat cools the lava."""
    mat, N = material(name)
    heat, erode, t = (N.attr(a) for a in ("heat", "erode", "t"))
    u, v = N.uv()
    warp = N.noise(N.xyz(u, v, 0.0), 1.7, 2.0, 0.5)
    vec = N.xyz(N.add(u, N.mul(warp, 0.55)), N.add(v, N.mul(warp, 0.35)), 0.0)
    vor = N.node("ShaderNodeTexVoronoi", out=0, props={"feature": "DISTANCE_TO_EDGE", "voronoi_dimensions": "2D"},
                 Vector=vec, Scale=scale)
    r = N.m("SQRT", N.add(N.mul(u, u), N.mul(v, v)))
    front = N.sub(1.0, N.step(r, N.sub(t, 1.1), N.add(t, 0.05)))
    taper = N.sub(1.0, N.mul(0.78, N.step(r, 0.0, reach)))
    width = N.mul(N.mul(0.080, taper), N.mul(front, N.sub(1.0, N.mul(erode, 1.0))))
    line = N.sub(1.0, N.step(vor, N.mul(width, 0.30), N.add(width, 0.0005)))
    alpha = N.mul(line, N.step(front, 0.02, 0.2))
    col, s = heat_out(N, pal, N.mul(N.mul(heat, taper), N.add(0.34, N.mul(N.sub(1.0, N.step(vor, 0.0, 0.045)), 0.66))), 0.8)
    finish(N, col, s, alpha)
    return mat


def mat_smoke(pal, body, name="Smoke"):
    """Lit puff with fire in its folds. Heat dies first, then the puff erodes instead of fading."""
    mat, N = material(name)
    heat, erode, t, seed = (N.attr(a) for a in ("heat", "erode", "t", "seed"))
    tc = N.node("ShaderNodeTexCoord", out="Object")
    big = N.noise(tc, 1.35, 3.0, 0.6, w=N.add(seed, N.mul(t, 0.35)))
    fine = N.noise(tc, 3.4, 3.0, 0.65, w=N.add(seed, N.mul(t, 0.5)))
    geo = N.node("ShaderNodeNewGeometry", out=None)
    sun = N.node("ShaderNodeVectorMath", out=1, props={"operation": "DOT_PRODUCT"},
                 i0=geo.outputs["Normal"], i1=(-0.30, -0.45, 0.84))
    lit = N.step(N.add(sun, N.mul(N.sub(fine, 0.5), 0.9)), -0.15, 0.75)
    grey = N.node("ShaderNodeMix", out=2, props={"data_type": "RGBA"}, i0=lit,
                  i6=(*[c * 0.22 for c in body], 1.0), i7=(*body, 1.0))
    val = N.add(N.mul(big, 0.65), N.mul(fine, 0.35))
    lo = N.add(N.mul(erode, 0.80), 0.02)
    alpha = N.step(val, lo, N.add(lo, 0.20))
    fold = N.mul(heat, N.add(0.10, N.mul(N.sub(big, 0.36), 3.9)))
    fold = N.m("MAXIMUM", fold, 0.0)
    col, s = heat_out(N, pal, fold, 0.8)
    glow = N.step(fold, 0.06, 0.55)
    dif = N.node("ShaderNodeBsdfDiffuse", Color=grey)
    selfl = N.node("ShaderNodeEmission", Color=grey, Strength=0.55)
    base = N.node("ShaderNodeAddShader", i0=dif, i1=selfl)
    em = N.node("ShaderNodeEmission", Color=col, Strength=s)
    mix = N.node("ShaderNodeMixShader", i0=glow, i1=base, i2=em)
    tr = N.node("ShaderNodeBsdfTransparent")
    face = N.node("ShaderNodeLayerWeight", out=1, Blend=0.5)
    alpha = N.mul(N.mul(alpha, 0.94), N.sub(1.0, N.step(N.add(face, N.mul(N.sub(fine, 0.5), 0.7)), 0.45, 0.98)))
    N.node("ShaderNodeOutputMaterial", out=None, Surface=N.node("ShaderNodeMixShader", i0=alpha, i1=tr, i2=mix))
    return mat


def mat_void(name="Void"):
    """Soft black ball. Spending three or four frames in the dark makes the next white frame hit harder."""
    mat, N = material(name)
    heat = N.attr("heat")
    face = N.node("ShaderNodeLayerWeight", out=1, Blend=0.5)
    alpha = N.mul(N.pow(N.sub(1.0, face), 1.7), heat)
    tr = N.node("ShaderNodeBsdfTransparent")
    em = N.node("ShaderNodeEmission", Color=(0.0, 0.0, 0.004, 1), Strength=0.0)
    N.node("ShaderNodeOutputMaterial", out=None, Surface=N.node("ShaderNodeMixShader", i0=N.sat(alpha), i1=tr, i2=em))
    return mat


def mat_rock(name="Rock", color=(0.030, 0.032, 0.046)):
    mat, N = material(name)
    tc = N.node("ShaderNodeTexCoord", out="Object")
    n = N.noise(tc, 3.0, 4.0, 0.6)
    col = N.ramp(n, [(0.25, tuple(c * 0.45 for c in color)), (0.8, tuple(c * 1.7 for c in color))])
    b = N.node("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=0.78)
    N.node("ShaderNodeOutputMaterial", out=None, Surface=b)
    return mat


def mat_floor(name="Floor", tile=1.0):
    """Slate tiles in rest-position UVs, so broken slabs still line up with the floor they came from."""
    mat, N = material(name)
    u, v = N.uv()
    vec = N.xyz(u, v, 0.0)
    fx = N.m("PINGPONG", N.div(u, tile), 0.5)
    fy = N.m("PINGPONG", N.div(v, tile), 0.5)
    gap = N.step(N.m("MINIMUM", fx, fy), 0.012, 0.035)
    cell = N.node("ShaderNodeTexWhiteNoise", props={"noise_dimensions": "2D"},
                  Vector=N.xyz(N.m("FLOOR", N.div(u, tile)), N.m("FLOOR", N.div(v, tile)), 0.0))
    grime = N.noise(vec, 0.55, 4.0, 0.6)
    val = N.mul(N.add(0.62, N.add(N.mul(cell, 0.30), N.mul(grime, 0.42))), N.add(0.32, N.mul(gap, 0.68)))
    col = N.ramp(N.mul(val, 0.75), [(0.0, (0.004, 0.005, 0.012)), (1.0, (0.070, 0.078, 0.128))])
    rough = N.add(0.34, N.mul(grime, 0.30))
    bump = N.node("ShaderNodeBump", Strength=0.35, Distance=0.05, Height=N.add(gap, N.mul(grime, 0.25)))
    b = N.node("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=rough, Normal=bump)
    dist = N.node("ShaderNodeCameraData", out="View Distance")
    fog = N.node("ShaderNodeEmission", Color=(*HORIZON, 1), Strength=1.0)
    N.node("ShaderNodeOutputMaterial", out=None, Surface=N.node("ShaderNodeMixShader", i0=N.step(dist, 16.0, 62.0), i1=b, i2=fog))
    return mat


def mat_plain(name, color, rough=0.6, metal=0.0):
    mat, N = material(name)
    b = N.node("ShaderNodeBsdfPrincipled", Base_Color=(*color, 1), Roughness=rough, Metallic=metal)
    N.node("ShaderNodeOutputMaterial", out=None, Surface=b)
    return mat


# ---------------------------------------------------------------- meshes

def mesh(name, verts, faces, uvs=None, k=None, smooth_shade=False, mat_index=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        idx = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", idx)
        layer.data.foreach_set("uv", np.asarray(uvs, np.float32)[idx].ravel())
    if k is not None:
        a = me.attributes.new("k", "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(k, np.float32))
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth_shade))
    if mat_index is not None:
        me.polygons.foreach_set("material_index", np.asarray(mat_index, np.int32))
    me.update()
    return me


def grid_strip(name, fn, nu, nv, wrap=False):
    """Mesh from fn(u, v) -> xyz with matching UVs. UVs stay continuous across the seam."""
    vs, uv, fs = [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu, j / nv
            vs.append(fn(u, v))
            uv.append((u, v))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            fs.append((a, a + nv + 1, a + nv + 2, a + 1))
    return mesh(name, vs, fs, uv, k=[p[1] for p in uv], smooth_shade=True)


def me_curtain(r0=1.0, flare=0.55, h=1.0, nu=96, nv=14, power=1.6):
    return grid_strip("Curtain", lambda u, v: ((r0 + flare * v ** power) * math.cos(TAU * u),
                                               (r0 + flare * v ** power) * math.sin(TAU * u), h * v), nu, nv)


def me_tongue(bend=0.35, nu=8, nv=14):
    """Single flame card, slightly cupped and leaning back so it catches different angles."""
    return grid_strip("Tongue", lambda u, v: ((u - 0.5), bend * v ** 1.7 - 0.25 * (1 - (2 * u - 1) ** 2), v), nu, nv)


def me_ring(inner=0.35, nu=96, nv=8):
    return grid_strip("Ring", lambda u, v: ((inner + (1 - inner) * v) * math.cos(TAU * u),
                                            (inner + (1 - inner) * v) * math.sin(TAU * u), 0.0), nu, nv)


def me_card():
    return mesh("Card", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)],
                [(0, 0), (1, 0), (1, 1), (0, 1)])


def me_crescent(arc=2.5, radius=1.0, width=0.42, bowl=0.10, nu=72, nv=10):
    """Blade arc in the XZ plane, widest past the middle and pinched at both ends."""
    def fn(u, v):
        a = (u - 0.5) * arc
        w = width * (math.sin(math.pi * u ** 0.80) ** 0.85)
        r = radius - w * (1 - v)
        return (r * math.sin(a), bowl * (1 - v) * w * 4, r * math.cos(a) - radius * 0.30)
    return grid_strip("Crescent", fn, nu, nv)


def me_cut(nu=48, nv=8, bow=0.05):
    """Straight lens-shaped cut along X from -1 to 1, unit half height. The crossing strokes on a hit."""
    def fn(u, v):
        x = 2 * u - 1
        w = (1 - abs(x) ** 1.7)
        return (x, 0.0, (2 * v - 1) * w + bow * (1 - x * x))
    return grid_strip("Cut", fn, nu, nv)


def me_spark(sides=6):
    """Teardrop along +Z with its head at z=0 and its tail behind it."""
    prof = [(-1.0, 0.0), (-0.70, 0.018), (-0.38, 0.038), (-0.12, 0.056), (-0.02, 0.046), (0.07, 0.0)]
    vs, ks, fs = [], [], []
    for z, r in prof:
        for s in range(sides):
            a = TAU * s / sides
            vs.append((r * math.cos(a), r * math.sin(a), z))
            ks.append((z + 1.0) / 1.07)
    for i in range(len(prof) - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            fs.append((a, b, b + sides, a + sides))
    return mesh("Spark", vs, fs, k=ks, smooth_shade=True)


def bevel_faces(verts, faces, inset=0.13):
    """Split every face into an inner panel (slot 0) and a glowing border (slot 1)."""
    vs, fs, slots, ks = [], [], [], []
    zs = [v[2] for v in verts]
    lo, hi = min(zs), max(zs)
    for f in faces:
        pts = [Vector(verts[i]) for i in f]
        c = sum(pts, Vector()) / len(pts)
        base = len(vs)
        inner = [p.lerp(c, inset) for p in pts]
        vs += [tuple(p) for p in pts + inner]
        ks += [1 - (p.z - lo) / (hi - lo + 1e-6) for p in pts + inner]
        n = len(pts)
        fs.append(tuple(base + n + i for i in range(n)))
        slots.append(0)
        for i in range(n):
            j = (i + 1) % n
            fs.append((base + i, base + j, base + n + j, base + n + i))
            slots.append(1)
    return vs, fs, slots, ks


def me_crystal(rng, sides=5, waist=0.16, waist_z=0.62, inset=0.075):
    """Crystal standing on z=0 with its point at z=1."""
    a0 = rng.uniform(0, TAU)
    base, mid = [], []
    for s in range(sides):
        a = a0 + TAU * s / sides + rng.uniform(-0.2, 0.2)
        r0, r1 = waist * rng.uniform(0.55, 0.8), waist * rng.uniform(0.85, 1.2)
        base.append((r0 * math.cos(a), r0 * math.sin(a), 0.0))
        mid.append((r1 * math.cos(a), r1 * math.sin(a), waist_z * rng.uniform(0.85, 1.1)))
    tip = [(rng.uniform(-.03, .03), rng.uniform(-.03, .03), 1.0)]
    vs = base + mid + tip
    fs = []
    for s in range(sides):
        j = (s + 1) % sides
        fs += [(s, j, sides + j), (s, sides + j, sides + s), (sides + s, sides + j, 2 * sides)]
    v2, f2, sl, k = bevel_faces(vs, fs, inset)
    return mesh("Crystal", v2, f2, k=k, mat_index=sl)


def me_shard(rng, inset=0.085):
    """Free-flying splinter, long in Z and centred on its origin."""
    sides = int(rng.integers(3, 5))
    a0 = rng.uniform(0, TAU)
    mid = []
    for s in range(sides):
        a = a0 + TAU * s / sides
        r = rng.uniform(0.045, 0.115)
        mid.append((r * math.cos(a), 0.6 * r * math.sin(a), rng.uniform(-0.15, 0.15)))
    vs = mid + [(0, 0, 0.5), (0, 0, -0.5)]
    fs = []
    for s in range(sides):
        j = (s + 1) % sides
        fs += [(s, j, sides), (j, s, sides + 1)]
    v2, f2, sl, k = bevel_faces(vs, fs, inset)
    return mesh("Shard", v2, f2, k=k, mat_index=sl)


def me_rock(rng, flat=0.7):
    pts = [Vector(rng.normal(size=3)).normalized() * rng.uniform(0.75, 1.0) for _ in range(14)]
    import bmesh
    bm = bmesh.new()
    for p in pts:
        bm.verts.new((p.x * 0.5, p.y * 0.5, p.z * 0.5 * flat))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = list({e for e in res["geom_interior"] + res["geom_unused"] if isinstance(e, bmesh.types.BMVert)})
    bmesh.ops.delete(bm, geom=junk, context="VERTS")
    me = bpy.data.meshes.new("Rock")
    bm.to_mesh(me)
    bm.free()
    return me


def me_puff(rng, sub=5, amp=0.42):
    """Cauliflower puff: an icosphere pushed out by billowed noise."""
    import bmesh
    from mathutils import noise
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=0.5)
    off = Vector(rng.uniform(-50, 50, 3))
    for v in bm.verts:
        d = v.co.normalized()
        b = 0.0
        for o, a in ((1.7, 1.0), (3.6, 0.45), (7.5, 0.2)):
            b += a * (1 - abs(noise.noise(d * o + off)) * 2.2)
        v.co = d * 0.5 * (1 - amp + amp * b * 0.95)
    me = bpy.data.meshes.new("Puff")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return me


def me_tube(points, radius=0.03, sides=5):
    """Polyline tube with tapering ends. Used for lightning and thin beams."""
    vs, fs, ks = [], [], []
    n = len(points)
    for i, p in enumerate(points):
        p = Vector(p)
        d = (Vector(points[min(i + 1, n - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
        q = d.to_track_quat("Z", "Y")
        r = radius[i] if hasattr(radius, "__len__") else radius
        for s in range(sides):
            a = TAU * s / sides
            vs.append(p + q @ Vector((r * math.cos(a), r * math.sin(a), 0)))
            ks.append(1.0)
    for i in range(n - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            fs.append((a, b, b + sides, a + sides))
    return mesh("Tube", vs, fs, k=ks, smooth_shade=True)


def bolt_points(rng, a, b, jag=0.35, levels=5):
    """Midpoint displacement between two points."""
    pts = [np.asarray(a, float), np.asarray(b, float)]
    amp = jag
    for _ in range(levels):
        nxt = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            m = (p + q) / 2 + rng.normal(size=3) * amp * np.linalg.norm(q - p) * 0.5
            nxt += [m, q]
        pts = nxt
        amp *= 0.86
    return pts


# ---------------------------------------------------------------- breakable floor

def clip_poly(poly, p, n):
    """Keep the part of a 2D polygon where dot(x - p, n) <= 0."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = (a - p).dot(n), (b - p).dot(n)
        if da <= 0:
            out.append(a)
        if da * db < 0:
            out.append(a + (b - a) * (da / (da - db)))
    return out


def voronoi_floor(rng, radius, count, size=160.0):
    """Return (outer floor mesh, [(centroid, polygon)]) that fit together with no gaps."""
    rim = []
    steps = 34
    for i in range(steps):
        a = TAU * i / steps
        r = radius * rng.uniform(0.86, 1.10)
        rim.append(Vector((r * math.cos(a), r * math.sin(a))))
    sites = []
    while len(sites) < count:
        a, r = rng.uniform(0, TAU), radius * 1.02 * math.sqrt(rng.uniform(0.01, 1))
        p = Vector((r * math.cos(a), r * math.sin(a)))
        if all((p - q).length > radius * 1.25 / math.sqrt(count) for q in sites):
            sites.append(p)
    # The rim is star-shaped but not convex, so split it into wedges before clipping.
    cells = []
    for s in sites:
        poly = [Vector(p) for p in rim]
        for q in sites:
            if q is not s and poly:
                poly = clip_poly(poly, (s + q) / 2, (q - s).normalized())
        if len(poly) >= 3:
            c = sum(poly, Vector((0, 0))) / len(poly)
            cells.append((c, poly))
    h = size / 2
    outer = [Vector((-h, -h, 0)), Vector((h, -h, 0)), Vector((h, h, 0)), Vector((-h, h, 0))]
    hole = [Vector((p.x, p.y, 0)) for p in rim]
    tris = geometry.tessellate_polygon([outer, hole])
    pts = outer + hole
    vs = [tuple(p) for p in pts]
    fs = []
    for t in tris:
        a, b, c = (pts[i] for i in t)
        fs.append(t if (b - a).cross(c - a).z > 0 else (t[0], t[2], t[1]))
    return mesh("Floor", vs, fs, [(v[0], v[1]) for v in vs]), cells


def me_slab(centroid, poly, thick, rng):
    """Broken floor tile. Top keeps rest-position UVs, sides taper so it reads as a chunk."""
    if sum(a.x * b.y - b.x * a.y for a, b in zip(poly, poly[1:] + poly[:1])) < 0:
        poly = poly[::-1]
    n = len(poly)
    top = [(p.x - centroid.x, p.y - centroid.y, 0.0) for p in poly]
    s = rng.uniform(0.55, 0.8)
    bot = [(x * s, y * s, -thick * rng.uniform(0.8, 1.15)) for x, y, _ in top]
    vs = top + bot
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    fs += [(n + i, n + (i + 1) % n, (i + 1) % n, i) for i in range(n)]
    uv = [(p.x, p.y) for p in poly] * 2
    return mesh("Slab", vs, fs, uv, mat_index=[0] + [1] * (n + 1))


# ---------------------------------------------------------------- stage

def dummy(mat, loc=(0, 0, 0), yaw=0.0):
    """Block mannequin that gives the shot a human scale."""
    import bmesh
    bm = bmesh.new()

    def box(center, size, bevel=0.05, taper=1.0):
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            k = taper if v.co.z > 0 else 1.0
            v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1], v.co.z * size[2])) + Vector(center)
        edges = list({e for v in r["verts"] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=3, affect="EDGES", profile=0.5)
    box((0, 0, 1.68), (0.32, 0.32, 0.33), 0.09)
    box((0, 0, 1.18), (0.50, 0.28, 0.58), 0.06, 1.16)
    box((0, 0, 0.85), (0.44, 0.26, 0.14), 0.04)
    for s in (-1, 1):
        box((0.41 * s, 0, 1.13), (0.17, 0.19, 0.68), 0.05)
        box((0.125 * s, 0, 0.40), (0.21, 0.23, 0.80), 0.05)
    me = bpy.data.meshes.new("Dummy")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", np.zeros(len(me.polygons), bool))
    obj = new_obj("Dummy", me, mat)
    obj.location = loc
    obj.rotation_euler = (0, 0, yaw)
    return obj


def world(horizon=HORIZON, zenith=(0.0008, 0.0012, 0.006), strength=1.0):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    w.node_tree.nodes.clear()
    N = Nodes(w.node_tree)
    s = N.node("ShaderNodeSeparateXYZ", out=2, i0=N.node("ShaderNodeTexCoord", out="Generated"))
    col = N.ramp(N.m("ABSOLUTE", s), [(0.0, horizon), (0.10, tuple(c * 0.55 for c in horizon)), (0.42, zenith)])
    bg = N.node("ShaderNodeBackground", Color=col, Strength=strength)
    N.node("ShaderNodeOutputWorld", out=None, Surface=bg)
    return w


def light(name, kind, loc, color, energy, size=0.5, rot=None):
    d = bpy.data.lights.new(name, kind)
    d.color, d.energy = color, energy
    if kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, d))
    o.location = loc
    if rot:
        o.rotation_euler = rot
    return o


def camera(loc, target, lens, frames, shake=(), drift=(0, 0, 0)):
    """Slow drift plus decaying shake. shake is a list of (frame, amplitude)."""
    d = bpy.data.cameras.new("Cam")
    d.lens = lens
    o = link(bpy.data.objects.new("Cam", d))
    bpy.context.scene.camera = o
    f = np.asarray(frames, float)
    rng = np.random.default_rng(3)
    k = smooth(f / max(f[-1], 1))[:, None]
    pos = np.asarray(loc, float) + k * np.asarray(drift, float)
    off = np.zeros((len(f), 3))
    for hit, amp in shake:
        env = np.where(f >= hit, amp * np.exp(-(f - hit) / 3.2), 0.0)
        off += env[:, None] * rng.choice([-1.0, 1.0], (len(f), 3)) * rng.uniform(0.6, 1.0, (len(f), 3))
    quats = []
    for p, e in zip(pos, off):
        aim = Vector(np.asarray(target, float) + e * 1.2) - Vector(p)
        quats.append(aim.to_track_quat("-Z", "Y"))
    for a, b in zip(quats, quats[1:]):
        b.make_compatible(a)
    bake(o, f, loc=pos + off * 0.35, quat=np.array([tuple(q) for q in quats]))
    return o


def setup_render(scene, total, w=1280, h=720, samples=16, engine="CYCLES"):
    scene.frame_start, scene.frame_end = 0, total - 1
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.engine = engine
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    r.image_settings.file_format = "PNG"
    r.film_transparent = False
    if engine == "CYCLES":
        c = scene.cycles
        c.device, c.samples, c.use_adaptive_sampling = "CPU", samples, True
        c.adaptive_threshold = 0.06
        c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 3, 1, 2
        c.transmission_bounces, c.transparent_max_bounces = 0, 40
        c.caustics_reflective = c.caustics_refractive = False
        c.sample_clamp_indirect = 3.0
        r.use_persistent_data = True


def bloom(scene, strength=0.32, size=0.55, threshold=1.15):
    """Glow in the compositor. Threshold above 1 means only the white-hot parts bleed."""
    tree = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = tree.nodes.new("CompositorNodeRLayers")
    g = tree.nodes.new("CompositorNodeGlare")
    out = tree.nodes.new("NodeGroupOutput")
    vals = {"Type": "Bloom", "Quality": "High", "Threshold": threshold, "Strength": strength, "Size": size, "Saturation": 1.0,
            "Smoothness": 0.35, "Clamp": True, "Maximum": 7.0}
    for k, v in vals.items():
        if k in g.inputs:
            g.inputs[k].default_value = v
    tree.links.new(rl.outputs["Image"], g.inputs["Image"])
    tree.links.new(g.outputs["Image"], out.inputs[0])
    return g
