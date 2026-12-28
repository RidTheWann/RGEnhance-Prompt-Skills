"""Simulate fire and smoke in 3D with Blender's gas solver and render them as flipbook masters.

    blender -b --factory-startup --python-exit-code 1 --python bake_volumes.py -- OUT_DIR fireball|ground_smoke [--threads 2] [--res 96]

The render is lit in grey: smoke takes light from one side, flame glows through its folds. Value becomes colour later,
in the same way as for every other master. Takes some minutes. Pack the result with

    python3 sim_flipbooks.py assets/flipbooks --volume OUT_DIR/fireball.npy
"""
import argparse
import math
import os
import shutil
import sys
import tempfile
import time

import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("name", choices=("fireball", "ground_smoke"))
ap.add_argument("--threads", type=int, default=2)
ap.add_argument("--res", type=int, default=96)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
FIRE = a.name == "fireball"
FRAMES, GRID, CELL, OVER = 64, 8, 128, 2
rng = np.random.default_rng(7 if FIRE else 19)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.render.fps = 1, FRAMES, 30
scene.render.threads_mode, scene.render.threads = "FIXED", a.threads


def flow(loc, radius, speed, frames, temperature, fuel):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=radius, subdivisions=2, location=loc)
    o = bpy.context.object
    o.hide_render = True
    m = o.modifiers.new("Flow", "FLUID")
    m.fluid_type = "FLOW"
    f = m.flow_settings
    f.flow_type, f.flow_behavior = ("BOTH" if fuel else "SMOKE"), "INFLOW"
    f.density, f.temperature, f.fuel_amount = 1.0, temperature, fuel
    f.use_initial_velocity, f.velocity_coord = True, speed
    f.use_inflow = True
    f.keyframe_insert("use_inflow", frame=1)
    f.use_inflow = False
    f.keyframe_insert("use_inflow", frame=frames)


bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
dom = bpy.context.object
mod = dom.modifiers.new("Domain", "FLUID")
mod.fluid_type = "DOMAIN"
d = mod.domain_settings
d.domain_type, d.resolution_max = "GAS", a.res
cache = tempfile.mkdtemp(prefix="vfx_gas_")
a.out = os.path.abspath(a.out)
os.chdir(cache)      # the solver drops a 24 MB noise tile into the working folder
d.cache_directory, d.cache_type = cache, "ALL"
d.cache_frame_start, d.cache_frame_end = 1, FRAMES
d.use_noise, d.noise_scale, d.noise_strength = True, 2, 1.6
d.vorticity, d.use_dissolve_smoke, d.use_dissolve_smoke_log = 0.35, True, True
if FIRE:
    dom.scale, dom.location = (4.6, 4.6, 5.0), (0, 0, 2.5)
    d.time_scale, d.alpha, d.beta = 1.0, 0.6, 1.4
    d.burning_rate, d.flame_smoke, d.flame_vorticity, d.flame_max_temp, d.flame_ignition = 0.85, 1.0, 0.7, 2.6, 1.4
    d.dissolve_speed = 42
    flow((0, 0, 1.0), 0.42, (0, 0, 2.5), 6, 1.6, 1.9)
    for i in range(9):
        t = math.tau * (i + rng.uniform(0, 0.7)) / 9
        s = rng.uniform(3.0, 6.0)
        flow((0.35 * math.cos(t), 0.35 * math.sin(t), 0.9 + 0.3 * rng.random()), rng.uniform(0.16, 0.30), (s * math.cos(t), s * math.sin(t), rng.uniform(0.5, 5.0)), int(rng.integers(4, 7)), 1.5, 1.7)
else:
    dom.scale, dom.location = (5.6, 3.6, 3.0), (0, 0, 1.5)
    d.time_scale, d.alpha, d.beta = 1.0, 0.25, 0.35
    d.dissolve_speed = 46
    for i in range(12):
        side = -1 if i % 2 else 1
        s = rng.uniform(3.0, 7.5)
        flow((0.3 * side * rng.uniform(0.3, 1.6), rng.uniform(-0.6, 0.6), 0.25 + 0.2 * rng.random()), rng.uniform(0.18, 0.32), (side * s, rng.uniform(-1.0, 1.0), rng.uniform(0.3, 2.6)), int(rng.integers(4, 8)), 0.6, 0.0)

