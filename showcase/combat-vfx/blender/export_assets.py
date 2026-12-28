"""Bake game-ready assets: blender -b --factory-startup --python-exit-code 1 --python export_assets.py -- OUT_DIR [mesh|puff|flame]

mesh   krakatau.glb       floor, 46 floor tiles with rest-position UVs, wall, flame card, comet, rocks
puff   puff_8x8.png       one-shot fire-to-smoke flipbook, 64 frames
flame  flame_8x8.png      seamless looping flame flipbook, 64 frames
"""
import math
import os
import sys
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx_core as c  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT, WHAT = os.path.abspath(args[0]), args[1] if len(args) > 1 else "mesh"
os.makedirs(OUT, exist_ok=True)
FIRE = c.Palette((0.010, 0.002, 0.001), (0.22, 0.010, 0.001), (0.95, 0.13, 0.006), (1.0, 0.55, 0.06), (1.0, 0.96, 0.80))
CELL, GRID, OVER = 128, 8, 2


def flipbook(scene, name, frames):
    """Render cells at double size, average down in premultiplied space, pad each cell so mips do not bleed."""
    r = scene.render
    r.engine, r.film_transparent = "CYCLES", True
    r.resolution_x = r.resolution_y = CELL * OVER
    r.image_settings.file_format, r.image_settings.color_mode = "OPEN_EXR", "RGBA"
    r.image_settings.color_depth = "16"
    scene.view_settings.view_transform = "Standard"
    scene.cycles.samples, scene.cycles.use_denoising = 12, True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 1, 24
    r.threads_mode, r.threads = "FIXED", 2
    sheet = np.zeros((CELL * GRID, CELL * GRID, 4), np.float32)
    tmp = os.path.join(OUT, "_cell.exr")
    for i in range(frames):
        scene.frame_set(i)
        r.filepath = tmp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp, check_existing=False)
        px = np.empty(len(img.pixels), np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        px = px.reshape(CELL * OVER, CELL * OVER, 4)[::-1]          # premultiplied linear, top row first
        px = px.reshape(CELL, OVER, CELL, OVER, 4).mean((1, 3))
        fade = np.minimum(np.arange(CELL), np.arange(CELL)[::-1]) / 3.0
        edge = np.clip(np.minimum.outer(fade, fade), 0, 1)[..., None]
        y, x = divmod(i, GRID)
        sheet[y * CELL:(y + 1) * CELL, x * CELL:(x + 1) * CELL] = px * edge
    a = np.clip(sheet[..., 3:], 0, 1)
    rgb = np.clip(np.where(a > 1e-3, sheet[..., :3] / np.maximum(a, 1e-3), 0), 0, 1)
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(np.maximum(rgb, 1e-9), 1 / 2.4) - 0.055)
    # Straight alpha needs colour under the transparent pixels, or edges pick up a dark fringe.
    solid = a[..., 0] > 0.02
    mean = rgb[solid].mean(0) if solid.any() else np.zeros(3)
    rgb = np.where(solid[..., None], rgb, mean)
    out = bpy.data.images.new(name, CELL * GRID, CELL * GRID, alpha=True)
    out.alpha_mode = "STRAIGHT"
    out.pixels.foreach_set(np.concatenate([rgb, a], 2)[::-1].astype(np.float32).ravel())
    out.filepath_raw, out.file_format = os.path.join(OUT, name + ".png"), "PNG"
    out.save()
    os.remove(tmp)
    print("FLIPBOOK", name, out.size[:], "coverage per row", np.round(a[..., 0].reshape(GRID, -1).mean(1), 3))


def ortho(scene, z, scale):
    cam = bpy.data.cameras.new("Cam")
    cam.type, cam.ortho_scale = "ORTHO", scale
    o = c.link(bpy.data.objects.new("Cam", cam))
    o.location, o.rotation_euler = (0, -6, z), (math.pi / 2, 0, 0)
    scene.camera = o
    c.world(strength=0.0)


