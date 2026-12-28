"""Three original attacks built from the shared layers. Frame numbers are at 30 fps."""
import math
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
import bpy
import fx_core as c
import fx_layers as L


# ================================================================ 1. Tri-beat sickle slash

def celurit():
    """Celurit Angin. Three sickle cuts with shrinking gaps, a two-frame white hit, then dark splinters."""
    HIT = 21
    S = L.Stage(50, 11)
    pal = c.Palette((0.001, 0.005, 0.009), (0.0, 0.050, 0.110), (0.0, 0.50, 0.34), (0.16, 0.95, 0.52))
    L.base_stage(S, dummy_loc=(0, 0.25, 0), accent=(0.1, 0.5, 0.6))
    cam = (1.2, -13.2, 2.9)
    c.camera(cam, (0, 0, 1.85), 44, S.f, shake=[(3, .03), (10, .04), (15, .05), (HIT, .17)], drift=(-1.0, 0.7, 0.1))
    m_sl, m_sp = c.mat_slash(pal), c.mat_spark(pal)
    m_sh, m_ed = c.mat_solid(pal), c.mat_edge(pal)
    m_fl, m_ri, m_vo = c.mat_flash(pal), c.mat_ring(pal), c.mat_void()
    m_cu = c.mat_curtain(pal, streak=12, scroll=3.4)
    pos = np.array([0, 0, 1.35])

    # Cuts: (start, tilt around the view axis, pitch, size). Gaps shrink 7 -> 5 frames so the rhythm accelerates.
    for i, (s, roll, pitch, size, life) in enumerate([(3, 1.15, 0.30, 2.35, 13), (10, -1.95, -0.22, 2.6, 12), (15, 0.10, 0.12, 3.0, 12)]):
        for ghost in range(2):
            st = s + ghost
            fr = S.span(st, life + ghost * 3)
            k = (fr - st) / (life + ghost * 3)
            o = c.new_obj("Slash", c.me_crescent(2.75, 1.0, 0.46 - 0.12 * ghost, 0.13), m_sl)
            o["seed"] = float(S.rng.uniform(0, 60))
            q = Quaternion((0, 1, 0), roll) @ Quaternion((1, 0, 0), pitch + 0.10 * ghost)
            c.bake(o, fr, loc=np.tile(pos + [0, 0.12 * ghost, 0], (len(fr), 1)),
                   quat=np.array([tuple(q @ Quaternion((0, 1, 0), -0.30 * float(c.out_cubic(x * 1.6)))) for x in k]),
                   scale=size * (0.90 + 0.16 * c.out_cubic(k)) * (1 + 0.07 * ghost),
                   t=0.35 + 0.75 * c.out_cubic((fr - st + 1) / 2.5), heat=(2.0 - 0.9 * ghost) * (1 - 0.70 * c.smooth(k)),
                   erode=c.keys(k, [(0, 0.0), (0.18, 0.05), (1, 1.12)]))
            S.add("slash", o, st, st + life + ghost * 3)
        d = Quaternion((0, 1, 0), roll) @ Vector((1, -0.2, 0.25))
        L.sparks(S, m_sp, pos + np.array(d) * 1.1, 9, s + 1, (9, 16), (7, 15), tuple(d), 0.65, -4, 4.0, (0.35, 0.75), 0.25)
    L.void(S, m_vo, pos + [0, -0.2, 0.1], HIT - 3, 3, 3.1)

    # Hit
    L.flash(S, m_fl, pos + [0, -0.9, 0.15], HIT, 3, 2.1, 1.7, cam)
    m_ct = c.mat_cut(pal)
    for roll, delay in ((0.70, 0), (-0.62, 0)):
        fr = S.span(HIT + delay, 8)
        k = (fr - HIT - delay) / 8
        o = c.new_obj("Cross", c.me_cut(), m_ct)
        o["seed"] = float(S.rng.uniform(0, 60))
        c.bake(o, fr, loc=np.tile(pos + [0, -0.8, 0.15], (len(fr), 1)), rot=np.tile([0, roll, 0], (len(fr), 1)),
               scale=np.stack([2.7 + 1.0 * c.out_cubic(k), np.ones(len(k)), 0.44 * (1 - 0.70 * k)], 1), heat=1.9 - 1.15 * k, erode=k ** 1.1)
        S.add("slash", o, HIT + delay, HIT + delay + 8)
    L.shards(S, [m_sh, m_ed], pos, 76, HIT, (13, 28), (7, 21), (0.7, 1.9), (0, 0, 1), 2.2, -7.5, 3.6, 2.0, 0.02)
    L.sparks(S, m_sp, pos, 46, HIT, (12, 28), (10, 24), (0, 0, 1), 1.9, -7, 3.6, (0.5, 1.05), 0.3)
    L.ring(S, m_ri, (0, 0, 0), HIT, 12, 3.6, 0.6, 0.35, 1.8)
    L.curtain(S, m_cu, (0, 0, 0), HIT + 1, 15, 1.6, 1.15, 4, 1.1, 1.7, 0.2)
    L.pulse_light(S, (0, -1.3, 1.5), (0.15, 1.0, 0.78), [(2, 0), (3, 330), (6, 90), (9, 60), (10, 420), (13, 110), (15, 560), (17, 120),
                                                        (HIT - 3, 0), (HIT - 1, 0), (HIT, 2300), (HIT + 2, 1500), (HIT + 6, 560), (HIT + 14, 160), (HIT + 26, 0)])
    return S, dict(name="Celurit Angin", kind="TEBASAN 3 KETUKAN", hit=HIT)


