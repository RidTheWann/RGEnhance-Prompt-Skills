"""Rebuild effect materials from real-time engines as Blender node graphs and bake them to flipbook masters.

    blender -b --factory-startup --python-exit-code 1 --python bake_materials.py -- OUT_DIR vortex,dome [--threads 2]

Roblox has no custom shaders, so the shader work happens here. Each sheet is a set of meshes wearing a graph made of the
same parts as an engine material: noise that pans over the surface, a second noise that bends the first, a mask, an erosion
threshold with a hot edge, a fresnel rim and a darker inside. Noise lives on a 4D torus, so it repeats exactly around the
mesh, along it and in time. Value becomes colour later, as for every other master. Pack with sim_flipbooks.py --volume.
"""
import argparse
import math
import os
import sys
import tempfile
import time

import bpy
import numpy as np

TAU = math.tau
GRID, CELL, OVER, FRAMES = 4, 256, 2, 16
HERO = 4      # a one-shot also gets NAME_hit: its first frames at 512 px, for the moment everyone looks at
LONG = ("crown", "ejecta", "fire_bloom")      # these also get NAME_mid, see sim_flipbooks.py
MID, END = (4, 5.5, 7, 8.5), tuple(9 + i * 0.66 for i in range(16))
SHEETS = {}


def sheet(name, view, loop=False):
    """view is (tilt in degrees above the horizon, height of the picture centre, width of the picture)."""
    def wrap(fn):
        SHEETS[name] = (fn, view, loop)
        return fn
    return wrap


# ---------------------------------------------------------------- node graph with ordinary arithmetic

class Sock:
    def __init__(self, g, s):
        self.g, self.s = g, s

    def __add__(a, b): return a.g.op("ADD", a, b)
    def __radd__(a, b): return a.g.op("ADD", b, a)
    def __sub__(a, b): return a.g.op("SUBTRACT", a, b)
    def __rsub__(a, b): return a.g.op("SUBTRACT", b, a)
    def __mul__(a, b): return a.g.op("MULTIPLY", a, b)
    def __rmul__(a, b): return a.g.op("MULTIPLY", b, a)
    def __truediv__(a, b): return a.g.op("DIVIDE", a, b)
    def __pow__(a, b): return a.g.op("POWER", a, b)


class Graph:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        uv = self.nt.nodes.new("ShaderNodeUVMap")
        sep = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.nt.links.new(uv.outputs[0], sep.inputs[0])
        self.u, self.v = Sock(self, sep.outputs[0]), Sock(self, sep.outputs[1])
        t = self.nt.nodes.new("ShaderNodeValue")
        t.name = "T"
        self.t = Sock(self, t.outputs[0])
        geo = self.nt.nodes.new("ShaderNodeNewGeometry")
        self.back = Sock(self, geo.outputs["Backfacing"])
        lw = self.nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs[0].default_value = 0.4
        self.rim = Sock(self, lw.outputs["Facing"])

    def put(self, value, slot):
        if isinstance(value, Sock):
            self.nt.links.new(value.s, slot)
        else:
            slot.default_value = value

    def op(self, kind, *args):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = kind
        for a, slot in zip(args, n.inputs):
            self.put(a, slot)
        return Sock(self, n.outputs[0])

    def step(self, x, lo, hi, a=0.0, b=1.0):
        """Smooth ramp of x from lo..hi to a..b. The limits may be sockets, which is how a threshold moves in time."""
        n = self.nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for value, slot in ((x, "Value"), (lo, "From Min"), (hi, "From Max"), (a, "To Min"), (b, "To Max")):
            self.put(value, n.inputs[slot])
        return Sock(self, n.outputs[0])

    def key(self, *points):
        """Curve over time, straight between the points."""
        out = None
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            n = self.nt.nodes.new("ShaderNodeMapRange")
            for value, slot in ((self.t, "Value"), (x0, "From Min"), (x1, "From Max"), (0.0, "To Min"), (y1 - y0, "To Max")):
                self.put(value, n.inputs[slot])
            piece = Sock(self, n.outputs[0])
            out = piece if out is None else out + piece
        return out + points[0][1]

    def noise(self, u, v, around=1.5, along=0.6, detail=5.0, rough=0.62, seed=0.0, distort=0.0):
        """Noise on a torus: periodic in u and in v, both counted in turns."""
        vec = self.nt.nodes.new("ShaderNodeCombineXYZ")
        for i, s in enumerate((self.op("COSINE", u * TAU) * around + seed * 3.7, self.op("SINE", u * TAU) * around - seed * 5.1, self.op("COSINE", v * TAU) * along + seed * 1.9)):
            self.put(s, vec.inputs[i])
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        for slot, value in (("Scale", 1.0), ("Detail", detail), ("Roughness", rough), ("Distortion", distort)):
            n.inputs[slot].default_value = value
        self.nt.links.new(vec.outputs[0], n.inputs["Vector"])
        self.put(self.op("SINE", v * TAU) * along + seed, n.inputs["W"])
        return Sock(self, n.outputs[0])

    def finish(self, body, cut, tone, soft=0.045, hot=0.35, width=0.05, inside=0.5, gain=1.0):
        """Erode body at cut, light the fresh edge, shade the far wall and send it to the surface."""
        d = body - cut
        alpha = self.step(d, 0.0, soft)
        edge = self.step(d, 0.0, width) * self.step(d, width, width * 2.4, 1.0, 0.0)
        value = (tone + edge * hot) * gain * (1.0 - self.back * inside)
        self.surface(value, alpha)

    def surface(self, value, alpha):
        new, link = self.nt.nodes.new, self.nt.links.new
        em, tr, mix, out = new("ShaderNodeEmission"), new("ShaderNodeBsdfTransparent"), new("ShaderNodeMixShader"), new("ShaderNodeOutputMaterial")
        self.put(self.op("MINIMUM", self.op("MAXIMUM", value, 0.0), 4.0) if isinstance(value, Sock) else value, em.inputs["Strength"])
        self.put(alpha, mix.inputs[0])
        link(tr.outputs[0], mix.inputs[1])
        link(em.outputs[0], mix.inputs[2])
        link(mix.outputs[0], out.inputs[0])


# ---------------------------------------------------------------- shapes

