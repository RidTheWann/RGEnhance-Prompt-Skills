"""Reusable effect layers. Each one covers a single job in a hit: flash, wall, debris, sparks, smoke, aftermath."""
import math
import bpy
import numpy as np
from mathutils import Quaternion, Vector
import fx_core as c


class Stage:
    """Shared context for one effect: total length, random stream and baked helpers."""

    def __init__(self, total, seed):
        self.scene, self.rng = c.reset(seed)
        self.total = total
        self.f = np.arange(total)
        self.count = {}

    def add(self, layer, obj, start, end):
        c.visible(obj, start, min(end, self.total), self.total)
        # Energy must not block the point light that sells it on the floor.
        obj.visible_shadow = layer in ("slabs", "debris", "blade", "crystals")
        self.count[layer] = self.count.get(layer, 0) + 1
        return obj

    def span(self, start, life):
        return np.arange(max(0, int(start)), min(self.total, int(start + life) + 1))


def ballistic(p0, v0, t, gravity=-9.8, drag=2.0):
    """Closed form position and velocity with linear drag. Same maths as Roblox Drag or Niagara Drag."""
    t = t[:, None]
    g = np.array([0, 0, gravity])
    e = np.exp(-drag * t)
    pos = p0 + v0 * (1 - e) / drag + g * (t / drag - (1 - e) / drag ** 2)
    vel = v0 * e + g * (1 - e) / drag
    return pos, vel


def cone_dir(rng, axis, spread):
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    while True:
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        if math.acos(np.clip(d @ axis, -1, 1)) < spread:
            return d


def sparks(S, mat, origin, n, start, life=(14, 26), speed=(9, 20), axis=(0, 0, 1), spread=1.35,
           gravity=-9.0, drag=3.2, size=(0.5, 1.0), jitter=0.25, stagger=2, heat=2.0, floor=0.03, data=None):
    """Comet sparks. Length follows speed, so they stretch when fast and shrink to embers when slow."""
    data = data or c.me_spark()
    for _ in range(n):
        s = start + int(S.rng.integers(0, stagger + 1))
        L = int(S.rng.integers(*life))
        fr = S.span(s, L)
        if len(fr) < 3:
            continue
        t = (fr - s) / c.FPS
        p0 = np.asarray(origin, float) + S.rng.normal(size=3) * jitter * np.array([1, 1, 0.5])
        p0[2] = max(p0[2], 0.08)
        d = cone_dir(S.rng, axis, spread)
        d[2] = abs(d[2]) if axis[2] > 0.5 else d[2]
        pos, vel = ballistic(p0, d * S.rng.uniform(*speed), t, gravity, drag)
        if floor is not None:
            low = pos[:, 2] < floor
            pos[low, 2] = floor
            vel[low, 2] = 0.05
        sp = np.linalg.norm(vel, axis=1)
        k = (fr - s) / L
        size_i = S.rng.uniform(*size)
        width = size_i * (1 - k ** 2.2)
        length = size_i * np.clip(sp * 0.115, 0.20, 2.4) * (1 - k ** 3)
        q = np.array([tuple(c.quat_from_z(v)) for v in vel])
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0:
                q[i] = -q[i]
        o = c.new_obj("Spark", data, mat)
        c.bake(o, fr, loc=pos, quat=q, scale=np.stack([width, width, length], 1), heat=heat * (1 - k ** 1.4) + 0.15)
        S.add("sparks", o, s, s + L)


