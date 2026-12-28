"""A small paint engine: tapered dry-brush strokes, faceted shapes and curling masses on one greyscale canvas.

Value is painted from dark edge to pale core. Colour comes later through a gradient map, so one master serves
every element. Needs numpy and Pillow only.
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

TAU = math.tau


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def noise1(rng, n, cells, periodic=False):
    """Smooth 1D noise in 0..1 with about `cells` bumps over n samples."""
    k = max(2, int(cells) + 1)
    g = rng.random(k + 3)
    if periodic:
        g[k - 1:] = g[: len(g) - k + 1]
    x = np.linspace(0, k - 1, n)
    i = np.minimum(x.astype(int), k)
    f = x - i
    f = f * f * (3 - 2 * f)
    return g[i] * (1 - f) + g[i + 1] * f


def noise2(rng, h, w, cells, octaves=3, tile_x=False):
    """Value noise in 0..1. With tile_x the left and right edges match."""
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cells * 2 ** o))
        ch = max(2, int(round(c * h / w)))
        g = rng.random((ch + 2, c + 1))
        g[:, -1] = g[:, 0] if tile_x else g[:, -1]
        y, x = np.linspace(0, ch, h, endpoint=False), np.linspace(0, c, w, endpoint=False)
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = y - yi, x - xi
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
        a = g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx
        b = g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx
        out += amp * (a * (1 - fy) + b * fy)
        total += amp
        amp *= 0.5
    return out / total


# ---------------------------------------------------------------- paths, in units where the canvas spans -1..1

def curve(points, n=240):
    """Catmull-Rom through the points, resampled to even arc length."""
    p = np.asarray(points, float)
    if len(p) == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return even(np.vstack(out + [p[-1:]]), n)


def even(p, n):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)


def arc(cx, cy, r, a0, a1, squash=1.0, grow=0.0, n=240):
    """Arc from a0 to a1. `grow` opens the radius along the way, so ends never meet like a stamped circle."""
    a = np.linspace(a0, a1, n)
    rr = r * (1 + grow * np.linspace(-0.5, 0.5, n))
    return np.stack([cx + rr * np.cos(a), cy + rr * np.sin(a) * squash], 1)


def curl(x, y, angle, length, turn, tight=1.6, n=240):
    """A stroke that starts straight and curls up at its end, like a flame tip or a wave lip."""
    t = np.linspace(0, 1, n)
    a = angle + turn * t ** tight
    d = np.stack([np.cos(a), np.sin(a)], 1) * length / n
    return np.array([x, y]) + np.cumsum(d, 0)


def jag(rng, a, b, rough=0.22, levels=5):
    """Lightning path by midpoint displacement."""
    p = np.array([a, b], float)
    amp = rough
    for _ in range(levels):
        m = (p[:-1] + p[1:]) / 2
        d = p[1:] - p[:-1]
        perp = np.stack([-d[:, 1], d[:, 0]], 1)
        m = m + perp * rng.uniform(-1, 1, (len(m), 1)) * amp
        q = np.empty((len(p) + len(m), 2))
        q[0::2], q[1::2] = p, m
        p = q
        amp *= 0.92
    return p


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w=512, h=512, seed=0, ss=2, tile_x=False):
        self.w, self.h, self.ss, self.tile = w, h, ss, tile_x
        self.W, self.H = w * ss, h * ss
        self.rng = np.random.default_rng(seed)
        self.v = np.zeros((self.H, self.W), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)
        self.scale = min(self.W, self.H) / 2 if not tile_x else self.H / 2

    def px(self, p):
        """-1..1 to pixels. Tiling canvases use x in 0..1 across the width and y in -1..1."""
        p = np.asarray(p, float)
        if self.tile:
            return np.stack([p[..., 0] * self.W, (1 - p[..., 1]) * self.H / 2], -1)
        return np.stack([self.W / 2 + p[..., 0] * self.scale, self.H / 2 - p[..., 1] * self.scale], -1)

    def over(self, val, alpha, y0=0, x0=0, mode="over"):
        h, w = val.shape
        A, V = self.a[y0:y0 + h, x0:x0 + w], self.v[y0:y0 + h, x0:x0 + w]
        if mode == "erase":
            A *= 1 - alpha
            return
        if mode == "light":
            val = np.maximum(val, V * (A > 0.02))
        out = alpha + A * (1 - alpha)
        V[:] = np.where(out > 1e-4, (val * alpha + V * A * (1 - alpha)) / np.maximum(out, 1e-4), V)
        A[:] = out

    def stroke(self, path, width, tone=(0.32, 1.0), taper=(0.25, 0.6), power=(0.8, 1.0), dry=0.35, core=0.0, bristle=1.0,
               alpha=1.0, wobble=0.0, clip=None, mode="over", edge=0.10, seed=None):
        """One brush stroke.

        width   full width at the belly, in canvas units (2.0 is the whole canvas)
        taper   share of the length spent thinning at the start and at the end
        dry     how far the bristles split near the tail, 0 for a loaded brush
        core    where the pale ridge sits across the stroke, -1..1
        """
        rng = self.rng if seed is None else np.random.default_rng(seed)
        p = np.asarray(path, float)
        n0 = len(p)
        if wobble:
            t0 = np.linspace(0, 1, n0)
            d = np.gradient(p, axis=0)
            nrm = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
            p = p + nrm * ((noise1(rng, n0, 5) - 0.5) * 2 * wobble * np.sin(math.pi * t0))[:, None]
        q = self.px(p)
        length = np.hypot(*np.diff(q, axis=0).T).sum()
        if length < 2:
            return
        nt = int(np.clip(length / 0.7, 8, 9000))
        q = even(q, nt)
        t = np.linspace(0, 1, nt)
        a, b = max(taper[0], 1e-3), max(taper[1], 1e-3)
        prof = np.sin(math.pi / 2 * np.minimum(1, t / a)) ** power[0] * np.sin(math.pi / 2 * np.minimum(1, (1 - t) / b)) ** power[1]
        half = width / 2 * (self.scale if not self.tile else self.H / 2)
        nv = int(np.clip(half * 2 / 0.7, 4, 900))
        v = np.linspace(-1, 1, nv)
        d = np.gradient(q, axis=0)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
        # Bristles are noise across the stroke that drifts slowly along it.
        hairs = np.clip(half * 2 / (3.2 * self.ss) * bristle, 4, 90)
        br = noise1(rng, 2048, hairs * 2.2) * 0.62 + noise1(rng, 2048, hairs * 0.55) * 0.38
        shift = (noise1(rng, nt, 3) - 0.5) * 0.12
        idx = np.clip(((v[None] * 0.42 + 0.5 + shift[:, None]) * 2047), 0, 2047).astype(int)
        B = br[idx] * 0.75 + 0.25 * noise1(rng, nt, max(4, length / (26 * self.ss)))[:, None]
        body = 1 - np.abs(v - core * 0.6)[None] ** 1.8
        thr = 0.06 + dry * (0.20 + 0.80 * smooth(0.15, 1.0, t))[:, None]
        al = smooth(thr - 0.05, thr + 0.07, B * 0.86 + body * 0.20 + 0.02) * smooth(0, edge, 1 - np.abs(v))[None]
        ridge = np.clip(1 - np.abs(v - core) / (1.02 + abs(core)), 0, 1)[None] ** 0.9
        val = tone[0] + (tone[1] - tone[0]) * np.clip(ridge * 1.05 + (B - 0.5) * 0.75 + 0.04 - 0.30 * smooth(0.35, 1.0, t)[:, None], 0, 1)
        # Quarter-step values keep the painted, cel-like read without hard banding.
        val = val * 0.60 + 0.40 * (np.floor(val * 5 + 0.5) / 5)
        X = q[:, 0:1] + nrm[:, 0:1] * v[None] * half * prof[:, None]
        Y = q[:, 1:2] + nrm[:, 1:2] * v[None] * half * prof[:, None]
        if self.tile:
            X = X % self.W
        xi, yi = np.floor(X).astype(int), np.floor(Y).astype(int)
        ok = (xi >= 0) & (xi < self.W) & (yi >= 0) & (yi < self.H)
        if not ok.any():
            return
        x0, x1, y0, y1 = xi[ok].min(), xi[ok].max() + 1, yi[ok].min(), yi[ok].max() + 1
        w, h = x1 - x0, y1 - y0
        k = (yi[ok] - y0) * w + (xi[ok] - x0)
        cnt = np.bincount(k, minlength=w * h).astype(np.float32)
        broad = lambda arr: np.broadcast_to(arr, X.shape)[ok]
        sa = np.bincount(k, broad(al), w * h)
        sv = np.bincount(k, broad(val) * broad(al), w * h)
        # Where the stroke is thinner than a pixel its samples pile up, so coverage follows true width.
        thin = np.bincount(k, broad(np.minimum(1, prof[:, None] * half * 2 / 1.3)), w * h)
        c = np.maximum(cnt, 1)
        A = (sa / c * (thin / c)).reshape(h, w).astype(np.float32)
        V = (sv / np.maximum(sa, 1e-6)).reshape(h, w).astype(np.float32)
        hit = (cnt > 0).reshape(h, w)
        A = np.where(hit, A, 0) * alpha
        if clip is not None:
            A = A * clip[y0:y1, x0:x1]
        self.over(V, A, y0, x0, mode)

    def mask(self, polys):
        im = Image.new("L", (self.W, self.H), 0)
        d = ImageDraw.Draw(im)
        for p in polys:
            d.polygon([tuple(q) for q in self.px(p)], fill=255)
        return np.asarray(im, np.float32) / 255

    def poly(self, pts, tone, alpha=1.0, hatch=0.12):
        """Flat facet with a little brush texture inside it."""
        m = self.mask([pts])
        ys, xs = np.nonzero(m)
        if len(ys) == 0:
            return
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        g = noise2(self.rng, y1 - y0, x1 - x0, 5, 3) - 0.5
        self.over(np.clip(tone + g * hatch * 2, 0, 1).astype(np.float32), m[y0:y1, x0:x1] * alpha, y0, x0)

    def warp(self, amount=0.02, cells=5):
        """Hand wobble: push the whole painting around with low-frequency noise."""
        dy = (noise2(self.rng, self.H, self.W, cells, 2, self.tile) - 0.5) * 2 * amount * self.scale
        dx = (noise2(self.rng, self.H, self.W, cells, 2, self.tile) - 0.5) * 2 * amount * self.scale
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        y = np.clip(yy + dy, 0, self.H - 1).astype(int)
        x = (xx + dx).astype(int) % self.W if self.tile else np.clip(xx + dx, 0, self.W - 1).astype(int)
        self.a, self.v = self.a[y, x], self.v[y, x]

    def fade(self, field):
        self.a = self.a * field.astype(np.float32)

    def grid(self):
        y, x = np.mgrid[0:self.H, 0:self.W]
        if self.tile:
            return (x + 0.5) / self.W, 1 - (y + 0.5) / self.H * 2
        return (x + 0.5 - self.W / 2) / self.scale, -(y + 0.5 - self.H / 2) / self.scale

    def image(self, margin=True):
        """Downsample in premultiplied space and keep a clear border so mips and flipbook cells never bleed."""
        pre = Image.fromarray((self.v * self.a * 65535).astype(np.int32)).resize((self.w, self.h), Image.BOX)
        al = Image.fromarray((self.a * 65535).astype(np.int32)).resize((self.w, self.h), Image.BOX)
        a = np.asarray(al, float) / 65535
        v = np.where(a > 1e-3, np.asarray(pre, float) / 65535 / np.maximum(a, 1e-3), 0)
        if margin:
            m = max(2, min(self.w, self.h) // 128)
            ramp = lambda n: np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / m - 0.5, 0, 1)
            a = a * ramp(self.h)[:, None] * (1 if self.tile else ramp(self.w)[None])
        solid = a > 0.04
        v = np.where(solid, v, v[solid].mean() if solid.any() else 0)
        q = lambda x, k: np.round(np.round(np.clip(x, 0, 1) * k) / k * 255).astype(np.uint8)
        return Image.merge("LA", [Image.fromarray(q(v, 40)), Image.fromarray(np.where(a < 0.02, 0, q(a, 40)).astype(np.uint8))])