def grid_mesh(name, graph, point, nu=128, nv=48, closed=True):
    """Surface from point(u, v). The UV map stores u and v, in turns and in height."""
    verts = [point(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new()
    loops = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", loops)
    uv.data.foreach_set("uv", np.stack([(loops % (nu + 1)) / nu, (loops // (nu + 1)) / nv], 1).ravel())
    me.shade_smooth()
    me.materials.append(graph.mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lathe(profile, lean=0.0):
    def point(u, v):
        r, z = profile(v)
        return r * math.cos(TAU * u) + lean * math.sin(v * 5.0), r * math.sin(TAU * u), z
    return point


def strands(g, u, v, seed, around, along, fine=2.6):
    """Two noises multiplied, the second bent by the first. This is what makes fibres instead of clouds."""
    bend = g.noise(u, v, around * 0.6, along * 0.8, 2.0, 0.5, seed + 9.0) - 0.5
    a = g.noise(u + bend * 0.10, v + bend * 0.16, around, along, 5.0, 0.60, seed)
    b = g.noise(u + bend * 0.05, v + bend * 0.10, around * fine, along * 1.7, 3.0, 0.55, seed + 4.0)
    return a * 0.66 + b * 0.44, b, a


# ---------------------------------------------------------------- loops, one turn per sheet

@sheet("vortex", (9, 0.50, 1.10), loop=True)
def _():
    for i, (s, twist, cut, gain) in enumerate(((1.0, 0.85, 0.585, 0.75), (0.80, 1.1, 0.555, 0.90), (0.55, 1.5, 0.52, 1.05), (0.26, 2.2, 0.47, 1.25))):
        g = Graph(f"m{i}")
        u = g.u + g.v * twist - g.t * (1 if i < 2 else 2)
        body, fine, wide = strands(g, u, g.v * 0.5, i + 1.3, 1.5 + 0.25 * i, 0.55)
        ends = g.step(g.v, 0.0, 0.10) * g.step(g.v, 0.80, 1.0, 1.0, 0.0)
        tone = g.step(fine * 0.6 + wide * 0.5, 0.42, 0.70, 0.02, 0.92) + g.rim * 0.16
        g.finish(body, cut + (1.0 - ends) * 0.30, tone, gain=gain, hot=g.step(g.v, 0.03, 0.14, 0.0, 0.30), inside=0.60)
        grid_mesh(f"s{i}", g, lathe(lambda v, s=s: (s * (0.055 + 0.40 * v ** 1.45 + 0.030 * math.sin(v * 8.0)), v), 0.028))


@sheet("column", (4, 0.50, 1.10), loop=True)
def _():
    for i, (s, cut, gain) in enumerate(((1.0, 0.60, 0.70), (0.72, 0.555, 0.95), (0.42, 0.47, 1.30))):
        g = Graph(f"m{i}")
        u = g.u + g.v * (0.25 + 0.2 * i) - g.t
        body, fine, wide = strands(g, u, g.v * 0.45 - g.t, i + 2.1, 2.3, 0.34)
        ends = g.step(g.v, 0.0, 0.06) * g.step(g.v, 0.72, 1.0, 1.0, 0.0)
        tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.68, 0.05, 0.95) + g.rim * 0.12
        g.finish(body, cut + (1.0 - ends) * 0.30, tone, gain=gain, hot=g.step(g.v, 0.03, 0.14, 0.0, 0.35), inside=0.5)
        grid_mesh(f"s{i}", g, lathe(lambda v, s=s: (s * (0.17 + 0.16 * math.exp(-v * 9.0) + 0.05 * v), v)))


@sheet("aura", (6, 0.46, 1.06), loop=True)
def _():
    for i, (s, cut, gain) in enumerate(((1.0, 0.56, 0.80), (0.74, 0.55, 1.0))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + g.v * 0.12, g.v * 0.55 - g.t, i + 6.4, 2.0, 0.42)
        climb = g.step(g.v, 0.10, 1.0, 0.0, 0.26) + g.step(g.v, 0.0, 0.10, 0.25, 0.0)
        tone = g.step(fine * 0.6 + wide * 0.5 - g.v * 0.12, 0.36, 0.64, 0.05, 1.0)
        g.finish(body, cut + climb - 0.10, tone, gain=gain, hot=g.step(g.v, 0.05, 0.22, 0.0, 0.45), inside=0.62)
        grid_mesh(f"s{i}", g, lathe(lambda v, s=s: (s * (0.20 + 0.10 * math.sin(math.pi * min(1, v * 1.4))) * (1 - 0.55 * v), v * (0.92 if s == 1 else 0.78))))


@sheet("whirl", (90, 0.0, 1.06), loop=True)
def _():
    for i, (z, arms, cut, gain) in enumerate(((0.0, 1.15, 0.515, 0.80), (0.05, 1.45, 0.56, 1.10))):
        g = Graph(f"m{i}")
        # v grows outward. Spiral arms come from adding radius to the angle, the inner part turns faster.
        body, fine, wide = strands(g, g.u - g.v * arms - g.t, g.v * 0.5 + g.t, i + 11.2, 1.35, 0.45)
        edge = g.step(g.v, 0.62, 1.0, 0.0, 0.30) + g.step(g.v, 0.03, 0.16, 0.30, 0.0)
        tone = g.step(fine * 0.6 + wide * 0.5, 0.42, 0.68, 0.02, 0.95) + g.step(g.v, 0.05, 0.45, 0.30, 0.0)
        g.finish(body, cut + edge, tone, gain=gain, hot=0.32, inside=0.0)
        grid_mesh(f"s{i}", g, lambda u, v, z=z: (0.5 * v * math.cos(TAU * u), 0.5 * v * math.sin(TAU * u), z), 160, 40)


@sheet("accretion", (0, 0.0, 0.98), loop=True)
def _():
    def ring(name, seed, r0, r1, place, cut, gain, beam, turns=1):
        g = Graph(name)
        body, fine, wide = strands(g, g.u - g.v * 0.35 - g.t * turns, g.v * 0.45, seed, 1.3, 0.75)
        edge = g.step(g.v, 0.55, 1.0, 0.0, 0.28) + g.step(g.v, 0.0, 0.05, 0.3, 0.0)
        # The side that turns toward the viewer is brighter.
        toward = g.op("COSINE", (g.u - 0.5) * TAU) * beam
        tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.66, 0.10, 0.85) + g.step(g.v, 0.0, 0.35, 0.50, 0.0) + toward
        g.finish(body, cut + edge, tone, gain=gain, hot=0.25, inside=0.0)
        grid_mesh(name, g, lambda u, v: place((r0 + (r1 - r0) * v) * math.cos(TAU * u), (r0 + (r1 - r0) * v) * math.sin(TAU * u)), 192, 24)
    tilt = math.radians(13)
    ring("disc", 21.0, 0.165, 0.485, lambda x, y: (x, y * math.cos(tilt), -y * math.sin(tilt)), 0.50, 0.95, 0.22)
    ring("bent", 27.0, 0.158, 0.255, lambda x, z: (x, 0.02, z * (1.04 if z > 0 else 0.98)), 0.45, 0.85, 0.16)
    hole = Graph("hole")
    hole.surface(0.0, 1.0)
    grid_mesh("hole", hole, lambda u, v: (0.148 * math.sin(math.pi * v) * math.cos(TAU * u), 0.148 * math.sin(math.pi * v) * math.sin(TAU * u), 0.148 * math.cos(math.pi * v)), 64, 32)
    photon = Graph("photon")
    photon.surface(1.0, photon.step(photon.op("ABSOLUTE", photon.v - 0.5), 0.12, 0.5, 1.0, 0.0))
    grid_mesh("photon", photon, lambda u, v: ((0.146 + 0.014 * v) * math.cos(TAU * u), -0.16, (0.146 + 0.014 * v) * math.sin(TAU * u)), 128, 4)


@sheet("gate", (0, 0.0, 1.06), loop=True)
def _():
    for i, (y, r0, r1, cut, gain) in enumerate(((0.10, 0.02, 0.44, 0.50, 0.55), (0.0, 0.26, 0.52, 0.50, 1.05))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + g.v * (0.20 + 0.5 * i) + g.t, g.v * 0.5 + g.t * (1 - i), i + 31.0, 2.4 - i * 0.7, 0.5)
        if i:
            lip = g.step(g.op("ABSOLUTE", g.v - 0.42), 0.02, 0.62, 0.16, -0.32)
            tone = g.step(fine * 0.6 + wide * 0.5, 0.38, 0.64, 0.15, 0.9) + g.step(g.op("ABSOLUTE", g.v - 0.40), 0.0, 0.16, 0.45, 0.0)
            g.finish(body + lip, cut, tone, gain=gain, hot=0.35, inside=0.0)
        else:
            g.finish(body, cut + g.step(g.v, 0.0, 0.5, 0.18, 0.0), g.step(fine, 0.40, 0.66, 0.0, 0.75), gain=gain, hot=0.1, inside=0.0)
        grid_mesh(f"s{i}", g, lambda u, v, y=y, r0=r0, r1=r1: ((r0 + (r1 - r0) * v) * math.cos(TAU * u), y, (r0 + (r1 - r0) * v) * math.sin(TAU * u)), 192, 24)


# ---------------------------------------------------------------- one shot

@sheet("dome", (13, 0.40, 1.14))
def _():
    for i, (s, cut, gain) in enumerate(((1.0, 0.0, 0.85), (0.86, 0.03, 1.05))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + g.v * 0.18, g.v * 0.6 - g.t * 0.35, i + 41.0, 2.6, 0.5)
        fade = g.key((0.0, 0.34), (0.20, 0.44), (0.55, 0.55), (1.0, 0.86))
        tone = g.step(fine * 0.6 + wide * 0.5, 0.38, 0.66, 0.05, 0.80) + g.rim ** 2.0 * 0.5 + g.key((0.0, 0.5), (0.25, 0.0))
        g.finish(body + g.rim * 0.10, fade + cut + g.step(g.v, 0.0, 0.06, 0.2, 0.0), tone, gain=gain, hot=0.55, inside=0.62)
        ob = grid_mesh(f"s{i}", g, lathe(lambda v, s=s: (0.5 * s * math.cos(v * math.pi / 2) ** 0.85, 0.5 * s * math.sin(v * math.pi / 2))))
        ob["grow"] = [(0.0, 0.50), (0.07, 0.72), (0.14, 0.86), (0.30, 0.95), (1.0, 1.04)]


@sheet("spin_slash", (24, 0.0, 1.12))
def _():
    for i, (z, r0, r1, late, gain) in enumerate(((0.0, 0.26, 0.52, 0.0, 1.0), (0.035, 0.31, 0.47, 0.035, 1.15), (-0.03, 0.22, 0.40, 0.06, 0.70))):
        g = Graph(f"m{i}")
        # u runs along the cut. The head races round it, the tail follows and tears.
        head = g.key((0.0, 0.42), (0.13, 0.86), (0.26, 1.02), (1.0, 1.08)) - late
        gone = g.key((0.0, -0.1), (0.20, 0.0), (0.45, 0.32), (1.0, 1.05))
        body, fine, wide = strands(g, g.u * 0.45 - g.t * 0.05, g.v * 0.9 + g.u * 0.12, i + 51.0, 1.3, 1.5)
        window = g.step(g.u, head - 0.03, head, 0.0, 0.7) + g.step(g.u, gone, gone + 0.35, 0.34, 0.0)
        ridge = g.step(g.v, 0.55, 0.92) * g.step(g.v, 0.94, 1.0, 1.0, 0.0)
        side = g.step(g.v, 0.0, 0.55, 0.30, 0.0) + g.step(g.v, 0.95, 1.0, 0.0, 0.3)
        tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.66, 0.02, 0.62) + ridge * g.key((0.0, 0.75), (0.3, 0.55), (0.7, 0.15))
        g.finish(body, g.key((0.0, 0.34), (0.35, 0.42), (1.0, 0.66)) + window + side, tone, gain=gain, hot=0.40, inside=0.0)
        a0 = math.radians(200)
        grid_mesh(f"s{i}", g, lambda u, v, z=z, r0=r0, r1=r1: ((r0 + (r1 - r0) * v) * math.cos(a0 + 6.0 * u), (r0 + (r1 - r0) * v) * math.sin(a0 + 6.0 * u), z + 0.05 * math.sin(6.0 * u) + 0.02 * v), 256, 20)


@sheet("crest", (10, 0.37, 0.96))
def _():
    """A wave that rises, curls over and breaks. The surface itself moves, see the pose function."""
    def wave(k, i):
        rise = min(1.0, 0.30 + 1.5 * k) * (1 - 0.70 * max(0.0, (k - 0.62) / 0.38) ** 1.4)
        roll = 1.5 + 2.9 * min(1.0, k * 1.35)
        n = 90
        ang = np.linspace(0, 1, n)
        turn = math.radians(12) + roll * ang ** 2.1
        step = (0.92 + 0.10 * i) * rise / n * (1 - 0.45 * ang)
        x = np.cumsum(-np.sin(turn - math.pi / 2 + math.pi / 2) * step * 1.05) + 0.24 * rise
        z = np.cumsum(np.cos(turn) * step * 1.35)
        return x - 0.10 + 0.16 * k, z
    for i in range(3):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u * 0.42, g.v * 0.55 - g.t * 0.9, i + 61.0, 2.6, 0.55)
        lip = g.step(g.v, 0.62, 0.98)
        fade = g.key((0.0, 0.36), (0.55, 0.40), (0.8, 0.52), (1.0, 0.82))
        tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.64, 0.03, 0.70) + lip * 0.42
        g.finish(body, fade + 0.05 * i + g.step(g.op("ABSOLUTE", g.u - 0.5), 0.34, 0.5, 0.0, 0.26) + lip * 0.07 + g.step(g.v, 0.0, 0.16, 0.24, 0.0), tone, gain=1.05 - 0.12 * i, hot=0.42, inside=0.35)
        ob = grid_mesh(f"s{i}", g, lambda u, v: (0, u, v), 40, 89)
        ob["wave"] = i
        WAVES[ob.name] = lambda k, i=i: wave(k, i)


WAVES, MOVES = {}, {}


@sheet("rift", (0, 0.0, 1.06))
def _():
    for i, (y, wide_, cut, gain) in enumerate(((0.05, 1.0, 0.0, 1.0), (0.0, 0.62, 0.0, 0.0))):
        g = Graph(f"m{i}")
        x, z = (g.u - 0.5) * 2.0, (g.v - 0.5) * 2.0
        torn = (g.noise(g.v * 0.5, g.t * 0.35, 1.8, 0.35, 5.0, 0.7, 71.0) - 0.5) * 0.30
        lens = g.key((0.0, 0.02), (0.10, 0.20), (0.20, 0.34), (0.72, 0.38), (0.90, 0.16), (1.0, 0.0)) * wide_ * (1.0 - z * z)
        d = lens - g.op("ABSOLUTE", x + torn * (1.0 - z * z) * 0.9)
        if i:
            g.surface(0.0, g.step(d, 0.0, 0.02))
        else:
            body, fine, w = strands(g, g.op("ARCTAN2", z * 0.45, x) / TAU + d * 0.10, d * 0.45 + g.t * 0.35, 72.0, 3.0, 0.34)
            near = g.step(d, -0.24, 0.02) * g.step(d, 0.05, 0.24, 1.0, 0.35)
            g.finish(body + near * 0.42, 0.80, g.step(d, -0.14, 0.02, 0.0, 1.0) * g.step(fine, 0.40, 0.62, 0.25, 1.1), gain=gain, hot=0.3, inside=0.0)
        grid_mesh(f"s{i}", g, lambda u, v, y=y: (u - 0.5, -y if y else 0.02, v - 0.5), 4, 4)


@sheet("implode", (0, 0.0, 1.06))
def _():
    for i in range(2):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + g.v * (0.10 + 0.12 * i), g.v * 0.25 + g.t * 0.55, i + 81.0, 4.2 + 2.0 * i, 0.32)
        outer = g.key((0.0, 1.0), (0.45, 0.80), (0.85, 0.22), (1.0, 0.06))
        ring = g.step(g.v, outer - 0.30, outer, 0.0, 0.42) + g.step(g.v, outer * 0.10, outer * 0.42, 0.20, 0.0)
        tone = g.step(g.v, 0.0, outer, 1.05, 0.15) * g.step(fine, 0.34, 0.6, 0.35, 1.0)
        g.finish(body, g.key((0.0, 0.62), (0.3, 0.55), (0.8, 0.46), (1.0, 0.6)) + ring, tone, gain=1.0, hot=0.3, inside=0.0)
        grid_mesh(f"s{i}", g, lambda u, v, i=i: (0.52 * v * math.cos(TAU * u), 0.05 * i, 0.52 * v * math.sin(TAU * u)), 192, 24)


def uneven(g, u, seed, low=0.45, turns=1.0):
    """Length per direction, 0..1, so that no two jets reach equally far."""
    n = g.noise(u * turns, 0.0, 2.6, 0.0, 2.0, 0.6, seed)
    return g.step(n, 0.36, 0.66, low, 1.0)


@sheet("burst", (0, 0.0, 1.06))
def _():
    for i, (near, size, turn, gain) in enumerate(((0.0, 1.0, 0.0, 0.85), (0.10, 0.80, 0.31, 1.0), (0.22, 0.52, 0.67, 1.15))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + turn + g.v * 0.03, g.v * 0.20 - g.t * 0.10, i + 91.0, 5.5 + 1.5 * i, 0.30, 2.0)
        reach = uneven(g, g.u + turn, i + 93.0, 0.52) * g.key((0.0, 0.80), (0.10, 1.08), (0.25, 1.22), (1.0, 1.34))
        hole = g.key((0.0, -0.4), (0.25, -0.3), (0.55, 0.12), (1.0, 0.95))
        cut = 0.455 + 0.02 * i + g.step(g.v, reach - 0.40, reach, 0.0, 0.36) + g.step(g.v, hole, hole + 0.40, 0.36, 0.0)
        tone = g.step(g.v, 0.0, reach, 1.0, 0.05) * 0.62 + g.step(fine * 0.6 + wide * 0.5, 0.40, 0.64, -0.10, 0.55)
        g.finish(body, cut, tone, gain=gain, hot=0.28, inside=0.0)
        grid_mesh(f"s{i}", g, lambda u, v, a=near, b=size: (0.52 * b * v * math.cos(TAU * u), -a * (0.4 + v), 0.52 * b * v * math.sin(TAU * u)), 224, 28)


@sheet("burst_ground", (7, 0.47, 1.06))
def _():
    """The curtain that a heavy impact throws up: an open cone at about sixty degrees, torn into streaks."""
    for i, (wide_, tall, gain) in enumerate(((1.0, 0.66, 0.75), (0.70, 0.86, 0.95), (0.36, 1.0, 1.15))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + g.v * 0.04, g.v * 0.22 - g.t * 0.16, i + 101.0, 3.4 - 0.5 * i, 0.32, 2.3)
        reach = uneven(g, g.u, i + 103.0, 0.42) * g.key((0.0, 0.66), (0.10, 0.88), (0.25, 0.98), (1.0, 1.03))
        foot = g.key((0.0, -0.5), (0.35, -0.3), (0.70, 0.22), (1.0, 0.95))
        cut = 0.46 + g.step(g.v, reach - 0.30, reach, 0.0, 0.40) + g.step(g.v, foot, foot + 0.35, 0.36, 0.0) + g.step(g.v, 0.0, 0.05, 0.12, 0.0)
        tone = g.step(g.v, 0.0, reach, 0.95, 0.02) * 0.60 + g.step(fine * 0.6 + wide * 0.5, 0.40, 0.64, -0.10, 0.55)
        g.finish(body, cut, tone, gain=gain, hot=0.30, inside=0.60)
        ob = grid_mesh(f"s{i}", g, lathe(lambda v, w=wide_, h=tall: (w * (0.10 + 0.40 * v ** 1.25), h * (v ** 0.80))), 160, 32)
        ob["grow"] = [(0.0, 0.80), (0.10, 0.94), (0.30, 1.0), (1.0, 1.05)]


def scatter(name, count, seed, launch, size, value, gravity, stretch=0.0, smooth=False):
    """Loose pieces on ballistic paths in one mesh: drops when smooth, lumps of stone otherwise. launch(rng) gives a start, a
    velocity and a delay."""
    rng = np.random.default_rng(seed)
    shape = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    tris = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    points, new = [tuple(p) for p in shape], []

    def middle(a, b):
        m = np.array(points[a]) + np.array(points[b])
        points.append(tuple(m / np.linalg.norm(m)))
        return len(points) - 1
    for a, b, c in tris:            # each side split once more and pushed out
        ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
        new += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    shape, tris = np.array(points), new
    m = len(shape)
    runs = [launch(rng) for _ in range(count)]
    home, speed, wait = (np.array([q[i] for q in runs], float) for i in range(3))
    big, form = rng.uniform(*size, count) * (rng.random(count) ** 1.5 * 1.2 + 0.4), shape[None] * (np.ones((count, m, 1)) if smooth else rng.uniform(0.62, 1.12, (count, m, 1)) * rng.uniform(0.6, 1.25, (count, 1, 3)))
    spin, first = rng.uniform(-9, 9, count), rng.uniform(0, TAU, count)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.zeros((count * m, 3)).tolist(), [], [tuple(m * i + j for j in t) for i in range(count) for t in tris])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for j, v in enumerate(value):
        g = Graph(f"{name}{j}")
        g.surface(v, 1.0)
        me.materials.append(g.mat)
    sides = len(tris)
    up = np.tile([shape[list(t)].mean(0) @ (0.35, -0.45, 0.82) for t in tris], count)      # lit from above, dark below
    pick = np.where(up > 0.30, 0, np.maximum(np.repeat(rng.integers(0, len(value), count), sides), 1))
    if not smooth:
        pick = np.where(up > 0.42, 0, np.where(up > -0.15, 1, 2))
    me.polygons.foreach_set("material_index", pick)

    def at(k):
        t = np.maximum(k - wait, 0)[:, None]
        pos = home + speed * t + np.array([0, 0, -gravity]) * t * t / 2
        now = speed + np.array([0, 0, -gravity]) * t
        keep = (t[:, 0] > 0) * (pos[:, 2] > 0.0) * np.clip((1.02 - k) * 4, 0, 1)
        a = first + spin * k
        c, s_ = np.cos(a), np.sin(a)
        q = form * (big * keep)[:, None, None]
        q = np.stack([q[..., 0] * c[:, None] - q[..., 2] * s_[:, None], q[..., 1], q[..., 0] * s_[:, None] + q[..., 2] * c[:, None]], -1)
        if stretch:
            d = now / (np.linalg.norm(now, axis=1)[:, None] + 1e-6)
            q = q + d[:, None] * (q @ d[:, :, None]) * stretch
        return q + pos[:, None]
    MOVES[name] = at