t0 = time.time()
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = dom
bpy.ops.fluid.bake_all()
print("BAKED", round(time.time() - t0, 1), "s", flush=True)

mat = bpy.data.materials.new("Gas")
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
attr = lambda n: next(o for o in (lambda x: (setattr(x, "attribute_name", n), x)[1])(nt.nodes.new("ShaderNodeAttribute")).outputs if o.name in ("Factor", "Fac"))
link = nt.links.new
vol.inputs["Color"].default_value = (0.62, 0.62, 0.62, 1)
vol.inputs["Anisotropy"].default_value = 0.1
dens = nt.nodes.new("ShaderNodeMath")
dens.operation = "MULTIPLY"
link(attr("density"), dens.inputs[0])
dens.inputs[1].default_value = 16.0 if FIRE else 13.0
link(dens.outputs[0], vol.inputs["Density"])
if FIRE:
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value, ramp.inputs["To Max"].default_value = 0.12, 0.95, 30.0
    link(attr("flame"), ramp.inputs["Value"])
    link(ramp.outputs[0], vol.inputs["Emission Strength"])
    vol.inputs["Emission Color"].default_value = (1, 1, 1, 1)
link(vol.outputs[0], out.inputs["Volume"])
dom.data.materials.append(mat)

world = bpy.data.worlds.new("W")
scene.world = world
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.05, 1)
for rot, power in (((0.55, -0.75, 0), 5.5), ((-1.0, 1.2, 0), 0.8)):
    l = bpy.data.lights.new("Sun", "SUN")
    l.energy, l.angle = power, 0.3
    o = bpy.data.objects.new("Sun", l)
    o.rotation_euler = rot
    scene.collection.objects.link(o)
cam = bpy.data.cameras.new("Cam")
cam.type, cam.ortho_scale = "ORTHO", 4.7 if FIRE else 5.4
co = bpy.data.objects.new("Cam", cam)
co.location, co.rotation_euler = (0, -12, 2.25 if FIRE else 1.75), (math.pi / 2, 0, 0)
scene.collection.objects.link(co)
scene.camera = co

r = scene.render
r.engine, r.film_transparent = "CYCLES", True
r.resolution_x = r.resolution_y = CELL * OVER
r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "OPEN_EXR", "RGBA", "16"
scene.view_settings.view_transform = "Standard"
c = scene.cycles
c.samples, c.use_denoising, c.volume_bounces, c.max_bounces, c.transparent_max_bounces = 14, True, 1, 2, 4
if hasattr(c, "volume_biased"):
    c.volume_biased = True
c.volume_step_rate, c.volume_max_steps = 1.6, 160

sheet = np.zeros((CELL * GRID, CELL * GRID, 2))
fade = np.clip(np.minimum(np.arange(CELL), np.arange(CELL)[::-1]) / 6 - 0.15, 0, 1)
tmp = os.path.join(cache, "cell.exr")
for i in range(FRAMES):
    scene.frame_set(i + 1)
    r.filepath = tmp
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(tmp, check_existing=False)
    px = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    px = px.reshape(CELL * OVER, CELL * OVER, 4)[::-1].reshape(CELL, OVER, CELL, OVER, 4).mean((1, 3))
    al = np.clip(px[..., 3], 0, 1)
    v = np.where(al > 0.01, px[..., 1] / np.maximum(al, 0.01), 0)
    # Smoke fills the lower half of the scale and fire the upper half.
    v = np.where(v < 0.55, v * 0.95, 0.52 + 0.48 * (1 - np.exp(-(v - 0.55) * 0.55)))
    al = np.clip((al - 0.06) / 0.80, 0, 1) * np.minimum.outer(fade, fade)
    y, x = divmod(i, GRID)
    sheet[y * CELL:(y + 1) * CELL, x * CELL:(x + 1) * CELL] = np.stack([v, al], -1)
    if i % 16 == 0:
        print("FRAME", i, round(time.time() - t0, 1), "s, coverage", round(float(al.mean()), 3), "peak", round(float(v.max()), 2), flush=True)
np.save(os.path.join(a.out, a.name + ".npy"), sheet.astype(np.float32))
os.chdir(a.out)
shutil.rmtree(cache, ignore_errors=True)
print("DONE", a.name, round(time.time() - t0, 1), "s")