if WHAT == "mesh":
    scene, rng = c.reset(23)
    floor, rock, fx = (bpy.data.materials.new(n) for n in ("Floor", "Rock", "Energy"))
    outer, cells = c.voronoi_floor(rng, 3.1, 46)
    c.new_obj("Floor", outer, floor)
    for i, (cen, poly) in enumerate(cells):
        o = c.new_obj(f"Slab_{i:02d}", c.me_slab(cen, poly, 0.34 * rng.uniform(0.8, 1.4), rng), [floor, rock])
        o.location = (cen.x, cen.y, 0)
    R = 3.1 * 1.13
    c.new_obj("Bowl", c.grid_strip("Bowl", lambda u, v: (R * v * math.cos(c.TAU * u), R * v * math.sin(c.TAU * u), -0.75 + 0.55 * v ** 3), 64, 8), rock)
    c.new_obj("Wall", c.me_curtain(1.0, 0.6, nu=64, nv=10), fx)
    c.new_obj("Tongue", c.me_tongue(), fx)
    c.new_obj("Ring", c.me_ring(0.35, nu=64, nv=6), fx)
    # Comet carries its gradient in UV.x because not every engine imports custom vertex attributes.
    sp = c.me_spark()
    uv = sp.uv_layers.new(name="UVMap")
    k = np.array([sp.attributes["k"].data[l.vertex_index].value for l in sp.loops], np.float32)
    uv.data.foreach_set("uv", np.stack([k, np.zeros_like(k)], 1).ravel())
    c.new_obj("Comet", sp, fx)
    for i in range(3):
        c.new_obj(f"Rock_{i}", c.me_rock(rng), rock)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "krakatau.glb"), export_format="GLB", export_yup=True,
                              export_animations=False, export_attributes=False, export_extras=False)
    print("MESH", len(cells), "tiles,", sum(len(p.vertices) - 2 for o in scene.objects if o.type == "MESH" for p in o.data.polygons), "triangles total")

elif WHAT == "puff":
    scene, rng = c.reset(5)
    ortho(scene, 0.15, 2.3)
    c.light("Sun", "SUN", (0, 0, 5), (1.0, 0.92, 0.88), 2.2, 0.3, (math.radians(35), math.radians(-25), 0))
    mat = c.mat_smoke(FIRE, (0.075, 0.060, 0.066))
    f = np.arange(64)
    k = f / 63
    for i in range(5):
        a = c.TAU * i / 5 + 0.4
        o = c.new_obj("Puff", c.me_puff(rng), mat)
        o["seed"] = float(rng.uniform(0, 60))
        g = c.out_cubic((f + 2) / 22)
        d = np.array([math.cos(a) * 0.36, math.sin(a) * 0.2, 0.05 + 0.14 * (i % 2)])
        c.bake(o, f, loc=np.outer(g, d) + np.outer(k, [0, 0, 0.32]), rot=np.outer(k, rng.uniform(-0.8, 0.8, 3)) + rng.uniform(0, 6, 3),
               scale=(0.34 + 0.72 * g) * rng.uniform(0.85, 1.1), heat=2.0 * np.exp(-f / 14), erode=c.keys(k, [(0, 0.12), (0.3, 0.20), (1, 0.74)]), t=f / 30)
    flipbook(scene, "puff_8x8", 64)

elif WHAT == "flame":
    # The loop is exact: noise is sampled on a circle in time, so frame 64 would equal frame 0.
    scene, rng = c.reset(8)
    ortho(scene, 0.0, 2.0)
    mat, N = c.material("Flame")
    u, v = N.uv()
    ca, sa = N.attr("ca"), N.attr("sa")
    x = N.mul(N.sub(u, 0.5), 2.0)
    warp = N.noise(N.xyz(N.mul(x, 1.3), N.add(N.mul(v, 1.6), N.mul(ca, 0.55)), N.mul(sa, 0.55)), 1.0, 2.0, 0.5)
    sway = N.mul(N.mul(N.sub(warp, 0.5), 1.5), v)
    lick = N.noise(N.xyz(N.mul(N.add(x, sway), 2.6), N.add(N.mul(v, 1.9), N.mul(sa, 0.8)), N.mul(ca, 0.8)), 1.0, 3.0, 0.6)
    w = N.mul(N.mul(N.pow(N.sub(1.0, v), 0.75), N.step(v, -0.05, 0.16)), 0.80)
    body = N.sub(1.0, N.div(N.m("ABSOLUTE", N.add(x, sway)), N.add(w, 0.001)))
    val = N.add(body, N.mul(N.sub(lick, 0.5), 1.9))
    alpha = N.step(val, 0.02, 0.34)
    col, s = c.heat_out(N, FIRE, N.mul(N.add(0.35, N.mul(val, 0.85)), N.sub(1.9, N.mul(v, 1.15))), 0.8)
    c.finish(N, col, s, alpha)
    o = c.new_obj("Flame", c.me_card(), mat)
    f = np.arange(64)
    o["ca"], o["sa"] = 0.0, 0.0
    c.bake(o, f, **{'["ca"]': np.cos(c.TAU * f / 64), '["sa"]': np.sin(c.TAU * f / 64)})
    flipbook(scene, "flame_8x8", 64)
