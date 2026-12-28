#!/usr/bin/env python3
"""Paint the 113 greyscale masters in 14 categories.

    python3 paint_textures.py OUT_DIR [--only fire/flame_tall,hits] [--jobs 4] [--sheet sheet.png --element fire]

Every master is deterministic. Strokes are procedural brush marks, not generated or scanned art. Change a recipe, run
again and compare the sheet. `tile` masters repeat along X and belong on trails, beams and scrolling strips.
"""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from brush import TAU, Canvas, arc, curl, curve, jag, noise1, noise2, smooth
from recolor import ELEMENTS, ramp, tint

PI = math.pi
RECIPES = {}


def tex(name, use, size=(512, 512), tile=False):
    """Register a recipe. `use` is the one line an artist needs to pick the right texture."""
    def wrap(fn):
        RECIPES[name] = (fn, use, size, tile)
        return fn
    return wrap


# ---------------------------------------------------------------- shared gestures

def uneven(rng, n, span=TAU, start=0.0, loose=0.75):
    """Angles that cluster and leave gaps, the way a hand spaces marks."""
    g = rng.uniform(1 - loose, 1 + loose, n)
    return start + np.cumsum(g) / g.sum() * span


def rays(c, n, r0, r1, width, span=TAU, start=0.0, at=(0, 0), tone=(0.35, 1.0), dry=0.45, bend=0.0, long_every=4, squash=1.0, loose=0.75, taper=(0.18, 0.75)):
    """Radial strokes. A few run long, most stay short, and none share a length."""
    for i, a in enumerate(uneven(c.rng, n, span, start, loose)):
        far = r0 + (r1 - r0) * (c.rng.uniform(0.80, 1.0) if i % long_every == 0 else c.rng.uniform(0.28, 0.62))
        near = r0 * c.rng.uniform(0.7, 1.4)
        w = width * (c.rng.uniform(0.85, 1.25) if i % long_every == 0 else c.rng.uniform(0.35, 0.8))
        b = a + bend * c.rng.uniform(0.4, 1.0)
        m = (near + far) / 2
        pts = [(at[0] + r * math.cos(q), at[1] + r * math.sin(q) * squash) for r, q in ((near, a), (m, a + (b - a) * 0.35), (far, b))]
        c.stroke(curve(pts), w, tone, taper, dry=dry)


def ring(c, r, width, parts=5, squash=1.0, dry=0.5, tone=(0.35, 1.0), gap=0.12, passes=2, drift=0.10, at=(0, 0)):
    """A ring drawn as overlapping arcs with real gaps. Never a stamped circle."""
    for p in range(passes):
        edges = uneven(c.rng, parts, TAU, c.rng.uniform(0, TAU), 0.55)
        for i, a in enumerate(edges):
            b = edges[(i + 1) % parts] + (TAU if i == parts - 1 else 0)
            sweep = (b - a) * (1 - gap * c.rng.uniform(0.2, 2.0)) * (1 if p == 0 else c.rng.uniform(0.35, 0.8))
            rr = r * (1 + c.rng.uniform(-drift, drift) * (0.3 if p == 0 else 1.0))
            c.stroke(arc(*at, rr, a, a + sweep, squash, c.rng.uniform(-0.10, 0.10)), width * (c.rng.uniform(0.7, 1.2) if p == 0 else c.rng.uniform(0.18, 0.42)),
                     tone, (0.35, 0.5), dry=dry)


def lick(c, x, y, h, w, lean=0.0, hook=1.0, tone=(0.30, 1.0), dry=0.42, forks=2):
    """Flame tongue: S-curve that hooks at the tip, with thinner licks peeling off."""
    r = c.rng
    p = curve([(x, y), (x - 0.10 * h * hook + lean * 0.2, y + 0.30 * h), (x + 0.10 * h * hook + lean * 0.6, y + 0.64 * h), (x + 0.02 * h * hook + lean, y + h)])
    c.stroke(p, w, tone, (0.30, 0.80), (0.7, 1.1), dry=dry, core=-0.25 * np.sign(hook or 1))
    for i in range(forks):
        s = r.uniform(0.25, 0.6)
        q = p[int(s * (len(p) - 1))]
        side = 1 if (i % 2 == 0) == (hook > 0) else -1
        c.stroke(curl(q[0], q[1], PI / 2 - side * r.uniform(0.3, 0.7), h * r.uniform(0.28, 0.5), side * r.uniform(0.8, 1.7)), w * r.uniform(0.18, 0.40), tone, (0.15, 0.85), dry=dry)


def crystal(c, x, y, h, w, lean=0.0, tone=0.62, base=0.35):
    """Faceted spike with one light side, one shadow side and a pale ridge."""
    r = c.rng
    tip = np.array([x + lean, y + h])
    belly = y + h * r.uniform(0.50, 0.66)
    cx = x + lean * (belly - y) / h
    ridge = cx + w * r.uniform(-0.16, 0.12)
    foot = x + w * r.uniform(-0.05, 0.05)
    L, R, B, K = (cx - w / 2, belly), (cx + w / 2, belly - h * r.uniform(0.02, 0.10)), (foot, y), (ridge, belly - h * r.uniform(0.02, 0.08))
    lb, rb = (x - w * base, y), (x + w * base, y)
    c.poly([L, tip, K], min(1, tone + 0.30))
    c.poly([K, tip, R], tone - 0.16)
    c.poly([lb, L, K, B], tone + 0.08)
    c.poly([B, K, R, rb], tone - 0.30)
    for a, b, k in ((tip, K, 1.0), (K, B, 0.7), (L, tip, 0.8), (L, lb, 0.45), (tip, R, 0.5)):
        c.stroke(curve([a, b]), w * 0.085 * k, (0.75, 1.0), (0.1, 0.35), dry=0.15)
    c.stroke(curve([(cx - w * 0.22, belly + h * 0.05), (tip[0] - w * 0.05, y + h * 0.85)]), w * 0.10, (0.9, 1.0), (0.2, 0.5), dry=0.5)


def bolt(c, a, b, width, branches=3, rough=0.20, tone=(0.45, 1.0), levels=5, reach=0.42):
    p = jag(c.rng, a, b, rough, levels)
    c.stroke(p, width, tone, (0.06, 0.55), (0.5, 0.8), dry=0.12, edge=0.25)
    d = np.asarray(b, float) - np.asarray(a, float)
    for i in range(branches):
        k = int(len(p) * c.rng.uniform(0.15, 0.78))
        ang = math.atan2(d[1], d[0]) + c.rng.choice([-1, 1]) * c.rng.uniform(0.35, 0.95)
        L = np.hypot(*d) * c.rng.uniform(0.4, 1.0) * reach
        q = p[k] + L * np.array([math.cos(ang), math.sin(ang)])
        c.stroke(jag(c.rng, p[k], q, rough * 1.1, 4), width * c.rng.uniform(0.25, 0.5), tone, (0.05, 0.8), dry=0.1, edge=0.25)


def cloud(c, lumps, light=2.2, curls=5, body=(0.08, 0.36), rim=(0.40, 0.95), tear=1.0):
    """Painted mass made only of strokes that roll outward and hook over, dark and thick first, pale and thin last.

    Lumps place the strokes. Nothing is filled or shaded as a sphere, because that is what turns smoke into balls.
    """
    mx, my = np.mean([q[0] for q in lumps]), np.mean([q[1] for q in lumps])
    r = c.rng
    layers = (                      # strokes per lump, width, reach, tone, how far they lean to the lit side
        (curls + 5, (0.42, 0.75), (1.0, 1.7), (body[0], body[1]), 0.0),
        (curls + 3, (0.22, 0.42), (1.1, 2.0), ((body[0] + rim[0]) * 0.5, (body[1] + rim[1]) * 0.5), 0.35),
        (curls, (0.07, 0.17), (1.0, 2.1), rim, 0.75))
    for n, wide, reach, tone, lit in layers:
        for lx, ly, lr in sorted(lumps, key=lambda q: q[0] * math.cos(light) + q[1] * math.sin(light)):
            out = math.atan2(ly - my, lx - mx) if math.hypot(lx - mx, ly - my) > 0.05 else r.uniform(0, TAU)
            for a in uneven(r, n, TAU, r.uniform(0, TAU)):
                facing = 0.5 + 0.5 * math.cos(a - light)
                if r.uniform() < lit * (1 - facing):
                    continue
                spin = 1 if math.sin(a - out) > 0 else -1
                o = r.uniform(0.0, 0.45) * lr
                q = curl(lx + o * math.cos(a), ly + o * math.sin(a), a - spin * 0.5, lr * r.uniform(*reach) * tear ** 0.5, spin * r.uniform(2.0, 4.6), r.uniform(1.5, 2.4))
                k = 0.72 + 0.28 * facing
                c.stroke(q, lr * r.uniform(*wide), (tone[0] * k, tone[1] * k), (0.40, 0.55), (0.7, 0.9), dry=0.30 + 0.22 * lit, core=0.45 * spin)


