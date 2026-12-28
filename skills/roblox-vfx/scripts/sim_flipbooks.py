#!/usr/bin/env python3
"""Simulate animated masters and pack them as flipbooks.

    python3 sim_flipbooks.py OUT_DIR [--only burst,tongue_a] [--jobs 4]

Still cards look flat because nothing inside them moves. These sheets are drawn by fibres: every fibre carries hundreds
of particles that share a direction, a speed and a tone, then brake, drift through curl noise and tear apart. Pale fibres
lie next to nearly black ones, which gives depth inside one card. Fire and smoke with volume come from a 3D gas
simulation instead, see bake_volumes.py. All masters store value and alpha only, so any element can wear them.
"""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from brush import Canvas, jag, noise2, smooth

TAU = math.tau
SHEETS = {}
R = 512         # simulation canvas; cells are averaged down from it


def sheet(name, use, grid=4, loop=False):
    def wrap(fn):
        SHEETS[name] = (fn, use, grid, loop)
        return fn
    return wrap


def blur(f, r, seen={}):
    """Gaussian blur of a square field through its spectrum."""
    n = f.shape[0]
    if (n, r) not in seen:
        k, m = np.fft.fftfreq(n), np.fft.rfftfreq(n)
        seen[n, r] = np.exp(-2 * (math.pi * r) ** 2 * (k[:, None] ** 2 + m[None] ** 2)).astype(np.float32)
    return np.maximum(np.fft.irfft2(np.fft.rfft2(f) * seen[n, r], s=f.shape), 0)


class Curl:
    """Divergence-free drift from a noise potential. It bends fibres without inflating them."""

    def __init__(self, rng, cells=5, n=256):
        p = noise2(rng, n, n, cells, 3)
        self.n = n
        self.u = np.gradient(p, axis=0) * n / cells
        self.v = -np.gradient(p, axis=1) * n / cells

    def at(self, x, y, shift=0.0):
        i = ((x * 0.5 + 0.5 + shift) * self.n).astype(int) % self.n
        j = ((y * 0.5 + 0.5 + shift * 0.6) * self.n).astype(int) % self.n
        return self.u[j, i], self.v[j, i]