@sheet("crown", (16, 0.52, 1.74))
def _():
    """What water does when something falls into it: a wall that flares, grows fingers and lets go of drops."""
    rng = np.random.default_rng(5)
    n = 19
    tall = rng.uniform(0.62, 1.12, n)

    def wall(k, r0, high, flare):
        rise = 1 - (1 - min(1, 0.34 + k * 3.4)) ** 2
        fall = max(0.0, (k - 0.42) / 0.58) ** 1.6
        nu, nv = 228, 26
        u, v = np.meshgrid(np.arange(nu + 1) / nu, np.arange(nv + 1) / nv)
        x = (u * n + 0.30 * np.sin(TAU * u * 3 + r0 * 9)) % n
        near = np.abs(x - np.round(x)) * 2
        lobe = 0.5 + 0.5 * np.cos(math.pi * near)
        finger = 0.58 + 0.55 * tall[np.round(x).astype(int) % n] * lobe ** (1.3 + 1.6 * min(1, k * 2.5)) * min(1, 0.4 + 2.2 * k)
        h = high * rise * (1 - 0.80 * fall) * finger * v
        bead = 0.03 * lobe ** 3 * np.exp(-((v - 0.95) / 0.07) ** 2)
        rad = r0 * (0.62 + 0.38 * rise + 0.55 * k) + bead + flare * v ** 2.2 * (0.45 + 0.55 * rise + 0.5 * k) * (0.8 + 0.4 * finger)
        return np.stack([rad * np.cos(TAU * u), rad * np.sin(TAU * u), h], -1)
    for i, (r0, high, flare, gain) in enumerate(((0.235, 0.60, 0.20, 0.85), (0.130, 0.72, 0.10, 1.10))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u * 1.0 + 0.13 * i, g.v * 0.30 - g.t * 0.35, i + 141.0, 6.0, 0.34, 2.2)
        lip = g.step(g.v, 0.70, 1.0)
        cut = g.key((0.0, 0.36), (0.30, 0.42), (0.60, 0.50), (1.0, 0.80)) + g.step(g.v, 0.05, 0.60, g.key((0.0, -0.05), (0.5, 0.02), (1.0, 0.14)), 0.0) + g.step(g.v, 0.0, 0.10, 0.20, 0.0) + g.step(g.v, 0.70, 1.0, 0.0, g.key((0.0, 0.06), (0.25, 0.13), (1.0, 0.20)))
        tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.66, 0.0, 0.66) + lip * 0.55 + g.rim ** 2.0 * 0.25
        g.finish(body, cut, tone, gain=gain, hot=g.step(g.v, 0.06, 0.24, 0.0, 0.45), inside=0.45)
        ob = grid_mesh(f"s{i}", g, lambda u, v: (u, v, 0), 228, 26)
        MOVES[ob.name] = lambda k, a=(r0, high, flare): wall(k, *a)

    def drop(r):
        a, up = r.uniform(0, TAU), r.uniform(1.0, 2.5)
        o = r.uniform(0.35, 1.1)
        return (0.28 * math.cos(a), 0.28 * math.sin(a), 0.22), (o * math.cos(a) * 0.5, o * math.sin(a) * 0.5, up), r.uniform(0, 0.22)
    scatter("drops", 170, 9, drop, (0.006, 0.021), (1.0, 0.62, 0.30), 4.8, 1.1, True)