def inflow(S, mat, target, n, start, end, radius=(3.0, 5.5), size=(0.35, 0.8), swirl=1.6, rise=0.0, data=None, heat=(0.5, 1.7)):
    """Anticipation. Comets spiral inward and get brighter as they converge."""
    data = data or c.me_spark()
    target = np.asarray(target, float)
    for i in range(n):
        s = int(start + (end - start) * 0.62 * S.rng.uniform() ** 1.2)
        L = max(6, int((end - s) * S.rng.uniform(0.72, 1.0)))
        fr = S.span(s, L)
        k = (fr - s) / L
        a0, r0 = S.rng.uniform(0, c.TAU), S.rng.uniform(*radius)
        z0 = S.rng.uniform(0.05, 2.6) + rise
        r = r0 * (1 - c.in_cubic(k) * 0.97) * (1 - 0.12 * k)
        a = a0 + swirl * (k ** 1.7)
        pos = np.stack([target[0] + r * np.cos(a), target[1] + r * np.sin(a), z0 + (target[2] - z0) * c.in_quad(k)], 1)
        vel = np.gradient(pos, axis=0) * c.FPS
        q = np.array([tuple(c.quat_from_z(v)) for v in vel])
        for j in range(1, len(q)):
            if q[j] @ q[j - 1] < 0:
                q[j] = -q[j]
        sz = S.rng.uniform(*size)
        w = sz * np.minimum(1, k * 5)
        ln = sz * np.clip(np.linalg.norm(vel, axis=1) * 0.10, 0.25, 1.6)
        o = c.new_obj("Inflow", data, mat)
        c.bake(o, fr, loc=pos, quat=q, scale=np.stack([w, w, ln], 1), heat=heat[0] + (heat[1] - heat[0]) * k ** 2)
        S.add("inflow", o, s, s + L)


def curtain(S, mat, center, start, life, radius, height, grow=5, flare=0.6, heat=2.0, erode_from=0.35, r0=0.72, tilt=(0, 0), cool=0.6):
    """Ring wall. Full size within `grow` frames, then the top erodes while colour cools."""
    fr = S.span(start, life)
    k = (fr - start) / life
    g = c.out_expo((fr - start + 0.7) / grow)
    o = c.new_obj("Curtain", c.me_curtain(1.0, flare), mat)
    o["seed"] = float(S.rng.uniform(0, 80))
    rad = radius * (r0 + (1 - r0) * g) * (1 + 0.10 * k)
    ht = height * (0.35 + 0.65 * g) * (1 + 0.12 * k)
    c.bake(o, fr, loc=np.tile(np.asarray(center, float), (len(fr), 1)), scale=np.stack([rad, rad, ht], 1),
           rot=np.stack([np.full(len(fr), tilt[0]), np.full(len(fr), tilt[1]), 0.5 * k], 1),
           heat=heat * (1 - cool * c.smooth((k - 0.10) / 0.75)),
           erode=c.keys(k, [(0, 0.0), (erode_from, 0.10), (1.0, 1.02)]), t=(fr - start) / c.FPS)
    return S.add("curtain", o, start, start + life)


def tongues(S, mat, center, n, start, life, radius, height, width=(0.8, 1.5), stagger=3, heat=1.9, lean=0.32, arc=(0, c.TAU), bend=0.35, grow=4):
    """Separate flame cards on a ring. They break the outline so the wall never reads as a cylinder."""
    data = c.me_tongue(bend)
    for i in range(n):
        s = start + int(S.rng.integers(0, stagger + 1))
        L = int(life * S.rng.uniform(0.75, 1.0))
        fr = S.span(s, L)
        k = (fr - s) / L
        a = arc[0] + (arc[1] - arc[0]) * (i + S.rng.uniform(0.2, 0.8)) / n
        r = radius * S.rng.uniform(0.85, 1.12)
        g = c.out_expo((fr - s + 0.8) / grow)
        w, h = S.rng.uniform(*width), height * S.rng.uniform(0.6, 1.15)
        pos = np.stack([center[0] + r * np.cos(a) * (0.75 + 0.25 * g), center[1] + r * np.sin(a) * (0.75 + 0.25 * g),
                        np.full(len(fr), center[2])], 1)
        o = c.new_obj("Tongue", data, mat)
        o["seed"] = float(S.rng.uniform(0, 80))
        c.bake(o, fr, loc=pos, rot=np.stack([-lean * (0.4 + 0.6 * k), np.zeros(len(fr)), np.full(len(fr), a - math.pi / 2)], 1),
               scale=np.stack([w * (0.55 + 0.45 * g), np.full(len(fr), w), h * (0.25 + 0.75 * g) * (1 + 0.2 * k)], 1),
               heat=heat * (1 - 0.62 * c.smooth(k / 0.85)), erode=c.keys(k, [(0, 0.0), (0.3, 0.10), (1, 1.05)]), t=(fr - s) / c.FPS)
        S.add("tongues", o, s, s + L)