def ribbon(c, lanes, tone=(0.32, 1.0), amp=0.10, dry=0.35, waves=2):
    """Tiling strip: strokes wander along X and their ends overlap, so the seam never shows."""
    x = np.linspace(0, 1, 400)
    for y0, w, k in lanes:
        ph, ph2 = c.rng.uniform(0, TAU, 2)
        y = y0 + amp * k * (np.sin(TAU * waves * x + ph) * 0.65 + np.sin(TAU * (waves + 1) * x + ph2) * 0.35)
        off = c.rng.uniform()
        c.stroke(np.stack([np.r_[x, x[1:180] + 1] + off, np.r_[y, y[1:180]]], 1), w, tone, (0.22, 0.24), dry=dry, bristle=0.8)


def flecks(c, n, r0, r1, size, tone=(0.5, 1.0), at=(0, 0), along=True, span=TAU, start=0.0, squash=1.0):
    for a in uneven(c.rng, n, span, start, 0.9):
        r = c.rng.uniform(r0, r1)
        d = a if along else c.rng.uniform(0, TAU)
        L = size * c.rng.uniform(1.0, 3.6)
        p = np.array([at[0] + r * math.cos(a), at[1] + r * math.sin(a) * squash])
        c.stroke(curve([p, p + L * np.array([math.cos(d), math.sin(d) * squash])]), size * c.rng.uniform(0.3, 0.7), tone, (0.25, 0.7), dry=0.2)


# ---------------------------------------------------------------- fire (10)

@tex("fire/flame_tall", "upright card, main tongue of a charge or mound")
def _(c):
    lick(c, 0.02, -0.94, 1.80, 0.34, 0.06, 1.0, forks=3); lick(c, -0.24, -0.92, 1.05, 0.22, -0.10, -1.0); lick(c, 0.27, -0.92, 0.86, 0.18, 0.14, 1.0, forks=1)

@tex("fire/flame_hook", "upright card, a single tongue that hooks over")
def _(c):
    c.stroke(curl(-0.35, -0.90, 1.35, 2.15, -2.5, 2.2), 0.30, (0.3, 1), (0.25, 0.7), dry=0.45, core=0.3); c.stroke(curl(-0.12, -0.90, 1.5, 1.35, -2.0, 2.0), 0.15, dry=0.5); c.stroke(curl(-0.50, -0.86, 1.75, 0.95, 1.1), 0.12, dry=0.5)

@tex("fire/flame_fork", "upright card, three licks from one root")
def _(c):
    for x, h, w, l, k in ((-0.10, 1.45, 0.22, -0.34, -1), (0.06, 1.78, 0.26, 0.10, 1), (0.18, 1.15, 0.20, 0.42, 1)): lick(c, x, -0.92, h, w, l, k, forks=2)

@tex("fire/flame_low", "wide low card for burning ground")
def _(c):
    for x, h, w, l in ((-0.72, 0.55, 0.16, -0.10), (-0.42, 0.95, 0.20, -0.05), (-0.16, 0.62, 0.17, 0.08), (0.14, 1.20, 0.22, 0.05), (0.42, 0.70, 0.17, 0.12), (0.70, 0.46, 0.14, 0.10)): lick(c, x, -0.92, h, w, l, c.rng.choice([-1, 1]), forks=1)

@tex("fire/fire_whip", "tiling ribbon for a whip or flame trail", (1024, 256), True)
def _(c):
    ribbon(c, [(0.10, 0.62, 0.7), (-0.12, 0.34, 1.0), (0.34, 0.16, 1.4), (-0.42, 0.13, 1.3)], amp=0.16, dry=0.40)
    for i in range(15):
        x = c.rng.uniform(0, 1); s = c.rng.choice([-1, 1]); L = c.rng.uniform(0.10, 0.22)
        c.stroke(curve([(x, 0.18 * s), (x + L * 0.55, 0.46 * s), (x + L, c.rng.uniform(0.70, 0.92) * s)]), c.rng.uniform(0.08, 0.2), (0.3, 0.9), (0.2, 0.8), dry=0.5)

@tex("fire/fire_arc", "tiling strip for a dome rib, flames lean one way", (1024, 256), True)
def _(c):
    for i in range(30):
        x = i / 30 + c.rng.uniform(-0.015, 0.015); h = c.rng.uniform(0.7, 1.75) if i % 3 else c.rng.uniform(1.4, 1.8)
        c.stroke(curve([(x, -0.92), (x + 0.02, -0.92 + h * 0.4), (x + 0.085, -0.92 + h)]), c.rng.uniform(0.16, 0.36), (0.28, 1), (0.2, 0.8), dry=0.5)
    ribbon(c, [(-0.72, 0.32, 0.4), (-0.80, 0.16, 0.3)], amp=0.08, dry=0.3)

@tex("fire/fire_ring", "ground card, ring of short flames seen from above")
def _(c):
    ring(c, 0.62, 0.11, 6, dry=0.55)
    for a in uneven(c.rng, 30): c.stroke(curve([(0.60 * math.cos(a), 0.60 * math.sin(a)), (0.74 * math.cos(a + 0.10), 0.74 * math.sin(a + 0.10)), (c.rng.uniform(0.80, 0.95) * math.cos(a + 0.26), c.rng.uniform(0.80, 0.95) * math.sin(a + 0.26))]), c.rng.uniform(0.04, 0.09), (0.3, 1), (0.2, 0.8), dry=0.5)

@tex("fire/fire_burst", "billboard, curling strokes thrown out from a hit")
def _(c):
    for i, a in enumerate(uneven(c.rng, 17)): c.stroke(curl(0.12 * math.cos(a), 0.12 * math.sin(a), a, c.rng.uniform(0.80, 0.92) if i % 3 == 0 else c.rng.uniform(0.35, 0.62), c.rng.uniform(0.5, 1.3), 2.0), c.rng.uniform(0.07, 0.16), (0.3, 1), (0.18, 0.75), dry=0.5)

@tex("fire/fire_spiral", "ground or facing card, flames winding inward")
def _(c):
    for k in range(3):
        t = np.linspace(0, 1, 300); a = k * TAU / 3 + 0.4 + t * 3.6; r = 0.92 * (1 - t) ** 0.8 + 0.06
        c.stroke(np.stack([r * np.cos(a), r * np.sin(a)], 1), 0.17, (0.28, 1), (0.45, 0.45), dry=0.5); c.stroke(np.stack([r * 0.86 * np.cos(a + 0.35), r * 0.86 * np.sin(a + 0.35)], 1), 0.05, (0.4, 1), (0.4, 0.6), dry=0.4)

@tex("fire/ember_trail", "velocity card, a spark with a broken tail")
def _(c):
    c.stroke(curve([(-0.92, 0.02), (0.2, -0.03), (0.90, 0.0)]), 0.16, (0.35, 1), (0.85, 0.12), dry=0.35)
    for i in range(5): x = c.rng.uniform(-0.8, 0.2); y = c.rng.uniform(-0.2, 0.2); c.stroke(curve([(x, y), (x + c.rng.uniform(0.15, 0.4), y * 0.6)]), 0.035, (0.4, 0.95), (0.6, 0.3), dry=0.3)


# ---------------------------------------------------------------- ice (9)

@tex("ice/crystal_face", "tiling face texture for modelled crystals", (512, 512), True)
def _(c):
    c.over(np.full((c.H, c.W), 0.46, np.float32) + (noise2(c.rng, c.H, c.W, 4, 4, True).astype(np.float32) - 0.5) * 0.42, np.ones((c.H, c.W), np.float32))
    for i in range(16): x = c.rng.uniform(0, 1); y = c.rng.uniform(-1, 0.4); L = c.rng.uniform(0.4, 1.3); c.stroke(curve([(x, y), (x + c.rng.uniform(0.02, 0.12), y + L)]), c.rng.uniform(0.03, 0.16), (0.55, 0.95), (0.3, 0.6), dry=0.65, alpha=0.75)
    for i in range(7): x = c.rng.uniform(0, 1); y = c.rng.uniform(-0.9, 0.9); c.stroke(jag(c.rng, (x, y), (x + c.rng.uniform(-0.3, 0.3), y + c.rng.uniform(-0.7, 0.7)), 0.16, 4), 0.022, (0.9, 1), (0.1, 0.6), dry=0.1)