@sheet("ejecta", (6, 0.42, 1.16))
def _():
    """Ground thrown up by weight: a low, wide cone of clods with sheets of dirt hanging behind them."""
    for i, (low, high, wide_, gain) in enumerate(((0.30, 0.52, 1.0, 0.70), (0.24, 0.66, 0.80, 0.85), (0.16, 0.78, 0.56, 1.0), (0.05, 0.88, 0.30, 1.15))):
        g = Graph(f"m{i}")
        bend = g.noise(g.u, g.v * 0.4, 1.4, 0.3, 3.0, 0.6, i + 151.0) - 0.5
        clod = g.noise(g.u + bend * 0.05, g.v * 0.34 - g.t * 0.16, 6.0, 0.9, 6.0, 0.72, i + 153.0)
        sheets = g.noise(g.u + bend * 0.03, g.v * 0.10 - g.t * 0.05, 8.5, 0.12, 2.0, 0.5, i + 155.0)
        reach = uneven(g, g.u, i + 157.0, 0.45) * g.key((0.0, 0.62), (0.10, 0.88), (0.25, 1.0), (1.0, 1.06))
        foot = g.key((0.0, -0.5), (0.45, -0.3), (0.80, 0.25), (1.0, 0.95))
        cut = 0.455 + g.step(g.v, reach - 0.42, reach, 0.0, 0.30) + g.step(g.v, foot, foot + 0.35, 0.30, 0.0) + g.step(g.v, 0.0, 0.05, 0.12, 0.0)
        tone = g.step(clod, 0.42, 0.62, 0.0, 0.62) + g.step(g.v, 0.0, reach, 0.42, 0.0)
        g.finish(clod * 0.55 + sheets * 0.48, cut, tone, soft=0.02, gain=gain, hot=0.16, inside=0.55)
        ob = grid_mesh(f"s{i}", g, lathe(lambda v, l=low, h=high, w=wide_: (w * (0.10 + 0.40 * v ** 0.85), h * v ** (0.9 + l))), 200, 40)
        ob["grow"] = [(0.0, 0.74), (0.08, 0.90), (0.25, 1.0), (1.0, 1.10)]

    def stone(r):
        a, lift, v = r.uniform(0, TAU), r.uniform(0.62, 1.30), r.uniform(1.1, 2.5)
        return (0.10 * math.cos(a), 0.10 * math.sin(a), 0.03), (v * math.cos(a) * math.cos(lift) * 0.85, v * math.sin(a) * math.cos(lift) * 0.85, v * math.sin(lift) * 1.15), r.uniform(-0.10, 0.03)
    scatter("stones", 300, 13, stone, (0.006, 0.034), (0.50, 0.22, 0.07), 3.6)