def flash(S, mat, loc, start, life, size, heat=2.0, cam=None, spin=0.0, grow=1.35):
    """Star card facing the camera. Full size on its first frame: no ease-in on a hit."""
    fr = S.span(start, life)
    k = (fr - start) / max(life, 1)
    o = c.new_obj("Flash", c.me_card(), mat)
    o["seed"] = float(S.rng.uniform(0, 40))
    to_cam = Vector(cam) - Vector(loc)
    q = to_cam.to_track_quat("-Y", "Z") @ Quaternion((0, 1, 0), spin)
    c.bake(o, fr, loc=np.tile(np.asarray(loc, float), (len(fr), 1)), quat=np.tile(np.array(tuple(q)), (len(fr), 1)),
           scale=size * (1 + (grow - 1) * c.out_cubic(k)), heat=heat * (1 - 0.35 * k), erode=np.maximum(0, k * 1.05 - 0.05))
    return S.add("flash", o, start, start + life)


def ring(S, mat, center, start, life, r_end, r_start=0.4, inner=0.45, heat=1.9, z=0.03, tilt=(0, 0)):
    fr = S.span(start, life)
    k = (fr - start) / life
    r = r_start + (r_end - r_start) * c.out_expo((fr - start + 0.6) / (life * 0.75))
    o = c.new_obj("Ring", c.me_ring(inner), mat)
    o["seed"] = float(S.rng.uniform(0, 80))
    pos = np.tile(np.asarray(center, float) + [0, 0, z], (len(fr), 1))
    c.bake(o, fr, loc=pos, scale=r, rot=np.tile([tilt[0], tilt[1], 0.0], (len(fr), 1)),
           heat=heat * (1 - 0.65 * k), erode=k ** 1.3, t=k)
    return S.add("ring", o, start, start + life)


def void(S, mat, center, start, life, size):
    fr = S.span(start, life)
    k = (fr - start) / life
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1)
    me = bpy.data.meshes.new("Void")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    o = c.new_obj("Void", me, mat)
    c.bake(o, fr, loc=np.tile(np.asarray(center, float), (len(fr), 1)), scale=size * (0.7 + 0.3 * c.out_cubic(k * 2)),
           heat=c.keys(k, [(0, 0.55), (0.4, 1.0), (1, 1.0)]))
    return S.add("void", o, start, start + life)


def smoke(S, mats, center, n, start, life=(26, 44), radius=1.6, size=(1.0, 2.0), up=1.4, out=2.6, heat=1.8, stagger=4, cool=9, variants=4, squash=0.85, start_erode=0.16):
    """Puffs shoot out, brake hard, then drift. Heat is gone long before the shape is."""
    data = [c.me_puff(S.rng) for _ in range(variants)]
    for i in range(n):
        s = start + int(S.rng.integers(0, stagger + 1))
        L = int(S.rng.integers(*life))
        fr = S.span(s, L)
        t = (fr - s) / c.FPS
        k = (fr - s) / L
        a = c.TAU * (i + S.rng.uniform(0, 0.8)) / n
        v0 = np.array([math.cos(a) * out, math.sin(a) * out, up]) * S.rng.uniform(0.7, 1.3)
        p0 = np.asarray(center, float) + np.array([math.cos(a), math.sin(a), 0]) * radius * S.rng.uniform(0.3, 1.0)
        p0[2] += S.rng.uniform(0.1, 0.5)
        pos, _ = ballistic(p0, v0 * 3.0, t, 1.1, 4.2)
        sz = S.rng.uniform(*size) * (0.30 + 0.70 * c.out_cubic((fr - s + 1) / 9)) * (1 + 0.35 * k)
        spin = S.rng.uniform(-1, 1, 3)
        o = c.new_obj("Smoke", data[i % variants], mats)
        o["seed"] = float(S.rng.uniform(0, 80))
        c.bake(o, fr, loc=pos, rot=S.rng.uniform(0, 6, 3)[None] + spin[None] * k[:, None],
               scale=np.stack([sz, sz, sz * squash], 1), t=t,
               heat=heat * np.exp(-(fr - s) / cool), erode=c.keys(k, [(0, start_erode), (0.25, start_erode + 0.06), (1, 1.0)]))
        S.add("smoke", o, s, s + L)


