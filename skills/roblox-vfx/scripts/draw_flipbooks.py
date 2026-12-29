#!/usr/bin/env python3
"""Draw animated masters stroke by stroke and pack them as flipbooks.

    python3 draw_flipbooks.py OUT_DIR [--only discharge,wings] [--jobs 4]

A simulation is good at gas and bad at design. Shapes that live from their outline are drawn here frame by frame with the
same brush as the still textures: lightning, cracks, rays, wings, crystals and cuts. Every element gets a body with its own
outline, so two moves can be told apart in black and white. Each sheet is one function of a canvas and a frame from 0 to
19. Three sheets hold it: NAME_hit has the first four frames and NAME_mid the four beats after them, both at 512 px, because
that is when the shape is large and everyone looks. NAME has the end at 256 px, when it is already falling apart.
"""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from brush import Canvas, arc, curl, jag, noise1, smooth
from sim_flipbooks import END, HIT, MID, pack

TAU, LAST = math.tau, 19
SHEETS = {}


def sheet(name, use):
    def wrap(fn):
        SHEETS[name] = (fn, use)
        return fn
    return wrap


def out(f, start=0.60, speed=0.95):
    """Large on the first frame, full after three."""
    return 1 - (1 - start) * math.exp(-f * speed)


def past(f, a, b):
    return float(np.clip((f - a) / (b - a), 0, 1))


def way(a):
    return np.array([math.cos(a), math.sin(a)])


def facets(c, root, a, length, half, tones, seed, edge=0.012, foot=0.30, belly=0.66):
    """A crystal seen from the side: narrow foot, wide shoulder, sharp tip, three planes and pale edges."""
    d, n = way(a), way(a + math.pi / 2)
    at = lambda t, s: root + d * length * t + n * half * s
    r = np.random.default_rng(seed)
    m, k = r.uniform(-0.35, 0.35), belly + r.uniform(-0.08, 0.08)
    tip, l, r_, fl, fr, ml, mf = at(1, 0), at(k, 1), at(k - 0.07, -1), at(0, foot), at(0, -foot), at(k + 0.05, m), at(0, m * foot)
    c.poly([fl, l, tip, ml, mf], tones[0])
    c.poly([mf, ml, tip, r_, fr], tones[1])
    c.poly([ml, at(k - 0.30, m + 0.24), at(k - 0.30, m - 0.18)], tones[2])
    for p, w in (([l, tip], 1.0), ([r_, tip], 1.0), ([mf, ml, tip], 0.8), ([fl, l], 0.7), ([fr, r_], 0.7)):
        for q0, q1 in zip(p, p[1:]):
            c.stroke(np.linspace(q0, q1, 12), edge * w, (0.80, 1.0), (0.05, 0.15), dry=0.0, edge=0.3)


# ---------------------------------------------------------------- lightning