@sheet("fire_bloom", (6, 0.50, 1.14))
def _():
    """A fireball the way it is drawn: a cap that rolls over itself on a neck of flame."""
    def ring(k, big, small, up, squash, i):
        rise = 1 - (1 - min(1, 0.30 + k * 1.9)) ** 2
        nu, nv = 200, 48
        u, v = np.meshgrid(np.arange(nu + 1) / nu, np.arange(nv + 1) / nv)
        q = np.random.default_rng(40 + i)
        lump = 1 + sum(amp * np.sin(TAU * (u * a + v * b + q.random()) + k * 4 * q.uniform(-1, 1)) for a, b, amp in ((3, 1, 0.12), (5, -1, 0.10), (8, 2, 0.08), (13, -2, 0.05), (21, 3, 0.03)))
        R, a = big * (0.50 + 0.50 * rise + 0.22 * k), small * (0.55 + 0.45 * rise + 0.35 * k) * lump
        z = 0.12 + up * rise + 0.10 * k
        return np.stack([(R + a * np.cos(TAU * v)) * np.cos(TAU * u), (R + a * np.cos(TAU * v)) * np.sin(TAU * u), z + a * squash * np.sin(TAU * v)], -1)
    for i, (big, small, up, squash, gain) in enumerate(((0.215, 0.215, 0.44, 0.95, 0.80), (0.225, 0.180, 0.44, 0.92, 0.95), (0.110, 0.165, 0.58, 1.05, 1.05))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + 0.2 * i + g.op("SINE", g.v * TAU) * 0.04, g.v - g.t * 0.85, i + 161.0, 5.6, 0.46, 2.4)
        belly = g.step(g.op("COSINE", (g.v - 0.70) * TAU), -0.6, 1.0, -0.05, 0.62)
        cut = g.key((0.0, 0.40), (0.25, 0.45), (0.55, 0.51), (1.0, 0.82)) + (0.075 if i == 0 else 0.0)
        tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.64, 0.0, 0.62) + belly * g.key((0.0, 1.1), (0.4, 0.8), (1.0, 0.2))
        g.finish(body + g.rim * 0.05, cut + 0.02 * i, tone, gain=gain, hot=0.40, inside=0.60)
        ob = grid_mesh(f"s{i}", g, lambda u, v: (u, v, 0), 200, 48)
        MOVES[ob.name] = lambda k, a=(big, small, up, squash, i): ring(k, *a)
    for i, (w, gain) in enumerate(((1.0, 0.85), (0.55, 1.15))):
        g = Graph(f"n{i}")
        body, fine, wide = strands(g, g.u + g.v * 0.12, g.v * 0.40 - g.t * 0.70, i + 171.0, 4.2, 0.38, 2.4)
        gone = g.key((0.0, -0.5), (0.35, -0.3), (0.75, 0.40), (1.0, 1.0))
        tone = g.step(g.v, 0.0, 1.0, 0.95, 0.15) * 0.6 + g.step(fine * 0.6 + wide * 0.5, 0.40, 0.64, -0.05, 0.55)
        g.finish(body, g.key((0.0, 0.36), (0.3, 0.44), (1.0, 0.70)) + g.step(g.v, gone, gone + 0.35, 0.36, 0.0) + g.step(g.v, 0.85, 1.0, 0.0, 0.2) + g.step(g.v, 0.0, 0.16, 0.30, 0.0), tone, gain=gain, hot=g.step(g.v, 0.06, 0.24, 0.0, 0.35), inside=0.55)
        ob = grid_mesh(f"k{i}", g, lathe(lambda v, w=w: (w * (0.30 * (1 - v) ** 2.4 + 0.085 + 0.10 * v ** 3), 0.62 * v)), 128, 32)
        ob["grow"] = [(0.0, 0.55), (0.10, 0.82), (0.30, 0.98), (1.0, 1.10)]


