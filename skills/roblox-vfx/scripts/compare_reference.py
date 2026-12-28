#!/usr/bin/env python3
"""Side-by-side sheet: reference above, your move below, both lined up on the hit.

    python3 compare_reference.py --ref clip.mp4 --ref-hit 1009 --ours FRAMES_DIR --our-hit 122 --out compare.png

Under the pictures, two curves show how much of the screen is lit and how much is pale. Compare the shape of the curves
and the amount of dark space. The designs should differ.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vfx_metrics import frames_of, measure

BG, INK, SOFT, REF, OUR = (16, 18, 28), (236, 238, 246), (150, 156, 178), (127, 147, 207), (240, 100, 44)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", type=Path, required=True)
    ap.add_argument("--ref-hit", type=int, required=True)
    ap.add_argument("--ours", type=Path, required=True)
    ap.add_argument("--our-hit", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--before", type=int, default=12)
    ap.add_argument("--after", type=int, default=36)
    ap.add_argument("--columns", type=int, default=8)
    ap.add_argument("--fps", type=float, default=30)
    a = ap.parse_args()
    span = a.before + a.after + 1
    r0, o0 = a.ref_hit - a.before, a.our_hit - a.before
    if r0 < 0 or o0 < 0:
        raise SystemExit("--before reaches past the first frame")
    ref, tmp = frames_of(a.ref, r0, r0 + span, a.fps)
    ours, tmp2 = frames_of(a.ours, o0, o0 + span, a.fps)
    if min(len(ref), len(ours)) < span:
        raise SystemExit("--after reaches past the last frame")
    mr, mo = measure(ref), measure(ours)
    # Dense near the hit, sparse later, because that is where the picture changes.
    t = np.linspace(-1, 1, a.columns * 2)
    reach = np.where(t < 0, -a.before, a.after) * np.abs(t) ** 1.8
    offsets = sorted({int(round(v)) for v in reach} | {0, 1})
    rows = [offsets[i:i + a.columns] for i in range(0, len(offsets), a.columns)]
    w, h = 240, 135
    W, gap, plot = a.columns * w + 40, 26, 150
    im = Image.new("RGB", (W, 60 + len(rows) * (2 * h + 24 + gap) + 2 * (plot + 40) + 20), BG)
    d = ImageDraw.Draw(im)
    big, small = ImageFont.load_default(size=20), ImageFont.load_default(size=14)
    d.text((20, 16), "Reference (top) and ours (bottom), lined up on the hit", fill=INK, font=big)
    y = 60
    for row in rows:
        for i, o in enumerate(row):
            x = 20 + i * w
            d.text((x + 2, y), f"{o:+d}" if o else "hit", fill=INK if o == 0 else SOFT, font=small)
            for k, files in enumerate((ref, ours)):
                im.paste(Image.open(files[o + a.before]).convert("RGB").resize((w - 4, h - 4), Image.LANCZOS), (x, y + 20 + k * h))
        y += 2 * h + 24 + gap
    for key, title in (("lit", "Share of the screen that is lit"), ("pale", "Share of the screen that is pale")):
        top = max(mr[key].max(), mo[key].max(), 1e-3)
        d.text((20, y), f"{title}, up to {top:.0%}", fill=INK, font=small)
        base = y + 24 + plot
        px = lambda i: 20 + i / (span - 1) * (W - 40)
        d.line((20, base, W - 20, base), fill=(60, 66, 90))
        d.line((px(a.before), y + 24, px(a.before), base), fill=(90, 96, 122))
        for vals, colour in ((mr[key], REF), (mo[key], OUR)):
            d.line([(px(i), base - v / top * (plot - 8)) for i, v in enumerate(vals)], fill=colour, width=3)
        d.text((W - 210, y), "reference", fill=REF, font=small)
        d.text((W - 110, y), "ours", fill=OUR, font=small)
        y += plot + 40
    im.save(a.out)
    print(f"{a.out}: dark space at the brightest frame, reference {mr['dark'].min():.0%}, ours {mo['dark'].min():.0%}")


if __name__ == "__main__":
    main()