@tex("ice/frost_fan", "ground card, frost feathering outward on one side")
def _(c):
    for a in uneven(c.rng, 11, PI * 0.95, PI * 0.03, 0.5):
        L = c.rng.uniform(1.0, 1.75); d = np.array([math.cos(a), math.sin(a)]); o = np.array([0, -0.88]); c.stroke(curve([o, o + d * L * 0.5, o + d * L]), 0.05, (0.4, 1), (0.1, 0.8), dry=0.3)
        for s in np.arange(0.22, 0.95, 0.11):
            for k in (-1, 1): b = a + k * 0.72; q = o + d * L * s; l2 = 0.24 * (1.05 - s) * c.rng.uniform(0.7, 1.5); c.stroke(curve([q, q + l2 * np.array([math.cos(b), math.sin(b)])]), 0.026, (0.4, 0.95), (0.1, 0.7), dry=0.3)

@tex("ice/frost_ring", "ground card, frost creeping out in a ring")
def _(c):
    ring(c, 0.48, 0.05, 7, dry=0.5)
    for a in uneven(c.rng, 26):
        L = c.rng.uniform(0.18, 0.46); d = np.array([math.cos(a), math.sin(a)]); q = d * 0.47; c.stroke(curve([q, q + d * L]), 0.05, (0.35, 1), (0.1, 0.8), dry=0.35)
        for s in (0.35, 0.6, 0.8):
            for k in (-1, 1): b = a + k * 0.8; z = q + d * L * s; c.stroke(curve([z, z + 0.34 * L * (1.1 - s) * np.array([math.cos(b), math.sin(b)])]), 0.02, (0.4, 0.95), (0.1, 0.7), dry=0.3)

@tex("ice/snowflake", "sigil card or slow large particle")
def _(c):
    for i in range(6):
        a = i * PI / 3 + PI / 2; d = np.array([math.cos(a), math.sin(a)]); c.stroke(curve([d * 0.05, d * c.rng.uniform(0.86, 0.92)]), 0.06, (0.45, 1), (0.1, 0.5), dry=0.2)
        for s, l in ((0.32, 0.20), (0.52, 0.27), (0.70, 0.17)):
            for k in (-1, 1): b = a + k * PI / 3; c.stroke(curve([d * s, d * s + l * c.rng.uniform(0.9, 1.1) * np.array([math.cos(b), math.sin(b)])]), 0.036, (0.45, 1), (0.1, 0.6), dry=0.25)

@tex("ice/ice_spike", "upright card, one tall crystal for distance or cheap waves")
def _(c): crystal(c, 0.0, -0.94, 1.86, 0.56, 0.08, 0.60, 0.20)

@tex("ice/ice_cluster", "upright card, uneven crystals from one root")
def _(c):
    for x, h, w, l in ((-0.42, 0.95, 0.26, -0.34), (0.44, 0.80, 0.24, 0.36), (-0.18, 1.45, 0.32, -0.12), (0.24, 1.15, 0.28, 0.16), (0.02, 1.84, 0.38, 0.03), (-0.62, 0.45, 0.17, -0.24), (0.66, 0.40, 0.15, 0.20)): crystal(c, x * 0.6, -0.92, h, w, l, c.rng.uniform(0.52, 0.66), 0.25)

@tex("ice/ice_shard", "velocity card, thin splinter for a shatter")
def _(c):
    c.poly([(-0.92, -0.02), (0.10, 0.20), (0.92, 0.03), (0.02, 0.02)], 0.85); c.poly([(-0.92, -0.02), (0.02, 0.02), (0.92, 0.03), (0.16, -0.17)], 0.42); c.stroke(curve([(-0.9, -0.02), (0.02, 0.02), (0.9, 0.03)]), 0.05, (0.85, 1), (0.3, 0.4), dry=0.2)

@tex("ice/ice_crack", "ground card, fracture lines under a landing crystal")
def _(c):
    for a in uneven(c.rng, 9, loose=0.6): r = c.rng.uniform(0.55, 0.92); bolt(c, (0.03 * math.cos(a), 0.03 * math.sin(a)), (r * math.cos(a), r * math.sin(a)), 0.055, 3, 0.13, (0.45, 1), 4, 0.40)

@tex("ice/frost_mist", "tiling strip for cold air rolling along the floor", (1024, 256), True)
def _(c):
    for i in range(26): x = c.rng.uniform(0, 1); y = c.rng.uniform(-0.75, 0.35); L = c.rng.uniform(0.12, 0.34); k = c.rng.uniform(0.1, 0.4); c.stroke(curve([(x, y), (x + L * 0.5, y + k), (x + L * 0.9, y + k * 0.7), (x + L, y + k * 0.3)]), c.rng.uniform(0.10, 0.34), (0.25, 0.85), (0.4, 0.6), dry=0.75, alpha=0.8)


# ---------------------------------------------------------------- hits (10)

@tex("hits/star_four", "billboard, the first frame of a clean hit")
def _(c):
    for a, l, w in ((0.12, 0.94, 0.17), (0.12 + PI, 0.80, 0.16), (0.12 + PI / 2, 0.62, 0.13), (0.12 - PI / 2, 0.54, 0.12)): c.stroke(curve([(-0.06 * math.cos(a), -0.06 * math.sin(a)), (l * math.cos(a), l * math.sin(a))]), w, (0.4, 1), (0.08, 0.92), (0.6, 1.3), dry=0.15)

@tex("hits/star_uneven", "billboard, heavier hit with one dominant direction")
def _(c): rays(c, 15, 0.05, 0.94, 0.12, long_every=4, dry=0.35); c.stroke(curve([(-0.92, -0.34), (0, 0), (0.92, 0.34)]), 0.20, (0.45, 1), (0.6, 0.6), dry=0.2)

@tex("hits/cut_cross", "billboard, two crossing cuts with split ends")
def _(c): c.stroke(curve([(-0.90, -0.62), (0, 0.04), (0.90, 0.66)]), 0.17, (0.35, 1), (0.6, 0.6), dry=0.4); c.stroke(curve([(-0.78, 0.74), (0.02, 0.0), (0.84, -0.60)]), 0.13, (0.35, 1), (0.55, 0.65), dry=0.45); rays(c, 9, 0.1, 0.5, 0.05)

@tex("hits/burst_lines", "billboard, thin lines with an empty middle")
def _(c): rays(c, 34, 0.30, 0.96, 0.042, long_every=3, dry=0.4, taper=(0.5, 0.5))

@tex("hits/burst_half", "upright card, lines thrown up from a surface")
def _(c):
    c.scale *= 0.98; rays(c, 21, 0.14, 1.75, 0.085, PI * 0.94, PI * 0.03, (0, -0.92), dry=0.45, long_every=4)

@tex("hits/cone", "velocity card, spray leaving a hit on one side")
def _(c): rays(c, 15, 0.12, 1.78, 0.085, 0.95, -0.48, (-0.90, 0), dry=0.5, long_every=3)

@tex("hits/ring_broken", "billboard, snap ring for a parry or landing")
def _(c): ring(c, 0.74, 0.085, 4, dry=0.6, gap=0.22, passes=3); flecks(c, 14, 0.78, 0.88, 0.035)

@tex("hits/scratch", "billboard, three claw marks of different length")
def _(c):
    for x, l, w, b in ((-0.42, 1.35, 0.13, 0.12), (0.0, 1.80, 0.18, 0.16), (0.40, 1.15, 0.12, 0.10)): c.stroke(curve([(x + 0.30, l / 2), (x + b, 0.0), (x - 0.30, -l / 2)]), w, (0.3, 1), (0.35, 0.7), dry=0.45, core=0.3)

@tex("hits/petal_hit", "billboard, curved petals for a softer hit")
def _(c):
    for i, a in enumerate(uneven(c.rng, 7, loose=0.4)): L = 0.9 if i % 2 == 0 else 0.58; c.stroke(curve([(0.1 * math.cos(a), 0.1 * math.sin(a)), (L * 0.6 * math.cos(a + 0.22), L * 0.6 * math.sin(a + 0.22)), (L * math.cos(a), L * math.sin(a))]), 0.20, (0.28, 1), (0.35, 0.65), dry=0.4, core=0.4)

@tex("hits/impact_frame", "full-screen overlay, 1 or 2 frames", (1024, 576))
def _(c):
    for i, a in enumerate(uneven(c.rng, 74, loose=0.85)):
        r = c.rng.uniform(0.62, 0.92) if i % 5 else c.rng.uniform(0.42, 0.55); d = np.array([math.cos(a), math.sin(a)]); c.stroke(curve([d * 2.3, d * r]), c.rng.uniform(0.03, 0.17), (0.6, 1), (0.02, 0.95), (0.5, 1.2), dry=0.30)