# ================================================================ 2. Volcanic ground slam

def krakatau():
    """Letusan Krakatau. Glow gathers in the cracks, goes dark, then the floor really opens."""
    HIT = 24
    SECOND = 34
    S = L.Stage(92, 23)
    pal = c.Palette((0.010, 0.002, 0.001), (0.22, 0.010, 0.001), (0.95, 0.13, 0.006), (1.0, 0.55, 0.06), (1.0, 0.96, 0.80))
    R = 3.1
    floor_mesh, cells = c.voronoi_floor(S.rng, R, 46)
    floor = L.base_stage(S, floor_mesh, None, accent=(0.45, 0.25, 0.5))
    rock = c.mat_rock()
    cam = (0.6, -14.2, 4.0)
    c.camera(cam, (0, 0, 2.15), 40, S.f, shake=[(HIT, .24), (SECOND, .15)], drift=(1.3, 0.6, 0.15))
    # Crater under the tiles
    import bmesh
    bowl = c.grid_strip("Bowl", lambda u, v: (R * 1.13 * v * math.cos(c.TAU * u), R * 1.13 * v * math.sin(c.TAU * u), -0.75 + 0.55 * v ** 3), 64, 8)
    c.new_obj("Bowl", bowl, rock)
    m_cr = c.mat_cracks(pal, scale=1.25)
    L.cracks(S, m_cr, (0, 0, 0), 4, HIT, 2.5, 60, 16, 1.25)                  # telegraph on the intact floor
    L.cracks(S, c.mat_cracks(pal, "LavaPit", 0.85), (0, 0, 0), HIT, 80, 3.0, HIT + 16, 2, 2.0, -0.32, 0.45)
    L.cracks(S, c.mat_cracks(pal, "OuterCracks", 0.62), (0, 0, 0), HIT, 74, 5.2, HIT + 8, 5, 1.7, 0.014, 0.25)
    L.slabs(S, cells, [floor, rock], HIT, 72, 92, 0.72, 0.80, 0.34, 6.2, R)
    m_sp, m_cu = c.mat_spark(pal), c.mat_curtain(pal, streak=8.5, scroll=2.7)
    m_to = c.mat_curtain(pal, "Tongue", 3.1, False, 2.3, 0.35)
    m_fl, m_ri, m_vo = c.mat_flash(pal), c.mat_ring(pal), c.mat_void()
    m_sm = c.mat_smoke(pal, (0.040, 0.030, 0.036))

    L.inflow(S, m_sp, (0, 0, 0.35), 52, 2, HIT - 3, (3.0, 6.0), (0.35, 0.85), 1.5)
    L.void(S, m_vo, (0, 0, 0.8), HIT - 4, 4, 4.2)

    # Beat one: white disc, wall, tiles
    L.flash(S, m_fl, (0, -1.6, 0.95), HIT, 3, 4.3, 1.8, cam)
    L.curtain(S, m_cu, (0, 0, -0.1), HIT, 24, 2.25, 3.6, 5, 0.75, 2.0, 0.30)
    L.curtain(S, m_cu, (0, 0, -0.1), HIT, 30, 1.05, 5.2, 6, 0.55, 2.0, 0.36)
    L.tongues(S, m_to, (0, 0, -0.05), 16, HIT + 1, 24, 2.6, 3.0, (0.9, 1.7), 4, 1.9, 0.42)
    L.ring(S, m_ri, (0, 0, 0), HIT, 13, 6.0, 1.5, 0.35, 1.9, 0.05)
    L.sparks(S, m_sp, (0, 0, 0.5), 88, HIT, (16, 34), (9, 24), (0, 0, 1), 1.25, -13, 1.9, (0.6, 1.25), 0.8, 3)
    L.debris(S, rock, (0, 0, 0.2), 34, HIT, (24, 44), (6, 13), (0.10, 0.36), 0.95)

    # Beat two: a taller, narrower column ten frames later so the hit has an echo
    L.flash(S, m_fl, (0, -1.4, 1.5), SECOND, 3, 3.2, 1.8, cam, 0.5)
    L.curtain(S, m_cu, (0, 0, -0.1), SECOND, 26, 1.35, 6.4, 5, 0.42, 2.0, 0.30)
    L.curtain(S, m_cu, (0, 0, -0.1), SECOND, 22, 0.55, 7.4, 4, 0.35, 2.0, 0.34)
    L.tongues(S, m_to, (0, 0, -0.05), 9, SECOND, 22, 1.5, 4.4, (0.8, 1.5), 3, 1.9, 0.22)
    L.sparks(S, m_sp, (0, 0, 1.4), 52, SECOND, (18, 36), (10, 22), (0, 0, 1), 0.85, -12, 1.7, (0.55, 1.1), 0.5, 4)

    # Aftermath: smoke with fire in its folds, slow embers
    L.smoke(S, m_sm, (0, 0, 0.4), 14, HIT + 5, (28, 46), 2.2, (1.0, 2.0), 1.1, 2.4, 2.0, 9, 9, start_erode=0.22)
    L.smoke(S, m_sm, (0, 0.5, 2.2), 7, SECOND + 6, (26, 40), 0.9, (1.1, 1.9), 1.9, 1.2, 1.8, 6, 8, start_erode=0.22)
    L.sparks(S, m_sp, (0, 0, 0.6), 46, HIT + 22, (22, 42), (1.0, 3.6), (0, 0, 1), 1.0, 1.4, 1.0, (0.22, 0.42), 1.5, 14, 1.5)
    L.pulse_light(S, (0, -0.9, 1.6), (1.0, 0.42, 0.10), [(3, 0), (HIT - 5, 420), (HIT - 4, 0), (HIT - 1, 0), (HIT, 5200), (HIT + 2, 3900), (HIT + 8, 2300),
                                                       (SECOND, 4600), (SECOND + 3, 3400), (SECOND + 14, 1500), (SECOND + 30, 420), (88, 0)], 0.8)
    return S, dict(name="Letusan Krakatau", kind="HANTAMAN TANAH", hit=HIT)