@sheet("discharge", "upright card, lightning that leaps out of the ground in a jagged fan and jumps to new paths")
def _(c, f):
    k, r = f / LAST, np.random.default_rng(700 + int(f if f < 2 else 2 + (f - 2) // 2))
    root, live = np.array([0.0, -0.93]), (1 - k) ** 0.7
    n = max(2, round(13 * live))
    fan = np.linspace(-1.36, 1.36, n) + r.uniform(-0.08, 0.08, n) if n > 2 else r.uniform(-1.0, 1.0, n)
    paths = []
    for i, a in enumerate(fan):
        reach = out(f, 0.78) * (1.86 - 0.66 * abs(a) ** 1.2) * r.uniform(0.66, 1.0)
        tip = root + reach * np.array([math.sin(a), math.cos(a)])
        tip = np.clip(tip, -0.95, 0.95)
        p = jag(r, root + [r.uniform(-0.05, 0.05), 0], tip, 0.31, 4)
        paths.append((p, 0.066 * (0.55 + 0.45 * live) * r.uniform(0.7, 1.15), 0))
        for _ in range(3):
            q = p[int(len(p) * r.uniform(0.25, 0.85))]
            b = a + r.choice([-1, 1]) * r.uniform(0.45, 1.1)
            e = np.clip(q + r.uniform(0.18, 0.46) * reach * 0.6 * np.array([math.sin(b), math.cos(b)]), -0.96, 0.96)
            paths.append((jag(r, q, e, 0.30, 3), 0.028 * (0.5 + 0.5 * live), 1))
    for s in (-1, 1):
        paths.append((jag(r, root, (s * 0.94 * out(f, 0.6), -0.90 + r.uniform(0, 0.05)), 0.10, 5), 0.050 * live + 0.012, 0))
    for p, w, thin in paths:
        c.stroke(p, w * 3.6, (0.04, 0.34), (0.10, 0.75), dry=0.25, alpha=0.80 * live ** 0.5, edge=0.8)
    for p, w, thin in paths:
        c.stroke(p, w, (0.42 if thin else 0.62, 1.0), (0.04, 0.70), dry=0.05 + 0.5 * k, edge=0.25)
    for i in range(round(10 * live)):
        a = r.uniform(-1.4, 1.4)
        c.stroke(np.linspace(root, root + 0.42 * r.uniform(0.5, 1) * np.array([math.sin(a), math.cos(a)]), 20), 0.055, (0.7, 1), (0.05, 0.9), dry=0.1)


# ---------------------------------------------------------------- broken space

def panes():
    """Cells between uneven spokes and rings, like glass hit by a stone."""
    r = np.random.default_rng(31)
    n = 13
    spokes = np.sort((np.arange(n) + r.uniform(-0.30, 0.30, n)) / n * TAU)
    rings = [0.05, 0.19, 0.36, 0.56, 0.76, 0.97]
    node = np.array([[rad * r.uniform(0.86, 1.12) * way(a + r.uniform(-0.07, 0.07)) for a in spokes] for rad in rings])
    cells = []
    for i in range(len(rings) - 1):
        for j in range(n):
            q = [node[i][j], node[i][(j + 1) % n], node[i + 1][(j + 1) % n], node[i + 1][j]]
            if i == len(rings) - 2 and r.random() < 0.34:
                continue            # a ragged outline
            for tri in ([q] if r.random() < 0.35 else [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]):
                p = np.array(tri)
                cells.append((p, i, r.uniform(0, 1), r.uniform(-1, 1), r.uniform(0.6, 1.4)))
    return cells


@sheet("fracture", "billboard, air that breaks like glass: cracks race out, panes come loose, fall and leave a hole")
def _(c, f):
    front = [0.42, 0.72, 0.96, 1.2][min(int(f), 3)]
    for p, ring, tone, turn, pace in panes():
        mid = p.mean(0)
        if np.hypot(*mid) > front:
            continue
        s = past(f, 4 + ring * 0.9, 19 + ring)     # the middle lets go first
        d = mid / max(np.hypot(*mid), 1e-6)
        size = max(0.0, 1 - 0.07 - 1.15 * s * pace * 0.8)
        if size < 0.05:
            continue
        a = turn * s * 2.6
        rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        q = (p - mid) @ rot.T * size + mid + d * (0.30 * s * pace) + np.array([0, -0.55 * s * s * pace])
        q = q * 0.80
        flash = max(0.0, 1 - f / 3.0)
        t = 0.05 + 0.42 * tone ** 1.6 + 0.35 * flash * tone
        c.poly(q, t, hatch=0.10)
        g = q.mean(0)
        c.poly((q - g) * 0.62 + g + np.array([-0.02, 0.025]) * size, min(1, t * 1.7 + 0.04), alpha=0.75, hatch=0.10)
        for i in range(len(q)):
            c.stroke(np.linspace(q[i], q[(i + 1) % len(q)], 8), 0.0115 * (1.0 - 0.45 * s) * (1.5 if ring < 2 else 1.0), (0.72, 1.0), (0.10, 0.2), dry=0.0, edge=0.3, seed=int(tone * 1e6) + i)
    if f < 9:
        r = np.random.default_rng(77)
        for a in r.uniform(0, TAU, 9):
            c.stroke(jag(r, 0.04 * way(a), min(0.86, front * 0.9) * way(a + r.uniform(-0.1, 0.1)), 0.07, 4), 0.030 * (1 - f / 9), (0.8, 1.0), (0.05, 0.8), dry=0.0)


# ---------------------------------------------------------------- holy

@sheet("glory", "billboard, strict star of straight rays with drawn rings, stands for order and light")
def _(c, f):
    k, o, thin = f / LAST, out(f), 1 - 0.80 * past(f, 5, 19)
    hollow = 0.62 * past(f, 6, 19)
    for n, turn, r1, w, tone in ((16, 0.5, 0.60, 0.030, (0.15, 0.62)), (8, 0.5, 0.78, 0.055, (0.22, 0.85)), (8, 0.0, 0.97, 0.085, (0.32, 0.86))):
        for i in range(n):
            a = (i + turn) / n * TAU + math.pi / 2
            a_, b_ = max(0.10, hollow * r1 / 0.97) * o, r1 * o * (0.94 + 0.06 * (int(f) % 2))
            if b_ - a_ > 0.05:
                c.stroke(np.linspace(a_ * way(a), b_ * way(a), 60), w * thin, tone, (0.18, 0.95), (0.8, 1.2), dry=0.04 + 0.35 * k, core=0.0, seed=n * 7 + int(turn * 2))
    for r0, w, parts, spin in ((0.24, 0.020, 1, 0), (0.46, 0.026, 16, 0.05), (0.70, 0.014, 1, 0), (0.75, 0.030, 24, -0.04)):
        r_ = r0 * (0.72 + 0.28 * o + 0.16 * k)
        gap = 0.0 if parts == 1 and f < 8 else 0.28 + 0.6 * past(f, 8, 19)
        for i in range(max(parts, 12)):
            m = max(parts, 12)
            a = (i + 0.5) / m * TAU + spin * f
            h = TAU / m / 2 * (1 - gap)
            if h > 0.01:
                c.stroke(arc(0, 0, r_, a - h, a + h, n=40), w * (1 - 0.55 * k), (0.56, 0.80), (0.08, 0.08), dry=0.0, edge=0.2, seed=5)
    for i in range(8):            # diamonds where the long rays meet the outer ring
        a = i / 8 * TAU + math.pi / 2
        m, s = 0.72 * (0.72 + 0.28 * o + 0.16 * k) * way(a), 0.048 * thin
        c.poly([m + s * 1.7 * way(a), m + s * way(a + math.pi / 2), m - s * 1.7 * way(a), m - s * way(a + math.pi / 2)], 0.80, hatch=0.03)


@sheet("wings", "upright or facing card, pair of wings that opens in four frames, sways and loses its feathers from the tips")
def _(c, f):
    o = [0.18, 0.58, 0.86, 1.02, 1.0, 0.96][min(int(f), 5)] + 0.025 * math.sin(f * 0.7)
    mix = lambda a, b: math.radians(a + (b - a) * o)
    gone = lambda q: past(f, 7 + 7 * q, 13 + 7 * q)         # q is 0 at the tip and 1 at the body
    for side in (-1, 1):
        flip = np.array([side, 1.0])
        p0 = np.array([0.045, -0.36])
        p1 = p0 + 0.34 * way(mix(86, 60))
        p2 = p1 + 0.29 * way(mix(90, 14))
        rows = []
        for i in range(10):
            q = i / 9
            rows.append((p2 + (p1 - p2) * q, mix(89 - 4 * q, 12 - 62 * q), 0.50 - 0.06 * q, q * 0.55, i))
        for i in range(9):
            q = i / 8
            rows.append((p1 + (p0 - p1) * q, mix(84 - 10 * q, -54 - 30 * q), 0.42 - 0.17 * q, 0.55 + q * 0.45, 20 + i))
        for layer, (scale, width, tone) in enumerate(((1.0, 0.090, (0.06, 0.66)), (0.56, 0.075, (0.20, 0.86)), (0.30, 0.062, (0.42, 1.0)))):
            for at, a, length, q, i in reversed(rows):
                s = gone(q)
                if s >= 1:
                    continue
                away = way(a) * 0.30 * s + np.array([0.04 * math.sin(i * 2.1), 0.10]) * s
                p = (curl(*(at + away), a + 0.10, length * scale, -0.42 - 0.5 * s, 1.4, 60) * flip + [0, 0.10]) * 0.93
                c.stroke(p, width * (1 - 0.55 * s), tone, (0.16, 0.30), (0.7, 0.8), dry=0.30 + 0.75 * s, core=0.35 * side, alpha=1 - 0.5 * s, seed=100 + i + layer * 40)
                if layer == 0 and s < 0.7:
                    c.stroke(p, 0.012, (0.8, 1.0), (0.05, 0.7), dry=0.0, seed=3)
        bone = np.concatenate([np.linspace(p0, p1, 30), np.linspace(p1, p2, 30)[1:]]) * flip * 0.93 + [0, 0.093]
        if f < 15:
            c.stroke(bone, 0.060 * (1 - past(f, 10, 16)), (0.75, 1.0), (0.10, 0.45), dry=0.1, seed=9)


# ---------------------------------------------------------------- ice

@sheet("ice_bloom", "upright card, crystals that stab out of one point in three waves and lean to the right, hold, then break from the tips")
def _(c, f):
    r = np.random.default_rng(57)
    root, spikes = np.array([0.0, -0.94]), []
    for wave, (n, lo, hi, half, shade) in enumerate(((9, 0.95, 1.62, 0.100, 0.55), (8, 1.05, 1.80, 0.115, 0.85), (7, 0.45, 0.85, 0.095, 1.10))):
        for i in range(n):
            a = -1.42 + 2.84 * (i + 0.5 * (wave == 1) + r.uniform(0.15, 0.55)) / n
            a = float(np.clip(a, -1.46, 1.46))
            away = max(0.0, math.cos(0.8 * (a - 0.42)))       # it leans to the right, away from the caster: an even fan reads as a splash
            size = (lo * (0.72 + 0.34 * math.sin(a)) + (hi - lo) * away ** 1.6) * r.uniform(0.72, 1.0)
            spikes.append((wave, a, min(size, 0.93 / max(abs(math.sin(a)), 0.5), 1.84 / max(math.cos(a), 0.5)), half * r.uniform(0.7, 1.2), shade, r.uniform(0, 1), r.integers(1e6)))
    for wave, a, length, half, shade, luck, seed in spikes:
        age = f - [0, 0, 2][wave] - (1 if luck > 0.7 else 0)
        if age < 0:
            continue
        g = [0.66, 1.07, 1.02, 1.0][min(int(age), 3)]
        tones = [min(1, t * shade) for t in (0.13 + 0.10 * luck, 0.42 + 0.16 * luck, 0.80)]
        if f < 2:
            tones = [min(1, t + 0.30) for t in tones]
        b = past(f, 7 + 3.5 * luck, 15 + 4 * luck)
        angle = math.pi / 2 - a
        if b == 0:
            facets(c, root, angle, length * g, half, tones, seed)
            continue
        for j, (t0, t1) in enumerate(((0.10, 0.40), (0.40, 0.66), (0.66, 1.0))):      # pieces, the outer ones leave first
            s = float(np.clip(b * 1.5 - (2 - j) * 0.22, 0, 1))
            size = (1 - s) ** 0.7
            if size < 0.08:
                continue
            q = np.random.default_rng(seed + j)
            mid = root + way(angle) * length * (t0 + 0.05) + way(angle) * 0.40 * s + np.array([q.uniform(-0.12, 0.12), -0.45 * s]) * s
            facets(c, np.clip(mid, -0.93, 0.93), angle + q.uniform(-1.6, 1.6) * s, length * (t1 - t0) * size, half * size * (1.0 if j < 2 else 0.9), tones, seed + j, foot=0.75 if j else 0.45, belly=0.55)
    q = np.random.default_rng(91)
    for i in range(46):
        a, v, w = q.uniform(-1.45, 1.45), q.uniform(0.7, 1.7), q.uniform(0.010, 0.026)
        t = out(f, 0.45, 0.35)
        p = root + v * t * np.array([math.sin(a), math.cos(a)]) - np.array([0, 0.5 * (f / LAST) ** 2])
        if abs(p[0]) < 0.94 and -0.94 < p[1] < 0.94 and f < 9 + 10 * q.random():
            c.poly([p + w * way(a + j * TAU / 4) * (1.8 if j % 2 else 1) for j in range(4)], q.uniform(0.6, 1), hatch=0.02)


# ---------------------------------------------------------------- wind

@sheet("wind_cut", "facing card, gust that cuts across from left to right: long bent lines that roll up at their ends")
def _(c, f):
    r = np.random.default_rng(63)
    for i in range(6):
        y0, lag = (-0.06, 0.46, -0.50, 0.22, 0.74, -0.80)[i], (0, 0.5, 0.3, 0.9, 1.1, 1.3)[i]
        head, tail = past(f + 1.8 - lag, 0, 3.0) ** 0.7, past(f, 6 + lag * 0.8, 18.5 + lag)
        end, amp, up = r.uniform(0.30, 0.74), r.uniform(0.05, 0.14), 1 if y0 > -0.05 else -1
        x = np.linspace(-0.94 + 0.25 * r.random(), end, 200)
        y = y0 * (0.45 + 0.55 * np.linspace(0, 1, 200) ** 1.3) + amp * np.sin(x * 3.4 + i)
        d = math.atan2(y[-1] - y[-2], x[-1] - x[-2])
        coil, t = (0.95, 0.30, 0.34, 0.62, 0.26, 0.24)[i], np.linspace(0, 1, 160)
        turn = d + up * (6.4 if i in (0, 3) else 1.1) * t ** 0.85         # two of them wind into a spiral, the others only bend away
        step = coil / 160 * (1 - 0.72 * t)
        roll = np.stack([x[-1] + np.cumsum(np.cos(turn) * step), y[-1] + np.cumsum(np.sin(turn) * step)], 1)
        p = np.concatenate([np.stack([x, y], 1), roll])
        a, b = int(len(p) * tail), int(len(p) * head)
        if b - a < 12:
            continue
        thin, big = 1 - 0.6 * past(f, 5, 18), (1.25, 0.70, 0.60, 0.45, 0.40, 0.35)[i]
        q = p[a:b]
        d = np.gradient(q, axis=0)
        side = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
        along = np.linspace(tail, head, len(q))
        open_ = np.sin(math.pi * np.clip(along / 0.80, 0, 1)) ** 0.8          # hairs spread in the middle and meet in the coil
        c.stroke(q, 0.15 * big * thin, (0.0, 0.34), (0.45, 0.55), dry=1.0, bristle=2.4, alpha=0.8, seed=40 + i)
        for h in range(3 + round(5 * big)):
            off = r.uniform(-0.085, 0.085) * big
            x0, x1 = int(len(q) * r.uniform(0, 0.30)), int(len(q) * r.uniform(0.72, 1.0)) if h else len(q)
            if x1 - x0 > 10:
                c.stroke((q + side * (off * open_)[:, None] * (1 if h else 0))[x0:x1], (0.036 * big + 0.004 if h == 0 else r.uniform(0.006, 0.017)) * thin, (0.55, 1.0) if h < 3 else (0.25, 0.75), (0.55, 0.50), (1.1, 1.3), dry=0.05 + 0.5 * past(f, 6, 18), seed=60 + i * 9 + h)


@sheet("gust_bloom", "billboard or ground card, pinwheel of air hooks thrown off from the middle")
def _(c, f):
    r = np.random.default_rng(83)
    o, k = out(f, 0.50, 0.8), f / LAST
    for layer, (n, length, w, tone) in enumerate(((7, 1.35, 0.230, (0.0, 0.42)), (6, 1.50, 0.060, (0.40, 1.0)), (19, 1.25, 0.018, (0.45, 1.0)))):
        for i in range(n):
            j = r.uniform(-0.16, 0.16)
            a = (i + j + 0.35 * layer) / n * TAU - f * (0.055 + 0.02 * layer)
            start = (0.07 + 0.36 * past(f, 2, 19) + 0.06 * r.random()) * way(a)
            p = curl(*start, a + 0.35, length * o * r.uniform(0.55, 1.0) * (1 - 0.35 * k), 1.9 + 1.5 * r.random(), 1.9, 160) * 0.86
            c.stroke(p, w * (1 - 0.72 * k) * r.uniform(0.7, 1.15), tone, (0.60, 0.34), (1.0, 0.9), dry=(0.80, 0.35, 0.10)[layer] + 0.6 * past(f, 4, 19), bristle=1.8, core=0.45, seed=200 + layer * 20 + i)


@sheet("wind_orbit", "upright card, separate lines of wind that race around a body at different heights")
def _(c, f):
    r = np.random.default_rng(97)
    rows = [(-0.66 + 1.36 * i / 12 + r.uniform(-0.04, 0.04), r.uniform(0.52, 0.95), r.uniform(0, TAU), r.uniform(0.75, 1.15), r.uniform(-0.16, 0.16), r.uniform(1.7, 3.0)) for i in range(13)]
    k, o = f / LAST, out(f, 0.62)
    for front in (False, True):
        for i, (y, rx, a0, pace, tilt, span) in enumerate(rows):
            head = a0 + pace * (f + 1) * 0.95
            t = np.linspace(head - span * (1 - 0.65 * past(f, 6, 19)) * min(1, 0.45 + 0.3 * f), head, 200)
            x, z = rx * o * (1 + 0.10 * k) * np.cos(t), np.sin(t)
            p = np.stack([x, y + z * rx * 0.20 + tilt * x], 1)
            w = (0.080 if i % 4 == 0 else 0.034) * (1 - 0.70 * past(f, 5, 19))
            near = z < 0
            for run in np.split(np.arange(200), np.nonzero(np.diff(near))[0] + 1):
                if len(run) > 6 and near[run[0]] == front:
                    c.stroke(p[run], w * (1.0 if front else 0.6), (0.45, 1.0) if front else (0.05, 0.42), (0.35 if run[0] == 0 else 0.03, 0.10 if run[-1] == 199 else 0.03), dry=0.10 + 0.6 * past(f, 5, 19), seed=300 + i)


# ---------------------------------------------------------------- blade

@sheet("ink_cut", "facing card, one straight cut in dry ink that opens into a black gap, left to right")
def _(c, f):
    r = np.random.default_rng(113)
    head, k, left = (0.72, 1.0, 1.0)[min(int(f), 2)], f / LAST, 1 - 0.94 * past(f, 11, 19)
    x = np.linspace(-0.97, -0.97 + 1.94 * head, 300)
    bow = lambda q: 0.09 * np.cos(q * 1.45)
    gap = 0.060 * past(f, 3, 9) * (1 - past(f, 13, 19)) ** 0.8
    lens = np.clip(1 - (x / 0.96) ** 2, 0, 1) ** 0.6
    for s, seed in ((1, 21), (-1, 22)):          # two lips that part
        y = bow(x) + s * (gap * lens + 0.030)
        c.stroke(np.stack([x, y + s * 0.045], 1), 0.190 * (1 - 0.45 * k) * left, (0.0, 0.55), (0.30, 0.55), dry=0.85 + 0.5 * k, bristle=2.2, seed=seed)
        c.stroke(np.stack([x, y], 1), 0.034 * (1 - 0.6 * k) * left, (0.82, 1.0), (0.22, 0.45), dry=0.05 + 0.6 * past(f, 8, 19), seed=seed + 4)
    if gap > 0.004:
        c.poly(np.concatenate([np.stack([x, bow(x) + gap * lens], 1), np.stack([x, bow(x) - gap * lens], 1)[::-1]]), 0.0, hatch=0.0)
    if f < 3:
        c.stroke(np.stack([x, bow(x)], 1), 0.052 - 0.010 * f, (0.95, 1.0), (0.22, 0.30), dry=0.0, seed=1)
    for i in range(54):          # drops thrown along the stroke
        u, side, v, w = r.uniform(-0.8, 1.0), r.choice([-1, 1]), r.uniform(0.10, 0.60), r.uniform(0.008, 0.030)
        if u > -1 + 2 * head or f > 8 + 11 * r.random():
            continue
        t = out(f, 0.35, 0.30)
        a = side * (1.1 - 0.5 * r.random())
        p = np.array([u * 0.93, bow(u)]) + v * t * way(a)
        q = p + w * 3.4 * way(a)
        if max(abs(q[0]), abs(q[1])) < 0.95:
            c.stroke(np.linspace(p, q, 10), w * (1.5 - k), (0.25, 0.95), (0.5, 0.6), dry=0.0, seed=2)


# ---------------------------------------------------------------- pack

def one(job):
    name, f, size = job
    c = Canvas(size, size, seed=int(f * 10), ss=2)
    SHEETS[name][0](c, f)
    return c.v[::-1], np.clip(c.a[::-1], 0, 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(SHEETS)
    unknown = [n for n in names if n not in SHEETS]
    if unknown:
        raise SystemExit("unknown sheet: " + ", ".join(unknown))
    a.out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(a.jobs) as pool:
        for n in names:
            for part, times, grid in (("_hit", HIT, 2), ("_mid", MID, 2), ("", END, 4)):
                pack(list(pool.map(one, [(n, f, 1024 // grid) for f in times])), grid, 0.4 if part else 0.75).save(a.out / f"{n}{part}.png", optimize=True)
            print("drew", n, flush=True)


if __name__ == "__main__":
    main()