# ---------------------------------------------------------------- beams (8)

def _beam(c, core, sides, amp=0.05): ribbon(c, [(0, core, 0.5)] + sides, (0.35, 1), amp, 0.28)

@tex("beams/core", "tiling beam, one loaded stroke with split edges", (1024, 256), True)
def _(c): _beam(c, 0.70, [(0.46, 0.12, 1), (-0.50, 0.10, 1.2), (0.62, 0.05, 1.5), (-0.68, 0.05, 1.4)])

@tex("beams/thin", "tiling beam, telegraph or funnel line", (1024, 128), True)
def _(c): _beam(c, 0.42, [(0.45, 0.07, 1), (-0.5, 0.06, 1)], 0.06)

@tex("beams/braid", "tiling beam, three strands crossing", (1024, 256), True)
def _(c):
    x = np.linspace(0, 1, 500)
    for k in range(3): y = 0.52 * np.sin(TAU * (2 * x + k / 3)); w = 0.18 + 0.10 * (k == 0); c.stroke(np.stack([np.r_[x, x[1:120] + 1] + k * 0.31, np.r_[y, y[1:120]] * 1.0], 1) if k == 0 else np.stack([np.r_[x, x[1:120] + 1], np.r_[y, y[1:120]]], 1), w, (0.3, 1), (0.12, 0.13), dry=0.35)

@tex("beams/streaks", "tiling beam, broken fast lines", (1024, 256), True)
def _(c):
    for i in range(34): x = c.rng.uniform(); y = c.rng.uniform(-0.85, 0.85); L = c.rng.uniform(0.10, 0.45) * (1.2 - abs(y)); c.stroke(curve([(x, y), (x + L, y)]), c.rng.uniform(0.03, 0.15) * (1.2 - abs(y)), (0.35, 1), (0.6, 0.4), dry=0.4)

@tex("beams/pillar", "upright card, column with a pale side", (256, 1024))
def _(c):
    c.scale = c.H / 2
    for x, w, a, b in ((0.0, 0.22, -0.95, 0.95), (-0.12, 0.07, -0.9, 0.7), (0.13, 0.05, -0.92, 0.45), (0.17, 0.02, -0.8, 0.9), (-0.17, 0.025, -0.85, 0.35)): c.stroke(curve([(x, a), (x * 0.9, 0), (x * 0.7, b)]), w, (0.3, 1), (0.08, 0.55), dry=0.45, core=-0.35)

@tex("beams/fan", "upright card, shafts opening from a point")
def _(c): rays(c, 13, 0.10, 1.85, 0.12, 1.15, -PI / 2 - 0.575, (0, 0.93), (0.25, 0.95), 0.55, long_every=2, taper=(0.75, 0.25))

@tex("beams/muzzle", "velocity card, mouth of a beam")
def _(c): rays(c, 11, 0.08, 1.7, 0.16, 0.66, -0.33, (-0.88, 0), dry=0.4, long_every=3); rays(c, 9, 0.05, 0.62, 0.07, TAU * 0.7, 0.9, (-0.55, 0), dry=0.4)

@tex("beams/end_splash", "billboard, where a beam meets a surface")
def _(c): rays(c, 24, 0.16, 0.95, 0.07, bend=0.5, dry=0.5, long_every=3); ring(c, 0.30, 0.07, 4)


# ---------------------------------------------------------------- lightning (8)

@tex("lightning/bolt_strike", "upright card, main strike with branches", (512, 1024))
def _(c): c.scale = c.H / 2; bolt(c, (0.05, 0.96), (-0.04, -0.94), 0.075, 7, 0.12, levels=6, reach=0.34)

@tex("lightning/bolt_thin", "upright card, second frame of a strike", (512, 1024))
def _(c): c.scale = c.H / 2; bolt(c, (-0.08, 0.96), (0.06, -0.94), 0.026, 5, 0.15, levels=6, reach=0.30)

@tex("lightning/bolt_fork", "billboard, short fork from a hand or weapon")
def _(c):
    for y in (0.62, 0.05, -0.55): bolt(c, (-0.92, 0), (c.rng.uniform(0.6, 0.92), y), 0.06, 2, 0.16)

@tex("lightning/arc_ring", "billboard, current running around a body")
def _(c):
    for k in range(4):
        a = np.linspace(0, c.rng.uniform(1.4, 2.6), 60) + k * 1.6; r = 0.68 + (noise1(c.rng, 60, 24) - 0.5) * 0.30; c.stroke(np.stack([r * np.cos(a), r * np.sin(a)], 1), c.rng.uniform(0.03, 0.065), (0.45, 1), (0.1, 0.4), dry=0.1, edge=0.25)

@tex("lightning/spark_cluster", "billboard, small discharge at a contact point")
def _(c):
    for a in uneven(c.rng, 10): r = c.rng.uniform(0.4, 0.92); bolt(c, (0, 0), (r * math.cos(a), r * math.sin(a)), 0.05, 1, 0.20, levels=4)

@tex("lightning/bolt_band", "tiling beam, swap between two offsets every other frame", (1024, 256), True)
def _(c):
    for w, k in ((0.20, 0.55), (0.07, 1.0), (0.05, 1.2)):
        y = np.r_[noise1(c.rng, 46, 44), 0]; y[-1] = y[0]; y = (y - 0.5) * k * 1.2; x = np.linspace(0, 1, 47); c.stroke(np.stack([np.r_[x, x[1:8] + 1], np.r_[y, y[1:8]]], 1), w, (0.45, 1), (0.05, 0.10), dry=0.08, edge=0.25)

@tex("lightning/net", "billboard, static crawling over a surface")
def _(c):
    p = np.array([(x + c.rng.uniform(-0.13, 0.13), y + c.rng.uniform(-0.13, 0.13)) for x in np.linspace(-0.72, 0.72, 5) for y in np.linspace(-0.72, 0.72, 5)]); seen = set()
    for i in range(25):
        for j in np.argsort(np.hypot(*(p - p[i]).T))[1:4]:
            if (min(i, j), max(i, j)) not in seen and c.rng.uniform() < 0.62: seen.add((min(i, j), max(i, j))); c.stroke(jag(c.rng, p[i], p[j], 0.18, 4), c.rng.uniform(0.018, 0.045), (0.45, 1), (0.1, 0.4), dry=0.1, edge=0.25)

@tex("lightning/ground_arc", "ground card, current spreading after a strike")
def _(c):
    for a in uneven(c.rng, 8, loose=0.5): r = c.rng.uniform(0.62, 0.94); bolt(c, (0.08 * math.cos(a), 0.08 * math.sin(a)), (r * math.cos(a), r * math.sin(a)), 0.05, 3, 0.18, levels=5, reach=0.45)


# ---------------------------------------------------------------- water (8)

@tex("water/crest", "upright card, wave lip curling over")
def _(c):
    for i in range(9): c.stroke(curl(-0.92 + 0.05 * i, -0.90 + 0.045 * i, 0.75 + 0.05 * i, 2.35 - 0.17 * i, -3.0 + 0.12 * i, 2.1), 0.20 - 0.012 * i, (0.25 + 0.03 * i, 0.85 + 0.015 * i), (0.35, 0.55), dry=0.35 + 0.03 * i, core=0.4)
    flecks(c, 16, 0.15, 0.6, 0.04, at=(0.36, 0.42), along=False)

@tex("water/splash_crown", "upright card, crown splash from a landing")
def _(c):
    for x in np.linspace(-0.55, 0.55, 11): l = x * 1.35 + c.rng.uniform(-0.1, 0.1); h = 1.65 * (1 - 0.45 * abs(x)) * c.rng.uniform(0.6, 1.0); c.stroke(curve([(x * 0.5, -0.86), (x * 0.8, -0.86 + h * 0.5), (x * 0.6 + l * 0.55, -0.86 + h)]), c.rng.uniform(0.08, 0.17), (0.3, 1), (0.2, 0.7), dry=0.4); c.stroke(arc(x * 0.6 + l * 0.55, -0.86 + h + 0.05, 0.03, 0, 6), 0.05, (0.7, 1), dry=0.05)
    ring(c, 0.62, 0.06, 5, 0.18, at=(0, -0.82))

@tex("water/splash_side", "velocity card, sheet of water torn by speed")
def _(c):
    for i in range(12): y = c.rng.uniform(-0.12, 0.12); e = c.rng.uniform(-0.7, 0.7); c.stroke(curve([(-0.92, y), (-0.1, y * 2 + e * 0.35), (c.rng.uniform(0.35, 0.92), e)]), c.rng.uniform(0.06, 0.17), (0.28, 1), (0.25, 0.7), dry=0.55)
    flecks(c, 14, 0.3, 0.95, 0.035, at=(-0.1, 0), span=1.6, start=-0.8)