# ================================================================ 3. Ultimate: the storm keris

def keris_pieces(rng, n=30):
    """Wavy keris blade built as one solid, then cut into chunks that can fly in and shatter out."""
    import bmesh
    H, luk = 3.9, 5
    bm = bmesh.new()
    prev = None
    steps = 54
    for i in range(steps + 1):
        v = i / steps                              # 0 tip, 1 guard
        w = 0.05 + 0.36 * v ** 0.62 + 0.62 * max(0.0, v - 0.90) * 3.4
        x = 0.21 * math.sin(v * luk * math.pi) * (0.35 + 0.65 * v) * (1 - c.smooth((v - 0.84) / 0.14))
        skew = 0.70 * max(0, v - 0.90) * 3.2       # the asymmetric ganja at the base
        z = v * H
        th = 0.05 + 0.055 * v
        if i == 0:
            ringv = [bm.verts.new((0, 0, 0))]
        else:
            ringv = [bm.verts.new(p) for p in ((x - w, 0, z), (x, -th, z), (x + w + skew, 0, z), (x, th, z))]
        if prev:
            for j in range(4):
                a, b = prev[j % len(prev)], prev[(j + 1) % len(prev)]
                if len(prev) == 1:
                    bm.faces.new((prev[0], ringv[j], ringv[(j + 1) % 4]))
                else:
                    bm.faces.new((a, ringv[j], ringv[(j + 1) % 4], b))
        prev = ringv
    bm.faces.new(prev)
    blade = bpy.data.meshes.new("Blade")
    bm.to_mesh(blade)
    # Hilt: short curved grip
    hilt = bpy.data.meshes.new("Hilt")
    pts = [(0.02, 0, H + 0.02), (0.02, 0, H + 0.22), (0.05, 0, H + 0.52), (0.17, 0, H + 0.84), (0.42, 0, H + 1.05), (0.52, 0, H + 1.02)]
    hilt = c.me_tube(pts, [0.20, 0.13, 0.15, 0.19, 0.15, 0.03], 8)
    sites = [Vector((rng.uniform(-0.45, 0.5), rng.uniform(-0.05, 0.05), H * ((i + rng.uniform(0.1, 0.9)) / n))) for i in range(n)]
    out = []
    for i, s in enumerate(sites):
        b2 = bmesh.new()
        b2.from_mesh(blade)
        for j, q in enumerate(sites):
            if j == i:
                continue
            geom = b2.verts[:] + b2.edges[:] + b2.faces[:]
            if not geom:
                break
            r = bmesh.ops.bisect_plane(b2, geom=geom, plane_co=(s + q) / 2, plane_no=(q - s).normalized(), clear_outer=True)
            cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                bmesh.ops.contextual_create(b2, geom=cut)
        if len(b2.verts) < 4:
            b2.free()
            continue
        cen = sum((v.co for v in b2.verts), Vector()) / len(b2.verts)
        for v in b2.verts:
            v.co -= cen
        me = bpy.data.meshes.new("KerisPiece")
        b2.to_mesh(me)
        b2.free()
        # k marks the cutting edges, so they glow hotter than the flats.
        a = me.attributes.new("k", "FLOAT", "POINT")
        a.data.foreach_set("value", np.array([1.0 - min(1.0, abs((v.co + cen).y) / 0.05) for v in me.vertices], np.float32) * 0.95)
        out.append((cen, me))
    hc = Vector((0.15, 0, H + 0.5))
    for v in hilt.vertices:
        v.co -= hc
    hilt.attributes["k"].data.foreach_set("value", np.full(len(hilt.vertices), 0.52, np.float32))
    out.append((hc, hilt))
    return out, H


