#!/usr/bin/env python3
"""Tint painted masters for any element.

    python3 recolor.py --element fire assets/textures/hits out/
    python3 recolor.py --ramp "#120308,#5a0a14,#d3202c,#ff9a8a,#fff4ee" slash.png out/

A master stores value only: dark at the edge of a stroke, pale at its core. The ramp maps that value to colour, so
the core stays pale while the edge carries the hue. Alpha is untouched.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

# dark edge -> deep -> hue -> tint -> pale core. The pale core is never pure white.
ELEMENTS = {
    "fire": "#2a0703,#8f1d06,#f0560f,#ffb545,#fff0c9",
    "ice": "#0b1a3a,#1f5fa8,#5fb9ee,#b9ebff,#f4fdff",
    "crimson": "#1c0207,#6d0716,#d9172f,#ff8585,#fff0ec",
    "lightning": "#120a33,#4a2bb8,#8f78ff,#cfc4ff,#fbf9ff",
    "water": "#041c2c,#0b5f86,#1ea7bf,#8fe6e2,#f1fffb",
    "wind": "#0c2420,#2b7a63,#7fcfa6,#cdf4d8,#fafff6",
    "earth": "#1d120a,#5c3a1e,#a8753c,#e0bb7c,#fff3d8",
    "dark": "#06030d,#23103f,#5a2a92,#a274d8,#eadcff",
    "holy": "#3a2405,#a56a10,#f2bb3d,#ffe59a,#fffbea",
    "arcane": "#1b0630,#6a1590,#cf3fd0,#ff9be6,#fff1fb",
    "poison": "#0d1a04,#33680c,#82c91e,#d2f26b,#fbffe3",
    "ink": "#020204,#0c0c12,#1c1c26,#50505e,#c9c9d2",
}


def ramp(text):
    c = np.array([[int(h.strip().lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in text.replace(",", " ").split()], float)
    if len(c) < 2:
        raise SystemExit("a ramp needs at least two colours")
    return c


def tint(image, stops):
    la = image.convert("LA")
    v = np.asarray(la.getchannel(0), float) / 255
    x = np.linspace(0, 1, len(stops))
    rgb = np.stack([np.interp(v, x, stops[:, i]) for i in range(3)], -1)
    return Image.merge("RGBA", [*Image.fromarray(np.round(rgb).astype(np.uint8)).split(), la.getchannel(1)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path, help="one PNG or a folder of masters")
    ap.add_argument("out", type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--element", choices=sorted(ELEMENTS))
    g.add_argument("--ramp", help="comma-separated hex colours from dark edge to pale core")
    a = ap.parse_args()
    stops = ramp(a.ramp or ELEMENTS[a.element])
    files = sorted(a.source.rglob("*.png")) if a.source.is_dir() else [a.source]
    if not files:
        raise SystemExit(f"no PNG files in {a.source}")
    base = a.source if a.source.is_dir() else a.source.parent
    for f in files:
        dest = a.out / f.relative_to(base)
        if dest.resolve() == f.resolve():
            raise SystemExit("choose an output folder other than the masters")
        dest.parent.mkdir(parents=True, exist_ok=True)
        tint(Image.open(f), stops).save(dest, optimize=True)
    print(f"{len(files)} textures -> {a.out}")


if __name__ == "__main__":
    main()