@sheet("cone", (0, 0.47, 1.06))
def _():
    for i, (wide_, gain) in enumerate(((1.0, 0.75), (0.62, 0.95), (0.28, 1.2))):
        g = Graph(f"m{i}")
        body, fine, wide = strands(g, g.u + g.v * 0.10, g.v * 0.24 - g.t * 0.30, i + 111.0, 2.8 - 0.6 * i, 0.30, 2.4)
        reach = uneven(g, g.u, i + 113.0, 0.50) * g.key((0.0, 0.70), (0.10, 0.92), (0.25, 1.0), (1.0, 1.04))
        foot = g.key((0.0, -0.5), (0.25, -0.3), (0.60, 0.22), (1.0, 0.95))
        cut = 0.46 + g.step(g.v, reach - 0.32, reach, 0.0, 0.40) + g.step(g.v, foot, foot + 0.35, 0.36, 0.0)
        tone = g.step(g.v, 0.0, reach, 1.0, 0.0) * 0.62 + g.step(fine * 0.6 + wide * 0.5, 0.40, 0.64, -0.10, 0.55)
        g.finish(body, cut, tone, gain=gain, hot=0.30, inside=0.60)
        grid_mesh(f"s{i}", g, lathe(lambda v, w=wide_: (w * (0.025 + 0.27 * v ** 1.1), 0.98 * v)), 128, 32)