def keris():
    """Keris Petir. Shards assemble, the blade hangs, everything goes black for four frames, then it lands."""
    FORM, HANG, DROP, HIT, SHATTER = 20, 30, 34, 41, 74
    S = L.Stage(114, 37)
    pal = c.Palette((0.006, 0.002, 0.016), (0.055, 0.012, 0.30), (0.26, 0.07, 1.0), (0.66, 0.52, 1.0))
    gold = c.Palette((0.012, 0.005, 0.002), (0.20, 0.055, 0.004), (0.95, 0.36, 0.03), (1.0, 0.76, 0.25), (1.0, 0.97, 0.86))
    R = 2.5
    floor_mesh, cells = c.voronoi_floor(S.rng, R, 34)
    floor = L.base_stage(S, floor_mesh, None, accent=(0.35, 0.25, 1.0))
    rock = c.mat_rock("Rock", (0.034, 0.030, 0.052))
    cam = (-0.6, -16.4, 3.4)
    c.camera(cam, (0, 0, 3.35), 36, S.f, shake=[(HIT, .27), (SHATTER, .15)], drift=(1.4, 0.8, -0.1))
    bowl = c.grid_strip("Bowl", lambda u, v: (R * 1.13 * v * math.cos(c.TAU * u), R * 1.13 * v * math.sin(c.TAU * u), -0.75 + 0.55 * v ** 3), 64, 8)
    c.new_obj("Bowl", bowl, rock)
    m_sp, m_sg = c.mat_spark(pal), c.mat_spark(gold, "SparkGold")
    m_bl, m_sh, m_ed = c.mat_blade(gold), c.mat_solid(pal), c.mat_edge(pal)
    m_cu = c.mat_curtain(pal, streak=9.5, scroll=3.2)
    m_to = c.mat_curtain(pal, "Tongue", 3.3, False, 2.6, 0.35)
    m_fl, m_ri, m_vo = c.mat_flash(pal), c.mat_ring(pal), c.mat_void()
    m_rg = c.mat_ring(gold, "RingGold")
    m_bo, m_ha = c.mat_spark(pal, "Bolt"), c.mat_halo(pal)

    # Blade path shared by every chunk
    hover, land = 1.95, -0.45
    f = S.f.astype(float)
    lift = c.keys(f, [(0, hover), (HANG, hover)]) + 0.55 * c.smooth((f - HANG) / (DROP - HANG))
    y = np.where(f < DROP, lift, lift + (land - (hover + 0.55)) * c.in_quad((f - DROP) / (HIT - DROP)))
    y = np.where(f >= HIT, land, y)
    bob = 0.06 * np.sin(f / 5.0) * (f < HANG)
    pieces, H = keris_pieces(S.rng)
    for i, (cen, me) in enumerate(pieces):
        s = int(2 + 11 * S.rng.uniform())
        o = c.new_obj("Keris", me, m_bl)
        o["seed"] = float(S.rng.uniform(0, 40))
        a, r = S.rng.uniform(0, c.TAU), S.rng.uniform(2.5, 5.0)
        k = c.in_cubic((f - s) / (FORM - s))
        spiral = a + 2.2 * k
        off = np.stack([np.cos(spiral) * r * (1 - k), np.sin(spiral) * r * (1 - k) * 0.7, S.rng.uniform(-1.6, 1.8) * (1 - k)], 1)
        base = np.array([cen.x, cen.y, cen.z])
        pos = base + off + np.stack([0 * f, 0 * f, y + bob], 1)
        rot = np.outer(1 - k, S.rng.uniform(-5, 5, 3))
        # Shatter
        t = np.maximum(0, (f - SHATTER) / c.FPS)
        d = np.array([S.rng.normal(), S.rng.normal() - 0.3, S.rng.uniform(-0.2, 1.0)])
        d /= np.linalg.norm(d)
        burst, _ = L.ballistic(np.zeros(3), d * S.rng.uniform(6, 15), t, -8.0, 2.4)
        pos = pos + burst
        pos[:, 2] = np.where(f > SHATTER, np.maximum(pos[:, 2], 0.05), pos[:, 2])
        rot = rot + np.outer(t, S.rng.uniform(-9, 9, 3))
        kk = c.clamp01((f - SHATTER) / 30)
        heat = c.keys(f, [(0, 0.25), (s, 0.35), (FORM - 1, 0.9), (FORM, 2.0), (FORM + 5, 0.95), (DROP, 1.15), (HIT - 4, 1.5), (HIT, 2.0), (HIT + 6, 1.15),
                          (SHATTER - 9, 0.95), (SHATTER - 1, 1.9), (SHATTER, 2.0), (SHATTER + 6, 1.0), (SHATTER + 22, 0.25)])
        c.bake(o, f, loc=pos, rot=rot, scale=c.clamp01((f - s + 1) / 3), heat=heat, erode=c.keys(kk, [(0, 0), (0.18, 0), (0.85, 1.0), (1, 1.0)]))
        S.add("blade", o, s, SHATTER + 31)

    # Assembly
    L.inflow(S, m_sg, (0, 0, hover + 1.6), 38, 0, FORM, (2.5, 5.0), (0.3, 0.7), 2.0, 1.5)
    L.flash(S, c.mat_flash(gold, "FlashGold"), (0, -0.4, hover + 1.8), FORM, 4, 2.0, 1.7, cam)
    L.ring(S, m_rg, (0, 0, hover + 1.9), FORM, 12, 3.0, 0.5, 0.55, 1.6, 0, (0.22, 0.0))
    # Telegraph: a thin line and a tight ground ring show where it will land
    line = c.new_obj("Line", c.me_tube([(0, 0, 0.02), (0, 0, hover + 0.5)], 0.018, 6), m_bo)
    c.bake(line, S.span(FORM + 2, DROP - FORM), heat=c.keys(S.span(FORM + 2, DROP - FORM), [(FORM + 2, 0.5), (DROP, 1.9)]))
    S.add("telegraph", line, FORM + 2, DROP + 2)
    for s0 in (FORM + 2, FORM + 8):
        fr = S.span(s0, 9)
        k = (fr - s0) / 9
        o = c.new_obj("Telegraph", c.me_ring(0.86), m_ri)
        c.bake(o, fr, loc=np.tile([0, 0, 0.03], (len(fr), 1)), scale=3.2 - 2.3 * c.out_cubic(k), heat=0.8 + 0.9 * k, erode=0.10, t=k)
        S.add("telegraph", o, s0, s0 + 9)
    # Drop streaks
    for i in range(12):
        a = c.TAU * i / 12
        fr = S.span(DROP + 1 + i % 3, 7)
        o = c.new_obj("Streak", c.me_spark(), m_sg)
        z = np.interp(fr, f, y) + 1.5 + 3.0 * (i % 4) / 4
        c.bake(o, fr, loc=np.stack([np.full(len(fr), 0.55 * math.cos(a)), np.full(len(fr), 0.35 * math.sin(a)), z], 1),
               rot=np.tile([math.pi, 0, 0], (len(fr), 1)), scale=np.tile([0.5, 0.5, 3.4], (len(fr), 1)), heat=1.3)
        S.add("sparks", o, DROP + 1 + i % 3, HIT)
    L.void(S, m_vo, (0, 0, 1.4), HIT - 4, 4, 5.5)

    # Impact
    L.flash(S, m_fl, (0, -1.6, 0.95), HIT, 3, 5.0, 2.0, cam)
    L.slabs(S, cells, [floor, rock], HIT, 94, 114, 0.60, 0.72, 0.32, 5.6, R)
    L.cracks(S, c.mat_cracks(pal, "Pit", 0.95), (0, 0, 0), HIT, 101, 2.6, HIT + 26, 2, 2.0, -0.32, 0.4)
    L.cracks(S, c.mat_cracks(pal, "Outer", 0.55), (0, 0, 0), HIT, 102, 5.6, HIT + 14, 5, 1.8, 0.014, 0.25)
    L.crystals(S, [m_sh, m_ed], (0, 0, 0), 30, HIT + 1, 40, (0.75, 3.0), (1.0, 3.3), 0.85, 2.0, 4)
    L.curtain(S, m_cu, (0, 0, -0.1), HIT, 22, 2.0, 3.4, 5, 0.8, 2.0, 0.30)
    L.curtain(S, m_cu, (0, 0, -0.1), HIT + 1, 26, 0.95, 6.0, 5, 0.45, 2.0, 0.34)
    L.tongues(S, m_to, (0, 0, -0.05), 12, HIT + 1, 22, 2.4, 3.2, (0.8, 1.5), 4, 1.9, 0.40)
    L.ring(S, m_ri, (0, 0, 0), HIT, 13, 6.2, 1.4, 0.35, 1.9, 0.05)
    L.sparks(S, m_sp, (0, 0, 0.5), 74, HIT, (15, 32), (10, 25), (0, 0, 1), 1.3, -11, 2.2, (0.55, 1.2), 0.7, 3)
    L.debris(S, rock, (0, 0, 0.2), 26, HIT, (24, 42), (6, 12), (0.10, 0.32), 0.95)
    top = (0.3, 0, 10.0)
    L.lightning(S, m_bo, top, (0.1, -0.1, 0.1), HIT, HIT + 14, 2, 0.13, 0.055, 3, 2.0, 0.35, m_ha)
    for i in range(5):
        a = c.TAU * i / 5 + 0.4
        s0 = HIT + 13 + 5 * i
        L.lightning(S, m_bo, (0.12, 0, 3.5), (2.7 * math.cos(a), 2.0 * math.sin(a), 0.1), s0, s0 + 6, 2, 0.22, 0.026, 2, 2.0, 0.2, m_ha)

    # Release: blade shatters upward and out
    mid = (0.1, -0.2, 2.1)
    L.void(S, m_vo, (0, 0, 2.4), SHATTER - 3, 3, 3.6)
    L.flash(S, m_fl, (0, -1.2, 2.1), SHATTER, 3, 3.6, 2.0, cam, 0.35)
    L.ring(S, m_ri, (0, 0, 2.1), SHATTER, 11, 4.4, 0.6, 0.35, 1.8, 0, (0.30, 0.12))
    L.shards(S, [m_sh, m_ed], mid, 44, SHATTER, (18, 34), (7, 18), (0.5, 1.3), (0, 0, 1), 2.6, -7, 2.9, 2.0, jitter=0.7)
    L.sparks(S, m_sg, mid, 58, SHATTER, (16, 34), (8, 20), (0, 0, 1), 2.5, -9, 2.4, (0.5, 1.0), 0.6, 2)
    L.smoke(S, c.mat_smoke(pal, (0.022, 0.015, 0.048)), (0, 0, 0.3), 9, HIT + 6, (24, 40), 2.1, (0.7, 1.25), 0.7, 2.4, 1.1, 8, 6, start_erode=0.42)
    L.sparks(S, m_sp, (0, 0, 0.6), 34, SHATTER - 6, (20, 36), (0.9, 3.0), (0, 0, 1), 1.0, 1.6, 1.0, (0.2, 0.4), 1.7, 14, 1.4)
    L.pulse_light(S, (0, -1.0, hover + 2.0), (1.0, 0.62, 0.22), [(0, 0), (FORM - 1, 260), (FORM, 1500), (FORM + 6, 420), (DROP, 380), (HIT - 5, 380), (HIT - 4, 0)], 0.6, "Gold")
    L.pulse_light(S, (0, -1.0, 1.7), (0.40, 0.24, 1.0), [(HIT - 1, 0), (HIT, 9000), (HIT + 2, 6200), (HIT + 10, 2600), (HIT + 13, 3200), (HIT + 28, 1500), (SHATTER - 4, 900),
                                                        (SHATTER - 3, 0), (SHATTER - 1, 0), (SHATTER, 6400), (SHATTER + 3, 3300), (SHATTER + 14, 900), (SHATTER + 32, 0)], 0.8)
    return S, dict(name="Keris Petir", kind="ULTIMATE", hit=HIT)


EFFECTS = {"celurit": celurit, "krakatau": krakatau, "keris": keris}