def slabs(S, cells, mats, hit, sink, life_end, lift=0.75, tilt=0.75, thick=0.34, center_kick=5.5, radius=3.0, drop=None):
    """Broken floor. Rim tiles jack up and stay tilted, centre tiles launch, then everything flies back into place."""
    for cen, poly in cells:
        r = cen.length
        k = r / radius
        o = c.new_obj("Slab", c.me_slab(cen, poly, thick * S.rng.uniform(0.8, 1.4), S.rng), mats)
        f = S.f
        delay = int(round(k * 2.2))
        s = hit + delay
        out = np.array([cen.x, cen.y, 0]) / max(r, 0.05)
        axis = np.array([-out[1], out[0], 0])
        base = np.array([cen.x, cen.y, 0.0])
        if k < 0.52:
            t = np.maximum(0, (f - s) / c.FPS)
            v = out * S.rng.uniform(1.5, 4.5) + np.array([0, 0, center_kick * S.rng.uniform(0.8, 1.7)])
            pos, _ = ballistic(base, v, t, -13.0, 0.7)
            spin = S.rng.uniform(-7, 7, 3)
            rot = spin[None] * (t[:, None] ** 0.9)
            land = np.argmax((pos[:, 2] < 0.05) & (f > s + 4)) or S.total - 1
            pos[land:] = pos[land]
            rot[land:] = rot[land]
            pos[land:, 2] = 0.06
        else:
            g = c.out_back((f - s) / 6.0, 2.2) * (f >= s)
            amt = c.clamp01(1.25 - abs(k - 0.80) * 2.2) * S.rng.uniform(0.65, 1.25)
            pos = base + np.outer(g, out * 0.42 * amt + np.array([0, 0, lift * amt]))
            ang = tilt * amt * S.rng.uniform(0.7, 1.25)
            rot = np.outer(g, -axis * -ang + np.array([0, 0, S.rng.uniform(-.25, .25)]))
        # Clean up by flying every tile home. Rest-position UVs make the seam disappear again.
        q = c.smooth((f - sink - S.rng.integers(0, 6)) / 11.0)[:, None]
        c.bake(o, f, loc=pos * (1 - q) + base * q, rot=rot * (1 - q))
        S.add("slabs", o, 0, life_end)


def debris(S, mat, center, n, start, life=(20, 38), speed=(5, 11), size=(0.10, 0.34), spread=1.0, gravity=-15.0, hover=None):
    data = [c.me_rock(S.rng) for _ in range(5)]
    for i in range(n):
        s = start + int(S.rng.integers(0, 3))
        L = int(S.rng.integers(*life))
        fr = S.span(s, L)
        t = (fr - s) / c.FPS
        p0 = np.asarray(center, float) + np.append(S.rng.normal(size=2) * 0.7, 0.15)
        pos, _ = ballistic(p0, cone_dir(S.rng, (0, 0, 1), spread) * S.rng.uniform(*speed), t, gravity, 0.9)
        sz = S.rng.uniform(*size)
        low = pos[:, 2] < sz * 0.3
        pos[low, 2] = sz * 0.3
        k = (fr - s) / L
        o = c.new_obj("Debris", data[i % 5], mat)
        c.bake(o, fr, loc=pos, rot=np.outer(np.minimum(t, 0.9), S.rng.uniform(-11, 11, 3)), scale=sz * (1 - c.smooth((k - 0.75) / 0.25)))
        S.add("debris", o, s, s + L)


