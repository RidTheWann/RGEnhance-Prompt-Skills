"""blender -b --factory-startup --python-exit-code 1 --python render.py -- EFFECT OUT_DIR [--frames 1,5,9 | --range A B] [--samples N] [--scale PCT] [--engine CYCLES|BLENDER_EEVEE] [--save FILE.blend]"""
import argparse
import json
import os
import sys
import time
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx_core as c      # noqa: E402
import fx_effects as fx  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("effect", choices=sorted(fx.EFFECTS))
ap.add_argument("out")
ap.add_argument("--frames")
ap.add_argument("--range", nargs=2, type=int)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--engine", default="CYCLES")
ap.add_argument("--threads", type=int, default=0)
ap.add_argument("--save")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

t0 = time.time()
stage, info = fx.EFFECTS[a.effect]()
scene = stage.scene
c.setup_render(scene, stage.total, samples=a.samples, engine=a.engine)
c.bloom(scene)
scene.render.resolution_percentage = a.scale
if a.threads:
    scene.render.threads_mode, scene.render.threads = "FIXED", a.threads
info.update(total=stage.total, fps=c.FPS, objects=len(scene.objects), layers=stage.count, build_seconds=round(time.time() - t0, 1))
print("INFO", json.dumps(info))
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
frames = [int(x) for x in a.frames.split(",")] if a.frames else range(*(a.range or (0, stage.total)), a.step) if a.range else range(0, stage.total, a.step)
if a.out != "-":
    os.makedirs(a.out, exist_ok=True)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(os.path.abspath(a.out), f"{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {f} {time.time() - t:.2f}s", flush=True)