@tex("water/water_ribbon", "tiling ribbon, stream around a body", (1024, 256), True)
def _(c): ribbon(c, [(0.0, 0.72, 0.8), (0.30, 0.20, 1.2), (-0.34, 0.24, 1.1), (0.55, 0.08, 1.4), (-0.60, 0.07, 1.3)], (0.25, 1), 0.14, 0.38)

@tex("water/ripple", "ground card, ripples drawn with broken arcs")
def _(c): [ring(c, r, w, n, dry=0.55, gap=0.25, passes=1, drift=0.03) for r, w, n in ((0.24, 0.05, 3), (0.48, 0.07, 4), (0.70, 0.06, 5), (0.90, 0.035, 6))]

@tex("water/drop", "particle, one drop with a tail")
def _(c): c.stroke(curve([(0, 0.85), (0.02, 0.1), (0, -0.70)]), 0.62, (0.30, 1), (1.0, 0.20), (1.7, 0.6), dry=0.08, core=-0.45)

@tex("water/whirl", "ground card, whirlpool lines")
def _(c):
    for k in range(5): t = np.linspace(0, 1, 260); a = k * TAU / 5 + t * 3.0; r = 0.93 * (1 - t) ** 0.7 + 0.05; c.stroke(np.stack([r * np.cos(a), r * np.sin(a)], 1), 0.12, (0.28, 1), (0.5, 0.4), dry=0.5, core=0.4)

@tex("water/foam", "tiling strip, foam along an edge", (1024, 128), True)
def _(c):
    for i in range(70): x = c.rng.uniform(); y = -0.45 + c.rng.uniform(-0.3, 0.75); r = c.rng.uniform(0.014, 0.042); a = np.linspace(0.1, PI + c.rng.uniform(0.2, 1.8), 60); c.stroke(np.stack([x + r * np.cos(a), y + r * 9 * np.sin(a)], 1), c.rng.uniform(0.14, 0.36), (0.4, 1), (0.3, 0.4), dry=0.3)
    ribbon(c, [(-0.72, 0.30, 0.6)], (0.4, 1), 0.10, 0.5, 3)


# ---------------------------------------------------------------- wind (8)

def _cres(c, r, w, a0, a1, at=(0, -0.25), dry=0.45, tone=(0.3, 1)): c.stroke(arc(*at, r, a0, a1, 0.92, 0.10), w, tone, (0.60, 0.42), (1.0, 0.8), dry=dry, core=-0.45)

@tex("wind/slash_wide", "facing card, main cut with a dry inner edge")
def _(c): _cres(c, 0.92, 0.30, 2.95, 0.18); _cres(c, 0.70, 0.07, 2.7, 0.9, dry=0.6); _cres(c, 1.04, 0.035, 2.5, 0.35, dry=0.4)

@tex("wind/slash_thin", "facing card, fast light cut")
def _(c): _cres(c, 0.90, 0.10, 3.05, 0.12, dry=0.3); _cres(c, 0.82, 0.022, 2.6, 0.7)

@tex("wind/slash_double", "facing card, two offset cuts")
def _(c): _cres(c, 0.98, 0.16, 2.9, 0.35); _cres(c, 0.66, 0.13, 2.75, 0.10, (0.06, -0.30))

@tex("wind/slash_straight", "facing card, quick-draw line", (1024, 256))
def _(c): c.scale = c.W / 2; c.stroke(curve([(-0.95, -0.03), (0, 0.025), (0.95, 0.0)]), 0.085, (0.4, 1), (0.62, 0.45), dry=0.25); c.stroke(curve([(-0.6, 0.07), (0.7, 0.05)]), 0.014, (0.4, 1), (0.6, 0.5)); c.stroke(curve([(-0.35, -0.09), (0.85, -0.05)]), 0.018, (0.4, 1), (0.6, 0.5), dry=0.5)

@tex("wind/gust", "velocity card, speed lines around a dash")
def _(c):
    for i in range(17): y = c.rng.uniform(-0.8, 0.8); L = c.rng.uniform(0.5, 1.7); x = c.rng.uniform(-0.92, 0.92 - L); c.stroke(curve([(x, y), (x + L / 2, y + c.rng.uniform(-0.05, 0.05)), (x + L, y)]), c.rng.uniform(0.02, 0.09), (0.3, 1), (0.7, 0.35), dry=0.5)

@tex("wind/spiral", "upright card, updraft winding around a body")
def _(c):
    t = np.linspace(0, 1, 500)
    for k in range(2): a = t * TAU * 2.3 + k * PI; r = 0.25 + 0.60 * t; c.stroke(np.stack([r * np.cos(a), -0.86 + 1.55 * t + 0.16 * r * np.sin(a)], 1), 0.11, (0.3, 1), (0.4, 0.5), dry=0.55)

@tex("wind/wind_ribbon", "tiling ribbon, clean sword trail", (1024, 256), True)
def _(c): ribbon(c, [(0.52, 0.34, 0.2), (0.20, 0.22, 0.3), (-0.08, 0.14, 0.4), (-0.34, 0.09, 0.5), (-0.60, 0.05, 0.6)], (0.3, 1), 0.06, 0.45, 1)

@tex("wind/dust_curl", "upright card, dust curling off a step")
def _(c):
    for i in range(6): c.stroke(curl(-0.75 + 0.16 * i, -0.85, 0.5 + 0.1 * i, 1.5 - 0.14 * i, 3.6, 1.9), 0.13 - 0.01 * i, (0.2, 0.8), (0.35, 0.6), dry=0.65)


# ---------------------------------------------------------------- earth (8)

@tex("earth/crack_radial", "ground card, cracks under a slam")
def _(c):
    for a in uneven(c.rng, 8, loose=0.5): r = c.rng.uniform(0.60, 0.94); bolt(c, (0, 0), (r * math.cos(a), r * math.sin(a)), 0.11, 3, 0.10, (0.35, 1), 4, 0.45)

@tex("earth/crack_line", "ground card, a fissure running forward", (1024, 256))
def _(c): c.scale = c.W / 2; bolt(c, (-0.95, 0), (0.95, 0.02), 0.075, 9, 0.05, (0.35, 1), 6, 0.10)

@tex("earth/rock_face", "tiling face texture for rocks and mounds", (512, 512), True)
def _(c):
    c.over(np.full((c.H, c.W), 0.30, np.float32) + (noise2(c.rng, c.H, c.W, 5, 5, True).astype(np.float32) - 0.5) * 0.45, np.ones((c.H, c.W), np.float32))
    for i in range(30): x = c.rng.uniform(); y = c.rng.uniform(-1, 1); a = c.rng.uniform(-0.6, 0.6); L = c.rng.uniform(0.08, 0.3); c.stroke(curve([(x, y), (x + L * math.cos(a), y + 2 * L * math.sin(a))]), c.rng.uniform(0.05, 0.22), (0.35, 0.72), (0.3, 0.5), dry=0.75, alpha=0.7)
    for i in range(15): x = c.rng.uniform(); y = c.rng.uniform(-0.9, 0.9); c.stroke(jag(c.rng, (x, y), (x + c.rng.uniform(-0.3, 0.3), y + c.rng.uniform(-0.9, 0.9)), 0.2, 4), 0.05, (0.0, 0.05), (0.1, 0.4), dry=0.1)

@tex("earth/ember_cracks", "tiling glow mask for burning rock", (512, 512), True)
def _(c):
    for i in range(13): x = c.rng.uniform(); y = c.rng.uniform(-0.9, 0.9); c.stroke(jag(c.rng, (x, y), (x + c.rng.uniform(-0.4, 0.4), y + c.rng.uniform(-0.9, 0.9)), 0.22, 5), c.rng.uniform(0.025, 0.07), (0.4, 1), (0.15, 0.4), dry=0.3)

@tex("earth/rubble", "upright card, chips thrown from the ground")
def _(c):
    for i in range(20):
        a = c.rng.uniform(0.35, PI - 0.35); r = c.rng.uniform(0.45, 1.65); x, y = r * math.cos(a) * 0.65, -0.85 + r * math.sin(a); s = c.rng.uniform(0.07, 0.17) * (1.35 - r * 0.45); n = int(c.rng.integers(5, 7)); q = np.sort(np.arange(n) * TAU / n + c.rng.uniform(-0.35, 0.35, n)); P = [(x + s * math.cos(k) * c.rng.uniform(0.75, 1.15), y + s * math.sin(k) * 0.85) for k in q]; m = (x + s * 0.18, y - s * 0.12); [c.poly([P[j], P[(j + 1) % n], m], 0.30 + 0.55 * max(0, math.sin(q[j] - 0.4))) for j in range(n)]
    rays(c, 9, 0.2, 1.3, 0.05, PI * 0.8, PI * 0.1, (0, -0.9), (0.2, 0.7), 0.6)