def shards(S, mats, center, n, start, life=(16, 30), speed=(6, 16), size=(0.6, 1.5), axis=(0, 0, 1), spread=1.5, gravity=-5.0, drag=3.0, heat=1.9, end_heat=0.12, jitter=0.3, stagger=1, squash=1.0):
    """Faceted splinters. Bright at birth, near black at the end, which keeps contrast without more light."""
    data = [c.me_shard(S.rng) for _ in range(6)]
    for i in range(n):
        s = start + int(S.rng.integers(0, stagger + 1))
        L = int(S.rng.integers(*life))
        fr = S.span(s, L)
        t = (fr - s) / c.FPS
        k = (fr - s) / L
        d = cone_dir(S.rng, axis, spread)
        if axis[2] > 0.5:
            d[2] = abs(d[2]) * squash
        p0 = np.asarray(center, float) + S.rng.normal(size=3) * jitter
        p0[2] = max(0.1, p0[2])
        pos, vel = ballistic(p0, d * S.rng.uniform(*speed), t, gravity, drag)
        pos[:, 2] = np.maximum(pos[:, 2], 0.05)
        q0 = c.quat_from_z(d, S.rng.uniform(0, 6))
        ax = Vector(S.rng.normal(size=3)).normalized()
        w = S.rng.uniform(-5, 5)
        q = np.array([tuple(Quaternion(ax, w * max(0, x - 0.12)) @ q0) for x in t])
        for j in range(1, len(q)):
            if q[j] @ q[j - 1] < 0:
                q[j] = -q[j]
        sz = S.rng.uniform(*size)
        o = c.new_obj("Shard", data[i % 6], mats)
        o["seed"] = float(S.rng.uniform(0, 40))
        dark = S.rng.uniform() < 0.33
        h0 = heat * (0.45 if dark else 1.0)
        c.bake(o, fr, loc=pos, quat=q, scale=np.stack([np.full(len(k), sz * 0.75)] * 2 + [sz * (1 + 0.6 * np.exp(-t * 9))], 1),
               heat=end_heat + (h0 - end_heat) * np.exp(-k * 3.2), erode=c.keys(k, [(0, 0), (0.55, 0), (1, 0.95)]))
        S.add("shards", o, s, s + L)


def crystals(S, mats, center, n, start, life, radius=(0.4, 2.4), height=(1.2, 3.4), lean=0.75, heat=2.0, wave=3.0, squash=None, cool=0.34):
    """Eruption. Each crystal reaches full height in about three frames with overshoot, then holds and cools."""
    data = [c.me_crystal(S.rng) for _ in range(6)]
    for i in range(n):
        a = c.TAU * (i * 0.618034)
        u = (i + 0.5) / n
        r = radius[0] + (radius[1] - radius[0]) * math.sqrt(u)
        s = start + int(round(wave * u))
        L = int(life * S.rng.uniform(0.8, 1.0))
        fr = S.span(s, L)
        k = (fr - s) / L
        h = (height[1] + (height[0] - height[1]) * u) * S.rng.uniform(0.7, 1.15)
        g = c.out_back((fr - s + 1) / 4.0, 2.0)
        tilt = lean * (0.25 + 0.75 * u) * S.rng.uniform(0.75, 1.25)
        d = (math.sin(tilt) * math.cos(a), math.sin(tilt) * math.sin(a), math.cos(tilt))
        q = c.quat_from_z(d, S.rng.uniform(0, 6))
        w = h * S.rng.uniform(0.65, 1.0)
        o = c.new_obj("Crystal", data[i % 6], mats)
        o["seed"] = float(S.rng.uniform(0, 40))
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = q
        o.location = (center[0] + r * math.cos(a), center[1] + r * math.sin(a), center[2] - 0.15)
        c.bake(o, fr, scale=np.stack([w * np.minimum(g, 1.05), w * np.minimum(g, 1.05), h * g], 1),
               heat=heat * (cool + (1 - cool) * np.exp(-(fr - s) / 5.0)) * c.keys(k, [(0, 1), (0.6, 1), (1, 0.35)]),
               erode=c.keys(k, [(0, 0), (0.62, 0), (1, 1.0)]))
        S.add("crystals", o, s, s + L)