@sheet("slash_tear", (0, 0.10, 1.12))
def _():
    """Crescent seen from the front, from left over the top to right. The body tears off its outer rim."""
    a0, span = math.radians(186), math.radians(-192)
    for i, (y, inner, outer, gain) in enumerate(((0.0, 0.20, 0.0, 0.95), (-0.03, 0.030, 0.003, 1.25), (0.03, 0.03, 0.10, 0.80))):
        g = Graph(f"m{i}")
        head = g.key((0.0, 0.66), (0.06, 0.88), (0.13, 1.0), (1.0, 1.2))
        gone = g.key((0.0, -0.4), (0.25, -0.3), (0.60, 0.25), (1.0, 1.1))
        drift = g.key((0.0, 0.0), (1.0, 0.55)) if i == 2 else g.t * 0.08
        body, fine, wide = strands(g, g.u * 0.34 + g.v * (0.10 if i == 2 else 0.02), g.v * 0.55 - drift + g.u * 0.06, i + 121.0, 1.7, 0.95, 2.4)
        window = g.step(g.u, head - 0.06, head, 0.0, 0.7) + g.step(g.u, gone, gone + 0.40, 0.36, 0.0)
        if i == 0:
            side = g.step(g.v, 0.0, 0.70, 0.13, -0.10)
            tone = g.step(fine * 0.6 + wide * 0.5, 0.40, 0.66, 0.0, 0.62) + g.step(g.v, 0.78, 1.0, 0.0, 0.45)
        elif i == 1:
            side = g.step(g.op("ABSOLUTE", g.v - 0.55), 0.1, 0.5, -0.13, 0.08)
            tone = g.key((0.0, 1.0), (0.4, 0.85), (1.0, 0.45)) + (fine - 0.5) * 0.4
        else:
            side = g.key((0.0, 0.22), (0.08, 0.02), (0.45, -0.02), (1.0, 0.18)) + g.step(g.v, 0.0, 1.0, -0.06, 0.12)
            tone = g.step(fine * 0.6 + wide * 0.5, 0.42, 0.66, 0.05, 0.70)
        g.finish(body, 0.44 + window + side, tone, gain=gain, hot=0.30, inside=0.0)

        def point(u, v, y=y, a=inner, b=outer):
            belly = math.sin(math.pi * min(1, max(0, u)) ** 0.85) ** 0.75
            rad = 0.44 - a * belly * (1 - v) + (b * (0.35 + 0.65 * belly) * v)
            t = a0 + span * u
            return rad * math.cos(t), y, rad * math.sin(t) - 0.06
        grid_mesh(f"s{i}", g, point, 224, 24)


def flames(licks, loop, seed):
    """Separate tongues with their own height and place. Each sways, narrows and tears toward its tip."""
    for i, (x, y, high, fat, lean) in enumerate(licks):
        g = Graph(f"m{i}")
        rise = g.t if loop else g.t * 1.15
        body, fine, wide = strands(g, g.u + g.v * 0.22 + 0.17 * i, g.v * 0.50 * high - rise, seed + i * 3.0, 1.15, 0.42, 2.8)
        life = 0.0 if loop else g.key((0.0, 0.10), (0.10, 0.0), (0.45, 0.04), (0.8, 0.24), (1.0, 0.50))
        top = 1.0 if loop else g.key((0.0, 0.70), (0.12, 0.95), (0.25, 1.05), (1.0, 1.1))
        cut = 0.34 + g.step(g.v, 0.05, top, 0.0, 0.27) + g.step(g.v, top - 0.12, top, 0.0, 0.3) + life + g.step(g.v, 0.0, 0.11, 0.26, 0.0)
        tone = g.step(g.v, 0.0, 1.0, 0.72, 0.0) + g.step(fine * 0.6 + wide * 0.5, 0.38, 0.62, -0.12, 0.55) + g.rim * 0.10
        g.finish(body, cut, tone, gain=1.0, hot=g.step(g.v, 0.05, 0.24, 0.0, 0.42), width=0.06, inside=0.55)      # feet do not glow, or they draw a line on the floor
        ob = grid_mesh(f"s{i}", g, lambda u, v: (0, 0, v), 48, 40)

        def move(k, x=x, y=y, high=high, fat=fat, lean=lean, i=i):
            u, v = np.meshgrid(np.linspace(0, 1, 49), np.linspace(0, 1, 41))
            r_ = fat * (0.55 + 0.75 * np.sin(math.pi * np.clip(v * 1.15 + 0.12, 0, 1))) * (1 - v) ** 0.62
            phase = TAU * k if loop else 4.2 * k
            sway = (0.075 * np.sin(v * 5.5 - phase + i * 1.9) + 0.03 * np.sin(v * 11 - 2 * phase + i)) * v ** 1.2 * (0.6 + high * 0.5)
            grow = 1.0 if loop else curve([(0.0, 0.72), (0.10, 0.92), (0.25, 1.0), (1.0, 1.06)], k)
            return np.stack([x + r_ * np.cos(TAU * u) + sway + lean * v ** 1.6, y + r_ * np.sin(TAU * u), v * high * grow], -1)
        MOVES[ob.name] = move