class Fibres:
    """Particles grouped into fibres. Canvas units run -1..1, y up, time in seconds."""

    def __init__(self, seed, per=260):
        self.rng = np.random.default_rng(seed)
        self.per = per
        self.curl, self.fine = Curl(self.rng, 4), Curl(self.rng, 13)
        self.parts = []
        self.grain = noise2(self.rng, R, R, 60, 2)
        self.patch = noise2(self.rng, R, R, 14, 3)

    def add(self, x, y, vx, vy, tone, birth=0.0, spread=0.10, life=0.5, thick=0.006, trail=0.55, stretch=0.0):
        """One entry per fibre. `trail` is how much slower its last particle leaves than its first."""
        r, m, k = self.rng, len(x), self.per
        s = r.random((m, k)) ** 0.8
        speed = 1 - trail * s
        a = r.normal(0, spread, (m, k)) * 0.12
        c, d = np.cos(a), np.sin(a)
        rep = lambda q: np.repeat(np.broadcast_to(np.asarray(q, float), m)[:, None], k, 1)
        X, Y, VX, VY = rep(x), rep(y), rep(vx), rep(vy)
        L = np.hypot(VX, VY) + 1e-6
        off = r.normal(0, 1, (m, k)) * rep(thick)
        self.parts.append(dict(x=(X - VY / L * off).ravel(), y=(Y + VX / L * off).ravel(), vx=((VX * c - VY * d) * speed).ravel(), vy=((VX * d + VY * c) * speed).ravel(),
                               front=rep(r.random(m)).ravel(), tone=(rep(tone) + r.normal(0, 0.07, (m, k)) - 0.16 * s).ravel(), birth=(rep(birth) + s * stretch).ravel(),
                               life=(rep(life) * r.uniform(0.45, 1.15, (m, k)) * (1.08 - 0.35 * s)).ravel()))

    def start(self):
        self.p = {k: np.concatenate([q[k] for q in self.parts]) for k in self.parts[0]}
        self.age = -self.p["birth"].copy()

    def move(self, dt, drag=3.0, gravity=0.0, drift=0.25, ripple=0.10, floor=None, t=0.0):
        p, on = self.p, self.age >= 0
        k = math.exp(-drag * dt)
        u, v = self.curl.at(p["x"], p["y"], t * 0.05)
        a, b = self.fine.at(p["x"], p["y"], t * 0.09)
        grow = np.clip(self.age * 5, 0, 1) * on
        p["x"] = p["x"] + dt * (p["vx"] * on + (u * drift + a * ripple) * grow)
        p["y"] = p["y"] + dt * (p["vy"] * on + (v * drift + b * ripple) * grow)
        p["vx"], p["vy"] = np.where(on, p["vx"] * k, p["vx"]), np.where(on, p["vy"] * k + gravity * dt, p["vy"])
        if floor is not None:
            p["y"] = np.maximum(p["y"], floor)
        self.age = self.age + dt

    def draw(self, shutter=0.016, body=1.05, erode=0.0, tear=0.80, pale=0.30, gain=1.0):
        """Splat short motion streaks, then cut the edge with grain so gaps open while the gas thins."""
        p = self.p
        left = 1 - self.age / p["life"]
        on = (self.age >= 0) & (left > 0)
        x, y, vx, vy, tone, w = p["x"][on], p["y"][on], p["vx"][on], p["vy"][on], p["tone"][on], np.minimum(1, left[on] * 2.2)
        # A soft depth sort: fibres in front outweigh those behind, so a dark one can cross a pale one.
        near = w * np.exp(7.0 * p["front"][on]) if "front" in p else w
        D, V, F = np.zeros(R * R), np.zeros(R * R), np.zeros(R * R)
        steps = 5
        for i in range(steps):
            s = -shutter * i / steps
            px, py = ((x + vx * s) * 0.5 + 0.5) * R, ((y + vy * s) * 0.5 + 0.5) * R
            ix, iy = px.astype(int), py.astype(int)
            ok = (ix >= 0) & (ix < R) & (iy >= 0) & (iy < R)
            q = iy[ok] * R + ix[ok]
            D += np.bincount(q, w[ok], R * R)
            V += np.bincount(q, (near * tone)[ok], R * R)
            F += np.bincount(q, near[ok], R * R)
        D, V, F = D.reshape(R, R), V.reshape(R, R), F.reshape(R, R)
        mix = lambda f: blur(f, 0.8) * 0.70 + blur(f, 2.2) * 0.8
        d = mix(D) / steps * gain
        v = mix(V) / np.maximum(mix(F), 1e-6)
        thick = 1 - np.exp(-d * body)
        cut = tear * (0.22 * self.grain + 0.60 * self.patch) + erode
        a = smooth(cut * 0.55, cut * 0.55 + 0.20, thick)
        glow = 1 - np.exp(-blur(D, 7) / steps * 0.42)
        val = v + pale * glow * (0.35 + 0.65 * v) + 0.16 * (self.patch - 0.5)
        val = val * 0.7 + 0.3 * np.round(val * 8) / 8
        return np.clip(val, 0, 1), a


def pack(frames, grid):
    """Average down in premultiplied space, clear a border so cells never bleed, lay frames left to right, top first."""
    cell = 1024 // grid
    out = np.zeros((grid * cell, grid * cell, 2))
    ramp = np.clip(np.minimum(np.arange(cell), np.arange(cell)[::-1]) / (cell / 24) - 0.15, 0, 1)
    edge = np.minimum.outer(ramp, ramp)
    size = lambda f: np.asarray(Image.fromarray(f[::-1].astype(np.float32)).resize((cell, cell), Image.BOX), float)
    for i, (v, a) in enumerate(frames):
        al, pre = np.clip(size(a), 0, 1), np.clip(size(v * a), 0, 1)
        y, x = divmod(i, grid)
        out[y * cell:(y + 1) * cell, x * cell:(x + 1) * cell] = np.stack([np.where(al > 0.01, pre / np.maximum(al, 0.01), 0), al * edge], -1)
    v, a = out[..., 0], out[..., 1]
    v = np.where(a > 0.03, v, v[a > 0.03].mean() if (a > 0.03).any() else 0)
    q = lambda f, k: np.round(np.round(np.clip(f, 0, 1) * k) / k * 255).astype(np.uint8)
    return Image.merge("LA", [Image.fromarray(q(v, 48)), Image.fromarray(np.where(a < 0.025, 0, q(a, 40)).astype(np.uint8))])