def lightning(S, mat, a, b, start, end, hold=2, jag=0.34, radius=0.05, branches=2, heat=2.0, wander=0.25, halo=None):
    """New random path every `hold` frames. Stepping on twos is what makes it read as electricity."""
    f = start
    while f < end:
        for j in range(1 + branches):
            p = np.asarray(a, float) + S.rng.normal(size=3) * wander * (j > 0)
            q = np.asarray(b, float) + S.rng.normal(size=3) * [1, 1, 0.1] * wander * (1 + 2.0 * (j > 0))
            pts = c.bolt_points(S.rng, p, q, jag * (1 + 0.5 * (j > 0)))
            r = radius * (1.0 if j == 0 else 0.42) * S.rng.uniform(0.8, 1.2)
            me = c.me_tube(pts, [r * (0.35 + 0.65 * math.sin(math.pi * min(1, 0.12 + i / len(pts)))) for i in range(len(pts))])
            o = c.new_obj("Bolt", me, mat)
            o["heat"] = heat * (1.0 if j == 0 else 0.8)
            S.add("lightning", o, f, min(f + hold, end))
            if halo is not None:
                S.add("lightning", c.new_obj("BoltHalo", c.me_tube(pts, r * (5.0 if j == 0 else 4.0), 8), halo), f, min(f + hold, end))
        f += hold


def cracks(S, mat, center, start, end, reach, cool_from, rise=6, heat=2.0, floor_z=0.012, end_heat=0.35):
    """Decal on the floor. The front spreads fast, the glow cools slowly and the lines narrow shut."""
    fr = S.span(start, end - start)
    k = (fr - start) / (end - start)
    s = reach * 1.3
    me = c.mesh("CrackDecal", [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [(0, 1, 2, 3)], [(-s, -s), (s, -s), (s, s), (-s, s)])
    o = c.new_obj("Cracks", me, mat)
    o.location = (center[0], center[1], floor_z)
    cool = c.smooth((fr - cool_from) / max(1, end - cool_from))
    c.bake(o, fr, t=reach * c.out_cubic((fr - start + 1) / rise), heat=heat + (end_heat - heat) * cool ** 0.7, erode=c.keys(cool, [(0, 0), (0.6, 0.35), (1, 1.0)]))
    return S.add("cracks", o, start, end)


def pulse_light(S, loc, color, curve, size=0.6, name="FX"):
    """Point light that lives and dies with the hit. curve is a list of (frame, watts)."""
    o = c.light(name, "POINT", loc, color, 0.0, size)
    c.bake(o.data, S.f, energy=c.keys(S.f, curve))
    return o


def base_stage(S, floor_mesh=None, dummy_loc=None, key=1.0, accent=(0.25, 0.35, 1.0)):
    floor = c.mat_floor()
    if floor_mesh is None:
        h = 80
        floor_mesh = c.mesh("Floor", [(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [(0, 1, 2, 3)], [(-h, -h), (h, -h), (h, h), (-h, h)])
    c.new_obj("Floor", floor_mesh, floor)
    c.world()
    c.light("Key", "AREA", (-7, -8, 11), (0.62, 0.72, 1.0), 520 * key, 7, (math.radians(38), 0, math.radians(-38)))
    c.light("Rim", "AREA", (9, 15, 9), accent, 300 * key, 16, (math.radians(-60), 0, math.radians(-30)))
    if dummy_loc is not None:
        c.dummy(c.mat_plain("Dummy", (0.30, 0.33, 0.42), 0.55), dummy_loc)
    return floor
