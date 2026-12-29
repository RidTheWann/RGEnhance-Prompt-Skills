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
HERO = 4        # a one-shot also gets NAME_hit: its first frames at 512 px, for the moment everyone looks at
SPAN = (0, 16)  # frames of the film that this sheet holds
# The bodies of main hits come in three parts, so that a large card stays sharp until it falls apart. Times on the film:
HIT, MID, END = (0, 1, 2, 3), (4, 5.5, 7, 8.5), tuple(9 + i * 0.66 for i in range(16))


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
        # Fibres and their particles draw from separate streams, so a finer canvas shows the same shape.
        self.rng, self.dust = np.random.default_rng(seed), np.random.default_rng(seed + 1000)
        self.per = per
        self.curl, self.fine = Curl(self.rng, 4), Curl(self.rng, 13)
        self.parts = []
        self.grain = noise2(np.random.default_rng(seed + 2000), R, R, 60, 2)
        self.patch = noise2(np.random.default_rng(seed + 3000), R, R, 14, 3)

    def add(self, x, y, vx, vy, tone, birth=0.0, spread=0.10, life=0.5, thick=0.006, trail=0.55, stretch=0.0):
        """One entry per fibre. `trail` is how much slower its last particle leaves than its first."""
        r, m, k = self.dust, len(x), int(self.per * (R / 512) ** 1.7)
        s = r.random((m, k)) ** 0.8
        speed = 1 - trail * s
        a = r.normal(0, spread, (m, k)) * 0.12
        c, d = np.cos(a), np.sin(a)
        rep = lambda q: np.repeat(np.broadcast_to(np.asarray(q, float), m)[:, None], k, 1)
        X, Y, VX, VY = rep(x), rep(y), rep(vx), rep(vy)
        L = np.hypot(VX, VY) + 1e-6
        off = r.normal(0, 1, (m, k)) * rep(thick)
        self.parts.append(dict(x=(X - VY / L * off).ravel(), y=(Y + VX / L * off).ravel(), vx=((VX * c - VY * d) * speed).ravel(), vy=((VX * d + VY * c) * speed).ravel(),
                               front=rep(self.rng.random(m)).ravel(), tone=(rep(tone) + r.normal(0, 0.07, (m, k)) - 0.16 * s).ravel(), birth=(rep(birth) + s * stretch).ravel(),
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
        steps = 5 * R // 512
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
        # Same optical density on every canvas size: more pixels share more particles.
        q = R / 512
        mix = lambda f: blur(f, 0.8 * q ** 0.7) * 0.70 + blur(f, 2.2 * q) * 0.8
        d = mix(D) / steps * gain * q ** 0.3
        v = mix(V) / np.maximum(mix(F), 1e-6)
        thick = 1 - np.exp(-d * body)
        cut = tear * (0.22 * self.grain + 0.60 * self.patch) + erode
        a = smooth(cut * 0.55, cut * 0.55 + 0.20, thick)
        glow = 1 - np.exp(-blur(D, 7 * q) / steps * 0.42 * q ** 0.3)
        val = v + pale * glow * (0.35 + 0.65 * v) + 0.16 * (self.patch - 0.5)
        val = val * 0.7 + 0.3 * np.round(val * 8) / 8
        return np.clip(val, 0, 1), a


def pack(frames, grid, soft=0.0):
    """Average down in premultiplied space, clear a border so cells never bleed, lay frames left to right, top first.
    `soft` widens edges by that many pixels: a straight line with a hard edge shows stairs once the card is enlarged."""
    cell = 1024 // grid
    out = np.zeros((grid * cell, grid * cell, 2))
    ramp = np.clip(np.minimum(np.arange(cell), np.arange(cell)[::-1]) / (cell / 24) - 0.15, 0, 1)
    edge = np.minimum.outer(ramp, ramp)
    side = 0.5 * math.exp(-0.5 / soft ** 2) if soft else 0.0      # weight of each neighbour in a three-pixel blur

    def size(f):
        f = np.asarray(Image.fromarray(f[::-1].astype(np.float32)).resize((cell, cell), Image.BOX), float)
        for axis in (0, 1):
            f = (f + side * (np.roll(f, 1, axis) + np.roll(f, -1, axis))) / (1 + 2 * side)
        return f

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
    for f in range(HERO + frames if SPAN[1] <= HERO else SPAN[1]):
        for s in range(sub):
            g.move(dt / sub, t=(f + s / sub) * dt, **motion)
        if SPAN[0] <= f < SPAN[1]:
            out.append(g.draw(erode=np.interp(f / 19, *zip(*fade)), **(look or {})))
        elif f >= SPAN[1]:
            break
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
    return film(g, frames, [(0, 0.0), (0.4, 0.06), (1, 0.8)], lead=0.05, drag=5.4, gravity=-6.5, drift=0.14, ripple=0.10, floor=-0.93, look=dict(tear=0.75, shutter=0.012))


@sheet("dust_ring", "ground card, pressure wave rolling outward")
def _(frames):
    g = Fibres(31)
    n = 760
    a = g.rng.uniform(-math.pi, math.pi, n)
    lump = 0.72 + 0.28 * np.interp(a, np.linspace(-math.pi, math.pi, 60), g.rng.random(60))
    v = 7.2 * lump * g.rng.uniform(0.72, 1.08, n)
    g.add(0.20 * np.cos(a), 0.20 * np.sin(a), v * np.cos(a + 0.15), v * np.sin(a + 0.15), tones(g.rng, n, 0.42) * 0.9, g.rng.uniform(0, 0.03, n), 0.5, g.rng.uniform(0.36, 0.86, n), 0.02, 0.50)
    return film(g, frames, [(0, 0.0), (0.4, 0.08), (1, 0.62)], drag=7.0, drift=0.45, ripple=0.26, look=dict(tear=0.8))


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


def make(job):
    global R, SPAN
    name, folder, hit = job
    fn, _, grid, loop = SHEETS[name]
    if hit:
        R, SPAN, grid = 1024, (0, HERO), 2
    else:
        R, SPAN = 512, (HERO, HERO + 16)
    im = pack(fn(grid * grid), grid)
    name += "_hit" if hit else ""
    im.save(Path(folder) / (name + ".png"), optimize=True)
    c = 1024 // grid
    a = np.asarray(im.getchannel(1), float).reshape(grid, c, grid, c).mean((1, 3)) / 255
    return name, [round(float(v), 2) for v in a.ravel()[:: max(1, grid * grid // 8)]]


# Baked in Blender, packed here with --volume.
VOLUMES = {"fireball": "billboard, fire that rolls up into lit smoke and dissolves", "ground_smoke": "billboard, dust and smoke pushed out along the floor"}
MATERIALS = {
    "burst": ("billboard, torn jets thrown in every direction", False),
    "burst_ground": ("upright card, curtain thrown up by a heavy impact", False),
    "cone": ("velocity card, blast or gust pushed one way", False),
    "slash_tear": ("facing card, crescent cut whose outer edge tears into the air", False),
    "tongue_a": ("upright card, tall flames for walls, columns and charges", False),
    "tongue_b": ("upright card, second group of flames that leans, mix it with the first", False),
    "fire_loop": ("upright card, burning ground or body", True),
    "vortex": ("upright card, funnel of torn wind, water, fire or sand", True),
    "column": ("upright card, pillar of streaming strands", True),
    "aura": ("upright card, shell of flames around a body", True),
    "whirl": ("ground or ceiling card, spiral arms that turn inward", True),
    "accretion": ("billboard, dark sphere with a bent disc of light", True),
    "gate": ("facing card, open ring with rays inside", True),
    "dome": ("upright card, half sphere that bursts out and tears", False),
    "spin_slash": ("upright card, cut that races around a body", False),
    "crest": ("upright card, wave that rises, curls and breaks toward the right, which is where the target stands", False),
    "rift": ("upright card, tear in the air that opens and shuts", False),
    "implode": ("billboard, strokes pulled into one point", False),
    "crown": ("upright card, wall of water that flares, grows fingers and lets go of drops", False),
    "ejecta": ("upright card, low wide cone of clods and dirt thrown up by weight", False),
    "fire_bloom": ("upright card, fireball that rolls over itself on a neck of flame", False),
}
SINGLE = ("arcs",)      # one-shots without a hit sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--volume", type=Path, help="pack one .npy sheet from bake_volumes.py instead")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    index = {}

    def entry(name, use, grid, loop):
        index[name] = {"use": use, "grid": grid, "frames": grid * grid, "loop": loop}
        if not loop and grid == 4 and name not in SINGLE:
            index[name + "_hit"] = {"use": use + " (first four frames, large)", "grid": 2, "frames": 4, "loop": False}
            if name in LONG:
                index[name + "_mid"] = {"use": use + " (the beats after the first four frames, large)", "grid": 2, "frames": 4, "loop": False}
    from draw_flipbooks import SHEETS as DRAWN      # it imports this file, so not at the top
    LONG = {*DRAWN, "crown", "ejecta", "fire_bloom"}
    for n, q in SHEETS.items():
        entry(n, q[1], q[2], q[3])
    for n, use in VOLUMES.items():
        entry(n, use, 8, False)
    for n, (use, loop) in MATERIALS.items():
        entry(n, use, 4, loop)
    for n, (_, use) in DRAWN.items():
        entry(n, use, 4, False)
    (a.out / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    if a.volume:
        name = a.volume.stem
        v, al = np.moveaxis(np.load(a.volume).astype(float), -1, 0)
        if name in VOLUMES:
            # The gas is still there when the bake ends, so thin parts dissolve first over the last part of the sheet.
            age = np.kron(np.arange(64).reshape(8, 8) / 63, np.ones((128, 128)))
            gone = smooth(0.50, 1.0, age)
            al = np.clip((al - gone) / (1 - 0.5 * gone), 0, 1)
            # Open up the smoke half of the scale, so lit and shaded folds stay apart after tinting.
            smoke = np.clip((v - 0.16) / 0.30, 0, 1)
            v = np.where(v < 0.50, 0.04 + 0.50 * smoke * smoke * (3 - 2 * smoke), v)
        v = np.where(al > 0.03, v, v[al > 0.03].mean())
        q = lambda f, k: np.round(np.round(np.clip(f, 0, 1) * k) / k * 255).astype(np.uint8)
        Image.merge("LA", [Image.fromarray(q(v, 48)), Image.fromarray(np.where(al < 0.025, 0, q(al, 40)).astype(np.uint8))]).save(a.out / (name + ".png"), optimize=True)
        print("packed", name)
        return
    names = a.only.split(",") if a.only else list(SHEETS)
    unknown = [n for n in names if n not in SHEETS]
    if unknown:
        raise SystemExit("unknown sheet: " + ", ".join(unknown))
    with ProcessPoolExecutor(a.jobs) as pool:
        jobs = [(n, str(a.out), False) for n in names] + [(n, str(a.out), True) for n in names if not SHEETS[n][3] and n not in SINGLE]
        for name, cover in pool.map(make, jobs):
            print(f"{name:13s} coverage over life {cover}")


if __name__ == "__main__":
    main()