@tex("earth/dust_ring", "ground card, dust pushed out by a landing")
def _(c):
    for a in uneven(c.rng, 30): r = c.rng.uniform(0.48, 0.60); c.stroke(curl(r * math.cos(a), r * math.sin(a), a + 0.3, c.rng.uniform(0.2, 0.42), 1.9, 1.4), c.rng.uniform(0.06, 0.15), (0.2, 0.75), (0.35, 0.6), dry=0.7)

@tex("earth/stone_spike", "upright card, rock tooth")
def _(c):
    crystal(c, 0.02, -0.94, 1.75, 0.66, -0.12, 0.42, 0.42); [c.stroke(curve([(x, y), (x + 0.12, y - 0.2)]), 0.05, (0.1, 0.35), dry=0.6) for x, y in c.rng.uniform((-0.2, -0.7), (0.15, 0.3), (7, 2))]

@tex("earth/scar", "ground card, gouge left by a blade", (1024, 256))
def _(c): c.scale = c.W / 2; c.stroke(curve([(-0.94, 0), (0, 0.03), (0.94, -0.01)]), 0.13, (0.08, 0.35), (0.4, 0.5), dry=0.45); c.stroke(curve([(-0.86, -0.015), (0, 0.01), (0.86, -0.02)]), 0.03, (0.6, 1), (0.4, 0.5), dry=0.5); [c.stroke(curve([(x, s * 0.03), (x + 0.07, s * c.rng.uniform(0.09, 0.17))]), 0.03, (0.2, 0.7), (0.2, 0.7), dry=0.5) for x in np.linspace(-0.7, 0.7, 13) + c.rng.uniform(-0.04, 0.04, 13) for s in (c.rng.choice([-1, 1]),)]


# ---------------------------------------------------------------- dark (8)

@tex("dark/ink_slash", "facing card, loaded ink cut with spatter")
def _(c): c.stroke(curve([(-0.92, -0.42), (-0.1, 0.16), (0.92, 0.36)]), 0.40, (0.06, 0.6), (0.35, 0.75), dry=0.68, core=0.5); flecks(c, 20, 0.2, 0.75, 0.035, (0.1, 0.6), (0.25, 0.2), span=2.2, start=-0.6)

@tex("dark/ink_splat", "billboard, ink thrown from a cut")
def _(c):
    x, y = c.grid(); f = np.hypot(x, y) / 0.34 + (noise2(c.rng, c.H, c.W, 9, 3) - 0.5) * 1.1; c.over(np.full_like(f, 0.10, np.float32), smooth(1.05, 0.95, f).astype(np.float32)); rays(c, 19, 0.24, 0.94, 0.12, tone=(0.05, 0.5), dry=0.3, long_every=4); flecks(c, 16, 0.5, 0.88, 0.05, (0.08, 0.5))

@tex("dark/tendril", "upright card, reaching shadow")
def _(c):
    for x, a, L, t, w in ((-0.25, 1.9, 1.9, -2.6, 0.24), (0.05, 1.4, 2.1, 2.4, 0.28), (0.30, 1.0, 1.4, 1.9, 0.18), (-0.45, 2.1, 1.1, -1.6, 0.13)): c.stroke(curl(x, -0.92, a, L, t, 1.8), w, (0.05, 0.65), (0.15, 0.85), (0.5, 1.0), dry=0.3, core=0.45)

@tex("dark/ink_ribbon", "tiling ribbon, ink trail behind a blade", (1024, 256), True)
def _(c): ribbon(c, [(0.05, 0.85, 0.7), (0.42, 0.22, 1.2), (-0.46, 0.26, 1.1), (0.72, 0.07, 1), (-0.74, 0.08, 1)], (0.05, 0.62), 0.13, 0.58)

@tex("dark/void_ring", "billboard, dark centre with a thin lit rim")
def _(c):
    x, y = c.grid(); c.over(np.full((c.H, c.W), 0.02, np.float32), smooth(0.64, 0.60, np.hypot(x, y)).astype(np.float32)); ring(c, 0.64, 0.075, 3, dry=0.45, gap=0.10, passes=3, drift=0.05)

@tex("dark/claw", "facing card, five hooked marks")
def _(c):
    for i, x in enumerate((-0.62, -0.32, 0.0, 0.32, 0.60)): c.stroke(curl(x - 0.2, 0.90 - 0.10 * abs(i - 2), -1.35, 1.65 - 0.22 * abs(i - 2), 0.7), 0.16 - 0.02 * abs(i - 2), (0.08, 0.85), (0.3, 0.7), dry=0.45, core=0.5)

@tex("dark/bloom", "ground card, shadow opening like a flower")
def _(c): [c.stroke(curl(0.05 * math.cos(a), 0.05 * math.sin(a), a, c.rng.uniform(0.7, 1.0), 1.5, 1.5), 0.22, (0.05, 0.6), (0.3, 0.7), dry=0.45, core=0.5) for a in uneven(c.rng, 12, loose=0.3)]

@tex("dark/curse_mark", "ground or facing sigil with torn edges")
def _(c):
    ring(c, 0.80, 0.07, 5, dry=0.6); ring(c, 0.44, 0.04, 3, dry=0.5, passes=1); [c.stroke(curve([(0.42 * math.cos(a), 0.42 * math.sin(a)), (0.62 * math.cos(a + 0.25), 0.62 * math.sin(a + 0.25)), (0.80 * math.cos(a), 0.80 * math.sin(a))]), 0.09, (0.2, 1), (0.3, 0.5), dry=0.45) for a in np.arange(5) * TAU / 5 + 0.3]; c.stroke(curl(-0.22, -0.18, 0.9, 0.95, 4.6, 1.3), 0.10, (0.3, 1), dry=0.4)


# ---------------------------------------------------------------- holy (7)

@tex("holy/halo", "ground or facing card, thin ring with ticks")
def _(c): ring(c, 0.70, 0.075, 3, dry=0.35, gap=0.07, passes=2, drift=0.03); ring(c, 0.56, 0.018, 4, passes=1); [c.stroke(curve([(0.79 * math.cos(a), 0.79 * math.sin(a)), ((0.93 if i % 3 == 0 else 0.86) * math.cos(a), (0.93 if i % 3 == 0 else 0.86) * math.sin(a))]), 0.028, (0.5, 1), (0.2, 0.6), dry=0.2) for i, a in enumerate(np.arange(24) * TAU / 24)]

@tex("holy/feather", "slow particle, one feather")
def _(c):
    s = curve([(-0.15, -0.90), (0.06, 0.0), (-0.06, 0.88)]); c.stroke(s, 0.035, (0.7, 1), (0.1, 0.5), dry=0.1)
    for i, k in enumerate(np.linspace(0.24, 0.98, 34)): p = s[int(k * 239)]; [c.stroke(curl(p[0], p[1] - 0.05, PI / 2 - sd * 0.62, 0.50 * math.sin(PI * k ** 0.8) + 0.08, sd * -0.45), 0.075, (0.40, 0.98), (0.1, 0.6), dry=0.45) for sd in (-1, 1) if c.rng.uniform() > 0.08]

@tex("holy/shaft", "upright card, soft light falling", (256, 1024))
def _(c):
    c.scale = c.H / 2; [c.stroke(curve([(x, 0.95), (x * 1.25, -0.95)]), w, (0.2, 0.9), (0.10, 0.85), dry=0.55, alpha=0.85) for x, w in ((0.0, 0.17), (-0.13, 0.05), (0.12, 0.07), (0.18, 0.02), (-0.19, 0.022))]

@tex("holy/sun_disc", "facing card, small sun with uneven rays")
def _(c):
    x, y = c.grid(); c.over((0.98 - 0.18 * smooth(0.0, 0.3, np.hypot(x, y))).astype(np.float32), smooth(0.30, 0.285, np.hypot(x, y) + (noise2(c.rng, c.H, c.W, 6, 2) - 0.5) * 0.03).astype(np.float32)); ring(c, 0.37, 0.028, 4, passes=1); rays(c, 26, 0.43, 0.95, 0.075, dry=0.35, long_every=3, taper=(0.25, 0.75), loose=0.5)

@tex("holy/glint", "billboard, one-frame shine on an edge")
def _(c): [c.stroke(curve([(-l * math.cos(a), -l * math.sin(a)), (l * math.cos(a), l * math.sin(a))]), w, (0.6, 1), (0.5, 0.5), (1.6, 1.6), dry=0.05) for a, l, w in ((0.0, 0.94, 0.06), (PI / 2, 0.60, 0.055), (0.62, 0.26, 0.04), (-0.62, 0.26, 0.04))]