@sheet("tongue_a", (4, 0.48, 1.06))
def _():
    flames(((0.02, 0.0, 1.0, 0.105, 0.02), (-0.16, 0.05, 0.62, 0.080, -0.05), (0.17, 0.04, 0.70, 0.078, 0.06), (-0.28, -0.05, 0.36, 0.060, -0.07), (0.29, -0.05, 0.42, 0.058, 0.07), (0.08, -0.10, 0.44, 0.070, 0.02), (-0.07, -0.11, 0.34, 0.065, -0.03)), False, 131.0)


@sheet("tongue_b", (4, 0.48, 1.06))
def _():
    flames(((-0.08, 0.0, 0.94, 0.095, 0.20), (0.12, 0.05, 0.74, 0.085, 0.16), (-0.24, 0.02, 0.50, 0.070, 0.08), (0.27, -0.04, 0.48, 0.062, 0.12), (0.02, -0.10, 0.40, 0.070, 0.10)), False, 161.0)


@sheet("fire_loop", (4, 0.48, 1.06), loop=True)
def _():
    flames(((0.0, 0.0, 0.92, 0.110, 0.0), (-0.18, 0.05, 0.66, 0.088, -0.03), (0.18, 0.05, 0.72, 0.085, 0.04), (-0.31, -0.03, 0.40, 0.066, -0.04), (0.32, -0.03, 0.44, 0.064, 0.05), (0.09, -0.10, 0.46, 0.075, 0.02), (-0.09, -0.11, 0.38, 0.072, -0.02)), True, 181.0)


# ---------------------------------------------------------------- baking

def curve(points, k):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if k <= x1:
            return y0 + (y1 - y0) * (k - x0) / (x1 - x0)
    return points[-1][1]


def pose(k):
    for ob in bpy.data.objects:
        if "grow" in ob:
            ob.scale = [curve([tuple(p) for p in ob["grow"]], k)] * 3
        if ob.name in WAVES:
            x, z = WAVES[ob.name](k)
            nu, nv = 40, 89
            u = np.linspace(-0.5, 0.5, nu + 1)
            ragged = 1 + 0.10 * np.sin(u * 19 + ob["wave"] * 2) * np.linspace(0, 1, nv + 1)[:, None] ** 2
            co = np.stack([-x[:, None] * ragged - u[None] * 0.22 - 0.05 * ob["wave"], np.broadcast_to(u[None] * 0.9, (nv + 1, nu + 1)), z[:, None] * ragged], -1)
            ob.data.vertices.foreach_set("co", co.ravel())
            ob.data.update()
        if ob.name in MOVES:
            ob.data.vertices.foreach_set("co", MOVES[ob.name](k).reshape(-1, 3).ravel())
            ob.data.update()


def bake(name, out, threads, part=""):
    """A one-shot runs for HERO + FRAMES frames. The hit sheet holds the first four, the normal sheet the rest."""
    hit = part != ""
    fn, (tilt, height, width), loop = SHEETS[name]
    GRID, CELL, OVER, FRAMES = (2, 512, 1, HERO) if hit else (4, 256, 2, 16)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    WAVES.clear()
    MOVES.clear()
    scene = bpy.context.scene
    fn()
    cam = bpy.data.cameras.new("Cam")
    cam.type, cam.ortho_scale = "ORTHO", width
    ob = bpy.data.objects.new("Cam", cam)
    a = math.radians(tilt)
    ob.location = (0, -5 * math.cos(a), height + 5 * math.sin(a))
    ob.rotation_euler = (math.pi / 2 - a, 0, 0)
    scene.collection.objects.link(ob)
    scene.camera = ob
    r, c = scene.render, scene.cycles
    r.engine, r.film_transparent, r.use_persistent_data = "CYCLES", True, True
    r.threads_mode, r.threads = "FIXED", threads
    r.resolution_x = r.resolution_y = CELL * OVER
    r.image_settings.file_format, r.image_settings.color_mode = "OPEN_EXR", "RGBA"
    scene.view_settings.view_transform = "Raw"
    c.pixel_filter_type = "GAUSSIAN"
    c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces, c.use_adaptive_sampling = 24 if hit else 8, False, 0, 24, False
    clocks = [m.node_tree.nodes["T"].outputs[0] for m in bpy.data.materials if "T" in m.node_tree.nodes]
    sheet_ = np.zeros((CELL * GRID, CELL * GRID, 2), np.float32)
    edge = np.clip(np.minimum(np.arange(CELL), np.arange(CELL)[::-1]) / 8 - 0.15, 0, 1)
    tmp = os.path.join(tempfile.gettempdir(), f"vfx_{name}_{os.getpid()}.exr")
    t0 = time.time()
    for f in range(FRAMES):
        at = MID[f] if part == "_mid" else f if hit else END[f] if name in LONG else f + HERO
        k = f / 16 if loop else at / (HERO + 15)
        for clock in clocks:
            clock.default_value = k
        pose(k)
        r.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        px = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        px = px.reshape(CELL * OVER, CELL * OVER, 4)[::-1].reshape(CELL, OVER, CELL, OVER, 4).mean((1, 3))
        al = np.clip(px[..., 3], 0, 1)
        y, x = divmod(f, GRID)
        sheet_[y * CELL:(y + 1) * CELL, x * CELL:(x + 1) * CELL] = np.stack([np.where(al > 0.004, np.clip(px[..., 1] / np.maximum(al, 0.004), 0, 4), 0), al * np.minimum.outer(edge, edge)], -1)
    os.remove(tmp)
    # Spread the values the way a painter would: some nearly black, most in the middle, few at the top. Black stays black.
    v, al = sheet_[..., 0], sheet_[..., 1]
    lit = (al > 0.3) & (v > 0.004)
    marks = np.percentile(v[lit], [0, 6, 25, 55, 82, 96, 100])
    v[:] = np.where(v > 0.004, np.interp(v, np.maximum.accumulate(marks + np.arange(7) * 1e-5), [0.02, 0.05, 0.16, 0.36, 0.63, 0.91, 1.0]), 0)
    np.save(os.path.join(out, name + part + ".npy"), sheet_)
    a = sheet_[..., 1].reshape(GRID, CELL, GRID, CELL).mean((1, 3)).ravel()
    print(f"BAKED {name}{part} {time.time() - t0:.1f}s cover {a[::3].round(2).tolist()} value {np.percentile(sheet_[..., 0][sheet_[..., 1] > 0.3], [5, 50, 95]).round(2).tolist()}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("names")
    ap.add_argument("--threads", type=int, default=2)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out = os.path.abspath(args.out)
    for n in list(SHEETS) if args.names == "all" else args.names.split(","):
        for part in ("",) if SHEETS[n][2] else ("_hit", "_mid", "") if n in LONG else ("_hit", ""):
            bake(n, args.out, args.threads, part)