def film(g, frames, fade, dt=1 / 30, sub=3, look=None, lead=0.03, **motion):
    """`lead` skips the birth of the shape, because a hit is already large on its first frame."""
    g.start()
    for _ in range(3):
        g.move(lead / 3, **motion)
    out = []
    for f in range(frames):
        for s in range(sub):
            g.move(dt / sub, t=(f + s / sub) * dt, **motion)
        k = f / (frames - 1)
        out.append(g.draw(erode=np.interp(k, *zip(*fade)), **(look or {})))
    return out


def jets(rng, n, lo, hi, tight=0.10, bunch=20):
    """Fibre angles bundled into uneven jets, with a strength per fibre."""
    m = max(5, n // bunch)
    c = np.sort(rng.uniform(lo, hi, m))
    s = rng.choice([0.42, 0.62, 0.85, 1.0], m, p=[0.34, 0.30, 0.20, 0.16]) * rng.uniform(0.85, 1.05, m)
    i = rng.integers(0, m, n)
    off = rng.normal(0, 1, n)
    return c[i] + off * tight, s[i] * rng.uniform(0.72, 1.05, n) * np.exp(-(off / 1.7) ** 2)


def tones(rng, n, dark=0.34):
    """Most fibres are bright, about a third are deep or nearly black. That contrast is the depth."""
    return np.where(rng.random(n) < dark, rng.uniform(0.0, 0.26, n), rng.uniform(0.50, 1.0, n) ** 0.85)


# ---------------------------------------------------------------- one shot, 16 frames at 30 fps

@sheet("burst", "billboard, torn jets thrown in every direction")
def _(frames):
    g = Fibres(11)
    n = 700
    a, s = jets(g.rng, n, -math.pi, math.pi, 0.055, 17)
    v = 13.6 * s
    g.add(0.03 * np.cos(a), 0.03 * np.sin(a), v * np.cos(a), v * np.sin(a), tones(g.rng, n, 0.54), g.rng.uniform(0, 0.02, n), 0.22, g.rng.uniform(0.42, 0.86, n), 0.009, 0.95)
    return film(g, frames, [(0, 0.0), (0.4, 0.05), (1, 0.72)], drag=10.0, drift=0.38, ripple=0.17)


@sheet("burst_ground", "upright card, blast climbing from the floor")
def _(frames):
    g = Fibres(23)
    n = 760
    a, s = jets(g.rng, n, 0.06, math.pi - 0.06, 0.05, 19)
    v = 19.5 * s * (0.50 + 0.50 * np.sin(a))
    g.add(g.rng.normal(0, 0.10, n), -0.90, v * np.cos(a) * 0.62, v * np.sin(a), tones(g.rng, n, 0.54), g.rng.uniform(0, 0.04, n), 0.20, g.rng.uniform(0.42, 0.85, n), 0.010, 0.95)
    return film(g, frames, [(0, 0.0), (0.4, 0.05), (1, 0.72)], drag=9.4, gravity=-0.6, drift=0.34, ripple=0.17, floor=-0.93)


def tongue(seed, lean, width, n):
    """Tall flare. Fibres leave a wide root and rise to several pointed crowns, then the root lets go and the top tears."""
    def run(frames):
        g = Fibres(seed, 300)
        r = g.rng
        # Each crown is its own flame: a narrow root, a lean, and a tip that curls away from its neighbours.
        k = 6
        cx = np.linspace(-0.82, 0.82, k) + r.uniform(-0.10, 0.10, k)
        high = (0.34 + 0.70 * np.exp(-(cx / 0.50) ** 2)) * r.uniform(0.62, 1.08, k)
        high[k // 2] = max(high[k // 2], 0.98)
        tilt = cx * 0.55 + r.uniform(-0.45, 0.45, k) + lean
        i = r.choice(k, n, p=(high ** 1.4) / (high ** 1.4).sum())
        off = r.normal(0, 1, n)
        x = (cx[i] + off * 0.175 * (0.50 + 0.50 * high[i])) * width
        tall = high[i] * np.exp(-np.abs(off / 1.05) ** 1.3) * r.uniform(0.66, 1.04, n)
        v = 12.6 * tall
        g.add(x, -0.92, v * (tilt[i] * 0.26 - off * 0.055), v, tones(r, n, 0.50), r.uniform(0, 0.05, n) + 0.02 * r.random(k)[i], 0.14, r.uniform(0.34, 0.74, n), 0.008, 0.96, stretch=0.12)
        out = film(g, frames, [(0, 0.0), (0.4, 0.05), (0.75, 0.42), (1, 1.05)], drag=6.2, gravity=1.0, drift=0.70, ripple=0.30, look=dict(shutter=0.024, tear=0.80))
        # Ragged feet. A straight lower edge gives the card away.
        y = np.linspace(-1, 1, R)[:, None]
        feet = smooth(0.0, 0.14, y + 0.93 - 0.26 * g.patch)
        return [(v, a * feet) for v, a in out]
    return run


sheet("tongue_a", "upright card, tall flare for walls, columns and auras")(tongue(5, 0.0, 0.46, 720))
sheet("tongue_b", "upright card, second flare that leans, mix it with the first")(tongue(18, 0.42, 0.44, 700))


@sheet("splash", "upright card, liquid or frost thrown up in sheets with droplets")
def _(frames):
    g = Fibres(41, 230)
    n = 520
    a, s = jets(g.rng, n, 0.16, math.pi - 0.16, 0.035, 14)
    v = 13.0 * s * (0.55 + 0.45 * np.sin(a))
    g.add(g.rng.normal(0, 0.09, n), -0.90, v * np.cos(a) * 0.80, v * np.sin(a), tones(g.rng, n, 0.48), g.rng.uniform(0, 0.04, n), 0.10, g.rng.uniform(0.34, 0.62, n), 0.013, 0.85)
    m = 420
    a = g.rng.uniform(0.18, math.pi - 0.18, m)
    v = g.rng.uniform(3.0, 10.5, m)
    keep, g.per = g.per, 46
    g.add(g.rng.normal(0, 0.10, m), -0.88, v * np.cos(a) * 0.85, v * np.sin(a), g.rng.uniform(0.55, 1.0, m), g.rng.uniform(0, 0.06, m), 0.02, g.rng.uniform(0.35, 0.70, m), 0.0045, 0.035)
    g.per = keep
    return film(g, frames, [(0, 0.0), (0.4, 0.06), (1, 0.8)], drag=5.4, gravity=-6.5, drift=0.14, ripple=0.10, floor=-0.93, look=dict(tear=0.75, shutter=0.012))


@sheet("dust_ring", "ground card, pressure wave rolling outward")
def _(frames):
    g = Fibres(31)
    n = 760
    a = g.rng.uniform(-math.pi, math.pi, n)
    lump = 0.72 + 0.28 * np.interp(a, np.linspace(-math.pi, math.pi, 60), g.rng.random(60))
    v = 7.2 * lump * g.rng.uniform(0.72, 1.08, n)
    g.add(0.20 * np.cos(a), 0.20 * np.sin(a), v * np.cos(a + 0.15), v * np.sin(a + 0.15), tones(g.rng, n, 0.42) * 0.9, g.rng.uniform(0, 0.03, n), 0.5, g.rng.uniform(0.36, 0.86, n), 0.02, 0.50)
    return film(g, frames, [(0, 0.0), (0.4, 0.08), (1, 0.62)], drag=7.0, drift=0.45, ripple=0.26, look=dict(tear=0.8))


@sheet("slash_tear", "facing card, crescent cut whose outer edge tears into the air")
def _(frames):
    g = Fibres(53, 240)
    n = 780
    k = g.rng.random(n)                                   # 0 at the tail of the cut, 1 at its tip
    a = math.pi * (1.02 - 1.04 * k)
    belly = np.sin(math.pi * np.clip(k, 0, 1) ** 0.85) ** 0.8
    r = 0.74 - g.rng.random(n) ** 1.6 * 0.26 * belly
    edge = 1 - (0.74 - r) / 0.27                          # 1 on the outer edge
    ang = a - math.pi / 2
    x, y = r * np.cos(a), -0.30 + r * np.sin(a)
    v = (0.6 + 2.6 * edge ** 2 * g.rng.uniform(0.3, 1.2, n)) * (0.35 + 0.65 * belly)
    out = 0.65 * edge
    g.add(x, y, v * (np.cos(ang) + np.cos(a) * out), v * (np.sin(ang) + np.sin(a) * out), np.where(edge > 0.86, g.rng.uniform(0.62, 0.95, n), tones(g.rng, n, 0.62) * (0.45 + 0.45 * edge)), k * 0.045, 0.10,
          g.rng.uniform(0.28, 0.66, n) * (0.7 + 0.5 * edge), 0.010, 0.80)
    # A clean pale blade line under the tearing fibres, so the first frames read as a cut.
    m = 300
    k = np.linspace(0.02, 0.98, m)
    a = math.pi * (1.02 - 1.04 * k)
    g.add(0.735 * np.cos(a), -0.30 + 0.735 * np.sin(a), 0.5 * np.cos(a - math.pi / 2), 0.5 * np.sin(a - math.pi / 2), 0.98, k * 0.045, 0.05, 0.22 + 0.10 * np.sin(math.pi * k), 0.010 * np.sin(math.pi * k) + 0.002, 0.6)
    return film(g, frames, [(0, 0.0), (0.4, 0.05), (1, 0.66)], lead=0.012, drag=4.2, drift=0.22, ripple=0.13, look=dict(shutter=0.03, tear=0.85))


@sheet("cone", "velocity card, blast or gust pushed one way")
def _(frames):
    g = Fibres(67)
    n = 600
    a, s = jets(g.rng, n, math.pi / 2 - 0.46, math.pi / 2 + 0.46, 0.03, 16)
    v = 21.0 * s
    g.add(g.rng.normal(0, 0.035, n), -0.90, v * np.cos(a), v * np.sin(a), tones(g.rng, n), g.rng.uniform(0, 0.06, n), 0.22, g.rng.uniform(0.32, 0.70, n), 0.010, 0.94)
    return film(g, frames, [(0, 0.0), (0.4, 0.05), (1, 0.70)], drag=9.0, drift=0.30, ripple=0.18, look=dict(shutter=0.022))


@sheet("arcs", "billboard, electricity that jumps to a new path on every second frame")
def _(frames):
    out = []
    for f in range(frames):
        c = Canvas(256, 256, seed=900 + f // 2, ss=2)
        k = 1 - f / frames
        for i in range(4 + int(7 * k)):
            a0, r0 = c.rng.uniform(0, TAU), c.rng.uniform(0.0, 0.45)
            a1, r1 = a0 + c.rng.uniform(-1.5, 1.5), c.rng.uniform(0.55, 0.93)
            p = jag(c.rng, (r0 * math.cos(a0), r0 * math.sin(a0)), (r1 * math.cos(a1), r1 * math.sin(a1)), 0.27, 5)
            w = c.rng.uniform(0.025, 0.075) * (0.45 + 0.55 * k)
            c.stroke(p, w, (0.45, 1), (0.06, 0.6), dry=0.05, edge=0.25)
            for j in range(2):
                q = p[int(len(p) * c.rng.uniform(0.2, 0.8))]
                b = a1 + c.rng.uniform(-1.3, 1.3)
                c.stroke(jag(c.rng, q, q + 0.34 * np.array([math.cos(b), math.sin(b)]), 0.3, 4), w * 0.4, (0.35, 0.95), (0.06, 0.7), dry=0.05, edge=0.25)
        out.append((c.v[::-1], c.a[::-1] * (1 if f % 2 == 0 else 0.75)))
    return out


# ---------------------------------------------------------------- loops, 64 frames

@sheet("fire_loop", "upright card, burning ground or body, loops without a seam", grid=8, loop=True)
def _(frames):
    """Every particle lives on a clock that wraps at the end of the sheet, so frame 64 is frame 0."""
    g = Fibres(83, 1)
    r, m, T = g.rng, 90000, frames / 30
    root = np.sort(r.uniform(-0.46, 0.46, 11))
    i = r.integers(0, 11, m)
    tall = (r.uniform(0.45, 1.0, 11) * (1 - 0.9 * np.abs(root)))[i]
    x0, born, life = root[i] + r.normal(0, 0.05, m), r.uniform(0, T, m), r.uniform(0.35, 0.80, m)
    tone, sway, ph = tones(r, m, 0.25), r.uniform(0.02, 0.10, m), r.uniform(0, 0.8, m)
    depth = r.random(m)
    out = []
    for f in range(frames):
        t = f / 30
        age = (t - born) % T
        k = age / life
        on = k < 1
        flick = 0.72 + 0.28 * np.sin(TAU * (3 * born / T) + i * 2.1)
        h = 1.95 * tall * flick * (1 - (1 - np.clip(k, 0, 1)) ** 1.7)
        w = 1 - 0.80 * np.clip(k, 0, 1) ** 0.8
        cx = root[i] + 0.10 * np.sin(TAU * (2 * t / T) + h * 3.2 + i * 1.7) * h + 0.05 * np.sin(TAU * (5 * t / T) - h * 6.5 + i)
        g.p = dict(x=(cx + (x0 - root[i]) * w * 1.5), y=-0.92 + h, vx=np.zeros(m), vy=1.8 * tall, tone=np.clip(tone + 0.14 - 0.46 * k, 0, 1), life=life, front=depth)
        g.age = np.where(on, age, life + 1)
        v, a = g.draw(shutter=0.045, body=1.0, erode=0.04, tear=0.62, pale=0.22)
        y = np.linspace(-1, 1, R)[:, None]
        out.append((v, a * smooth(0.0, 0.16, y + 0.93 - 0.30 * g.patch)))
    return out


def make(job):
    name, folder = job
    fn, _, grid, _ = SHEETS[name]
    im = pack(fn(grid * grid), grid)
    im.save(Path(folder) / (name + ".png"), optimize=True)
    c = 1024 // grid
    a = np.asarray(im.getchannel(1), float).reshape(grid, c, grid, c).mean((1, 3)) / 255
    return name, [round(float(v), 2) for v in a.ravel()[:: max(1, grid * grid // 8)]]


# Rendered by bake_volumes.py, packed here with --volume.
VOLUMES = {"fireball": "billboard, fire that rolls up into lit smoke and dissolves", "ground_smoke": "billboard, dust and smoke pushed out along the floor"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--volume", type=Path, help="pack one .npy sheet from bake_volumes.py instead")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    index = {n: {"use": s[1], "grid": s[2], "frames": s[2] ** 2, "loop": s[3]} for n, s in SHEETS.items()}
    index.update({n: {"use": u, "grid": 8, "frames": 64, "loop": False} for n, u in VOLUMES.items()})
    (a.out / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    if a.volume:
        v, al = np.moveaxis(np.load(a.volume), -1, 0)
        # The gas is still there when the bake ends, so thin parts dissolve first over the last part of the sheet.
        age = np.kron(np.arange(64).reshape(8, 8) / 63, np.ones((128, 128)))
        gone = smooth(0.50, 1.0, age)
        al = np.clip((al - gone) / (1 - 0.5 * gone), 0, 1)
        # Open up the smoke half of the scale, so lit and shaded folds stay apart after tinting.
        smoke = np.clip((v - 0.16) / 0.30, 0, 1)
        v = np.where(v < 0.50, 0.04 + 0.50 * smoke * smoke * (3 - 2 * smoke), v)
        v = np.where(al > 0.03, v, v[al > 0.03].mean())
        q = lambda f, k: np.round(np.round(np.clip(f, 0, 1) * k) / k * 255).astype(np.uint8)
        Image.merge("LA", [Image.fromarray(q(v, 48)), Image.fromarray(np.where(al < 0.025, 0, q(al, 40)).astype(np.uint8))]).save(a.out / (a.volume.stem + ".png"), optimize=True)
        print("packed", a.volume.stem)
        return
    names = a.only.split(",") if a.only else list(SHEETS)
    unknown = [n for n in names if n not in SHEETS]
    if unknown:
        raise SystemExit("unknown sheet: " + ", ".join(unknown))
    with ProcessPoolExecutor(a.jobs) as pool:
        for name, cover in pool.map(make, [(n, str(a.out)) for n in names]):
            print(f"{name:13s} coverage over life {cover}")


if __name__ == "__main__":
    main()