@tex("holy/wing", "facing card, one wing of light")
def _(c): [c.stroke(curl(-0.75 + 0.015 * i, -0.55 + 0.03 * i, 1.35 - 0.085 * i, 1.95 - 0.10 * i, -1.35 + 0.05 * i, 1.4), 0.12, (0.35, 1), (0.2, 0.6), dry=0.4, core=0.4) for i in range(13)]

@tex("holy/cross_flare", "billboard, vertical flare for judgement or revive", (512, 1024))
def _(c): c.scale = c.H / 2; c.stroke(curve([(0, -0.95), (0, 0.95)]), 0.10, (0.5, 1), (0.6, 0.45), (1.3, 1.3), dry=0.15); c.stroke(curve([(-0.46, 0.25), (0.46, 0.25)]), 0.07, (0.5, 1), (0.5, 0.5), (1.4, 1.4), dry=0.15); rays(c, 12, 0.05, 0.28, 0.02, at=(0, 0.25))


# ---------------------------------------------------------------- arcane (8)

def _poly_lines(c, n, r, w, step=1, rot=PI / 2):
    P = [(r * math.cos(rot + TAU * i / n), r * math.sin(rot + TAU * i / n)) for i in range(n)]
    for i in range(n):
        a, b = np.array(P[i]), np.array(P[(i + step) % n]); d = b - a; c.stroke(curve([a - d * c.rng.uniform(0.02, 0.06), b + d * c.rng.uniform(0.01, 0.05)]), w, (0.45, 1), (0.12, 0.25), dry=0.35)

@tex("arcane/sigil_star", "ground card, hand-drawn star that snaps in first")
def _(c): _poly_lines(c, 7, 0.90, 0.045, 3); _poly_lines(c, 7, 0.90, 0.018, 2)

@tex("arcane/sigil_ring", "ground card, outer rings that arrive after the star")
def _(c): ring(c, 0.90, 0.045, 4, dry=0.4, gap=0.05, passes=1, drift=0.01); ring(c, 0.74, 0.02, 3, passes=1, drift=0.01); [c.stroke(curve([(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a + s), r1 * math.sin(a + s))]), 0.026, (0.5, 1), (0.2, 0.4), dry=0.2) for i, a in enumerate(np.arange(30) * TAU / 30) for r0, r1, s in ((0.78, 0.865 if i % 5 else 0.83, 0.03 * ((i % 3) - 1)),)]

@tex("arcane/sigil_core", "ground card, inner marks that spin the other way")
def _(c): ring(c, 0.60, 0.05, 3, dry=0.4, passes=1, drift=0.02); _poly_lines(c, 3, 0.58, 0.05); _poly_lines(c, 3, 0.58, 0.035, 1, -PI / 2); ring(c, 0.18, 0.035, 2, passes=1); rays(c, 12, 0.66, 0.92, 0.05, loose=0.2, long_every=2)

@tex("arcane/rune_band", "tiling strip of invented glyphs", (1024, 128), True)
def _(c):
    for i in range(16):
        x = (i + 0.5) / 16; pts = [(x + dx * 0.016, dy * 0.62) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]; k = c.rng.permutation(9)[:5]; [c.stroke(curve([pts[a], pts[b]]), 0.22, (0.5, 1), (0.15, 0.3), dry=0.25) for a, b in zip(k, k[1:])]

@tex("arcane/rune", "particle or card, single invented glyph")
def _(c): [c.stroke(curve(p), w, (0.4, 1), (0.15, 0.4), dry=0.4) for p, w in ((((-0.05, 0.88), (0.05, 0.1), (-0.04, -0.88)), 0.14), (((-0.58, 0.60), (-0.02, 0.28), (0.55, 0.64)), 0.12), (((-0.46, -0.12), (0.0, -0.34), (0.50, -0.06)), 0.10), (((0.30, -0.42), (0.52, -0.62), (0.34, -0.84)), 0.08), (((-0.62, 0.18), (-0.40, 0.06)), 0.07))]

@tex("arcane/orbit_strip", "tiling strip, energy band circling a body", (1024, 128), True)
def _(c): ribbon(c, [(0.0, 0.80, 0.4), (0.55, 0.20, 0.8), (-0.58, 0.16, 0.9)], (0.35, 1), 0.10, 0.42, 1); [c.stroke(curve([(x, y), (x + 0.08, y * 1.1)]), 0.09, (0.5, 1), (0.5, 0.4), dry=0.3) for x, y in c.rng.uniform((0, -0.9), (1, 0.9), (12, 2))]

@tex("arcane/plate", "facing card, hexagonal barrier piece")
def _(c): _poly_lines(c, 6, 0.90, 0.055); _poly_lines(c, 6, 0.72, 0.018); [c.stroke(curve([(x, -0.45), (x + 0.38, 0.45)]), w, (0.15, 0.6), (0.4, 0.5), dry=0.7, alpha=0.7) for x, w in ((-0.55, 0.10), (-0.32, 0.20), (0.05, 0.06))]

@tex("arcane/eye", "facing card, watching glyph")
def _(c): c.stroke(curve([(-0.92, 0), (-0.3, 0.46), (0.35, 0.44), (0.92, 0.02)]), 0.10, (0.35, 1), (0.3, 0.4), dry=0.4); c.stroke(curve([(-0.92, 0), (-0.35, -0.40), (0.3, -0.42), (0.92, 0.02)]), 0.07, (0.35, 1), (0.3, 0.4), dry=0.45); ring(c, 0.27, 0.05, 3, passes=2); c.stroke(curve([(0, 0.24), (0.01, -0.24)]), 0.13, (0.6, 1), (0.5, 0.5), dry=0.1); rays(c, 11, 0.62, 0.95, 0.04, PI * 0.8, PI * 0.1)


# ---------------------------------------------------------------- explosions (7)

@tex("explosions/rays", "billboard, first two frames of a blast")
def _(c): rays(c, 30, 0.10, 0.96, 0.13, long_every=3, dry=0.40)

@tex("explosions/ball", "billboard, painted blast body")
def _(c): cloud(c, [(0, -0.05, 0.40), (-0.40, 0.16, 0.28), (0.40, 0.08, 0.30), (0.08, 0.44, 0.27), (-0.20, -0.42, 0.24), (0.34, -0.36, 0.22)], body=(0.20, 0.60), rim=(0.62, 1.0), curls=6)

@tex("explosions/side", "velocity card, blast pushed one way")
def _(c): rays(c, 11, 0.1, 1.7, 0.07, 1.0, -0.5, (-0.88, 0), dry=0.55); cloud(c, [(0.30, 0.12, 0.34), (-0.05, -0.05, 0.26), (0.58, -0.16, 0.22), (-0.42, 0.0, 0.15)], 0.6, body=(0.2, 0.55), rim=(0.6, 1), curls=6)

@tex("explosions/ring", "ground card, pressure ring")
def _(c): ring(c, 0.70, 0.12, 5, dry=0.65, gap=0.15); rays(c, 40, 0.72, 0.96, 0.04, dry=0.5, long_every=3)

@tex("explosions/ground", "upright card, blast rising from the floor")
def _(c): rays(c, 15, 0.2, 1.75, 0.12, PI * 0.86, PI * 0.07, (0, -0.9), dry=0.5, long_every=3); cloud(c, [(0, -0.62, 0.26), (-0.36, -0.70, 0.18), (0.36, -0.70, 0.19), (-0.64, -0.80, 0.10), (0.66, -0.80, 0.11)], 1.6, body=(0.22, 0.6), rim=(0.6, 1), curls=6)

@tex("explosions/column", "upright card, tall rising blast", (512, 1024))
def _(c): c.scale = c.H / 2; cloud(c, [(0.02, 0.62, 0.22), (-0.20, 0.50, 0.14), (0.22, 0.54, 0.14), (0.02, 0.36, 0.16), (-0.02, 0.12, 0.13), (0.03, -0.12, 0.12), (-0.01, -0.36, 0.13), (0.0, -0.60, 0.15), (-0.18, -0.78, 0.13), (0.20, -0.79, 0.13)], 1.9, body=(0.16, 0.55), rim=(0.55, 1), curls=5, tear=0.55)

@tex("explosions/flash_petals", "billboard, wide tapered petals")
def _(c): rays(c, 9, 0.04, 0.95, 0.24, dry=0.22, long_every=2, taper=(0.3, 0.7), loose=0.5)


# ---------------------------------------------------------------- smoke (7)

@tex("smoke/puff_round", "billboard, base smoke mass")
def _(c): cloud(c, [(0, 0, 0.38), (-0.38, 0.16, 0.27), (0.38, 0.10, 0.28), (0.04, 0.42, 0.26), (-0.24, -0.36, 0.25), (0.28, -0.34, 0.23)], curls=6)

@tex("smoke/puff_torn", "billboard, second variant with open edges")
def _(c): cloud(c, [(-0.22, -0.08, 0.32), (0.22, 0.14, 0.30), (0.52, 0.40, 0.15), (-0.56, 0.24, 0.14), (0.20, -0.44, 0.16), (-0.10, 0.52, 0.13)], curls=6, tear=1.5)

@tex("smoke/curl", "upright card, one drawn curl")
def _(c): c.stroke(curl(-0.10, -0.92, 1.9, 2.9, -5.6, 2.3), 0.20, (0.15, 0.85), (0.4, 0.6), dry=0.55, core=0.4); c.stroke(curl(0.05, -0.92, 1.5, 2.0, 3.6, 2.0), 0.11, (0.15, 0.75), (0.4, 0.6), dry=0.6, core=0.4)

@tex("smoke/wisp", "upright card, thin rising line", (256, 1024))
def _(c):
    c.scale = c.H / 2; [c.stroke(curve([(x, -0.95), (x - 0.13 * s, -0.45), (x + 0.14 * s, 0.05), (x - 0.08 * s, 0.5), (x + 0.05 * s, h)]), w, (0.15, 0.85), (0.3, 0.7), dry=0.55) for x, w, h, s in ((0.0, 0.075, 0.94, 1), (0.04, 0.035, 0.6, -1), (-0.05, 0.02, 0.8, 0.7))]

@tex("smoke/trail", "tiling ribbon, smoke left by a projectile", (1024, 256), True)
def _(c):
    for i in range(30): x = i / 30; y = c.rng.uniform(-0.4, 0.4); r = c.rng.uniform(0.045, 0.085); s = c.rng.choice([-1, 1]); a = np.linspace(0, 4.2, 90); k = np.linspace(1, 0.35, 90); c.stroke(np.stack([x + r * k * np.cos(a), y + s * r * 5.5 * k * np.sin(a)], 1), c.rng.uniform(0.14, 0.36), (0.12, 0.8), (0.3, 0.6), dry=0.6)

@tex("smoke/ring", "ground or facing card, rolling smoke ring")
def _(c):
    for a in uneven(c.rng, 22, loose=0.4): r = 0.62; c.stroke(arc(r * math.cos(a), r * math.sin(a), c.rng.uniform(0.13, 0.22), a - 1.9, a + 1.6, 1, -0.4), c.rng.uniform(0.06, 0.11), (0.15, 0.8), (0.3, 0.6), dry=0.6)

@tex("smoke/steam", "upright card, light steam strokes")
def _(c):
    for x, h, lean, w in ((-0.55, 0.7, -0.10, 0.06), (-0.34, 1.35, 0.12, 0.11), (-0.05, 1.75, -0.08, 0.13), (0.16, 1.0, 0.16, 0.07), (0.38, 1.5, 0.05, 0.10), (0.60, 0.8, 0.12, 0.05)):
        k = c.rng.uniform(0.05, 0.16) * c.rng.choice([-1, 1]); y = -0.92 + c.rng.uniform(0, 0.12)
        c.stroke(curve([(x, y), (x + k, y + h * 0.3), (x + lean - k * c.rng.uniform(0.3, 1.2), y + h * 0.65), (x + lean * 1.8 + k * 0.6, y + h)]), w, (0.25, 0.85), (0.5, 0.5), dry=0.7)


# ---------------------------------------------------------------- particles (7)

@tex("particles/stroke", "velocity particle, the default spark", (256, 256))
def _(c): c.stroke(curve([(-0.94, 0), (0, 0.02), (0.94, 0)]), 0.17, (0.4, 1), (0.75, 0.25), dry=0.25)

@tex("particles/comet", "velocity particle, heavier head", (256, 256))
def _(c): c.stroke(curve([(-0.94, 0.03), (0, -0.02), (0.92, 0)]), 0.34, (0.3, 1), (0.92, 0.12), (1.3, 0.6), dry=0.42)

@tex("particles/needle", "velocity particle, hairline", (256, 256))
def _(c): c.stroke(curve([(-0.95, 0), (0.95, 0)]), 0.075, (0.6, 1), (0.6, 0.4), dry=0.05)

@tex("particles/petal", "slow particle, one petal", (256, 256))
def _(c): c.stroke(curve([(-0.80, -0.38), (0.0, 0.16), (0.82, 0.30)]), 0.66, (0.35, 1), (0.6, 0.5), dry=0.15, core=0.5); c.stroke(curve([(-0.75, -0.36), (0.0, 0.08), (0.6, 0.22)]), 0.05, (0.15, 0.3), (0.2, 0.7), dry=0.2)

@tex("particles/glitter", "twinkling particle", (256, 256))
def _(c): [c.stroke(curve([(-l * math.cos(a), -l * math.sin(a)), (l * math.cos(a), l * math.sin(a))]), 0.17, (0.6, 1), (0.5, 0.5), (1.5, 1.5), dry=0.0) for a, l in ((0, 0.92), (PI / 2, 0.92))]

@tex("particles/ash", "slow particle, torn flake", (256, 256))
def _(c):
    q = np.sort(c.rng.uniform(0, TAU, 9)); c.poly([(c.rng.uniform(0.35, 0.85) * math.cos(a), c.rng.uniform(0.3, 0.7) * math.sin(a)) for a in q], 0.42, hatch=0.3); c.stroke(curve([(-0.5, -0.1), (0.1, 0.14), (0.6, 0.05)]), 0.14, (0.6, 1), dry=0.6)

@tex("particles/bead", "small round particle with a hard edge", (256, 256))
def _(c): x, y = c.grid(); r = np.hypot(x, y); c.over((0.95 - 0.55 * smooth(-0.05, 0.06, np.hypot(x + 0.16, y - 0.18) - 0.50)).astype(np.float32), smooth(0.60, 0.54, r).astype(np.float32)); ring(c, 0.80, 0.05, 3, passes=1, dry=0.5)


# ---------------------------------------------------------------- output

def paint(job):
    name, out = job
    fn, _, (w, h), tile = RECIPES[name]
    c = Canvas(w, h, seed=sum(ord(ch) * (i + 7) for i, ch in enumerate(name)), tile_x=tile)
    fn(c)
    if not tile:
        c.warp(0.012, 5)
    path = Path(out) / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    im = c.image()
    if RECIPES[name][1].startswith("velocity"):
        im = im.transpose(Image.ROTATE_90)      # painted left to right, stored with the head pointing up
    im.save(path, optimize=True)
    a = np.asarray(im.getchannel(1), float) / 255
    return name, round(float((a > 0.25).mean()), 3)


def sheet(out, names, path, element, cell=150, cols=14):
    rows = -(-len(names) // cols)
    im = Image.new("RGB", (cols * cell, rows * (cell + 16)), (15, 17, 34))
    d, font = ImageDraw.Draw(im), ImageFont.load_default(size=10)
    for i, n in enumerate(names):
        t = Image.open(Path(out) / (n + ".png"))
        el = element or {"hits": "fire", "beams": "lightning", "explosions": "fire", "smoke": "ink", "particles": "holy"}.get(n.split("/")[0], n.split("/")[0])
        t = tint(t, ramp(ELEMENTS[el]))
        t.thumbnail((cell - 6, cell - 6), Image.LANCZOS)
        x, y = i % cols * cell, i // cols * (cell + 16)
        im.paste(t, (x + (cell - t.width) // 2, y + (cell - t.height) // 2), t)
        d.text((x + 4, y + cell), n.split("/")[1], fill=(190, 196, 220), font=font)
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--only", help="comma-separated names or categories")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--sheet", type=Path)
    ap.add_argument("--element", choices=sorted(ELEMENTS))
    a = ap.parse_args()
    want = a.only.split(",") if a.only else None
    names = [n for n in RECIPES if not want or n in want or n.split("/")[0] in want]
    if not names:
        raise SystemExit("nothing matches --only")
    with ProcessPoolExecutor(a.jobs) as pool:
        cover = dict(pool.map(paint, [(n, str(a.out)) for n in names]))
    if not want:
        index = {n: {"use": RECIPES[n][1], "size": list(RECIPES[n][2]), "tile_x": RECIPES[n][3], "coverage": cover[n]} for n in names}
        (a.out / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    if a.sheet:
        sheet(a.out, names, a.sheet, a.element)
    print(f"{len(names)} masters in {len({n.split('/')[0] for n in names})} categories -> {a.out}")


if __name__ == "__main__":
    main()
