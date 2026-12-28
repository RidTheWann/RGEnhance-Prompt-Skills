#!/usr/bin/env python3
"""Measure a reference video before copying its feeling.

    python3 study_reference.py clip.mp4 study/                        # suggests hits and writes sheets of every frame
    python3 study_reference.py clip.mp4 study/ --hits 143,293,649     # measures the hits you picked by eye

Writes sheets of every frame, study.json with an envelope per hit, and limits that check_kit.py reads. Study tone,
timing and structure. Do not copy names, characters, textures or models from someone else's work.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vfx_metrics import frames_of, measure


def sheet(files, frames, out, cols=8, width=240, mark=()):
    h = width * 9 // 16
    im = Image.new("RGB", (cols * width, -(-len(frames) // cols) * h))
    d, font = ImageDraw.Draw(im), ImageFont.load_default(size=14)
    for i, f in enumerate(frames):
        x, y = i % cols * width, i // cols * h
        im.paste(Image.open(files[f]).convert("RGB").resize((width, h), Image.LANCZOS), (x, y))
        d.text((x + 4, y + 2), str(f), fill=(255, 90, 90) if f in mark else (255, 255, 0), font=font)
    im.save(out, quality=88)


def suggest(lit, most=24):
    """Frames where the lit area jumps. A starting point: pans and neighbouring effects also jump."""
    rise = np.array([lit[i:i + 4].max() - lit[max(0, i - 3):i + 1].min() for i in range(len(lit))])
    picks = []
    for i in np.argsort(rise)[::-1]:
        if rise[i] < 0.02 or len(picks) >= most:
            break
        if all(abs(i - p) > 14 for p in picks):
            picks.append(int(i))
    return sorted(picks)


def life(x, start, keep=0.35):
    i = start
    while i + 1 < len(x) and x[i] > keep * x[start]:
        i += 1
    return i


def envelope(m, h):
    a, b = max(0, h - 12), min(len(m["lit"]), h + 40)
    lit, pale = m["lit"][a:b] - np.percentile(m["lit"][a:b], 5), m["pale"][a:b] - np.percentile(m["pale"][a:b], 5)
    k = h - a
    top, core = k + int(np.argmax(lit[k:k + 16])), k + int(np.argmax(pale[k:k + 12]))
    win = slice(h, min(len(m["lit"]), h + 18))
    seen = m["lit"][win] > 0.01
    return dict(hit=h, before=round(float(lit[max(0, k - 4):k].mean() / max(lit[top], 1e-6)), 3), frames_to_full=top - k, core_frames=life(pale, core) - k,
                colour_frames=life(lit, top) - k, dark_min=round(float(m["dark"][win].min()), 3), white_max=round(float(m["white"][win].max()), 3),
                blob=round(float(np.median(m["blob"][win][seen])) if seen.any() else 0.0, 3), pieces=int(m["pieces"][win].max()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path, help="a video, or a folder of frames")
    ap.add_argument("out", type=Path)
    ap.add_argument("--hits", help="comma-separated frame numbers you chose by eye")
    ap.add_argument("--fps", type=float, default=30)
    ap.add_argument("--range", nargs=2, type=int, metavar=("FROM", "TO"), help="study part of the video")
    ap.add_argument("--crop", nargs=4, type=float, metavar=("L", "T", "R", "B"), help="0..1, to leave out captions and interface")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    files, tmp = frames_of(a.source, *(a.range or (None, None)), fps=a.fps)
    m = measure(files, a.crop)
    picked = a.hits is not None
    hits = [int(h) for h in a.hits.split(",")] if picked else suggest(m["lit"])
    if any(h < 0 or h >= len(files) for h in hits):
        raise SystemExit(f"hits must lie between 0 and {len(files) - 1}")
    for i in range(0, len(files), 88):
        sheet(files, range(i, min(i + 88, len(files))), a.out / f"frames_{i:05d}.jpg", mark=hits)
    rows = [envelope(m, h) for h in hits]
    result = dict(source=a.source.name, frames=len(files), picked_by_eye=picked, hits=rows)
    if len(rows) >= 3:
        col = lambda k: np.array([r[k] for r in rows])
        # Limits sit inside the reference, not at its extremes. The dark share never drops below a third of the screen.
        result["limits"] = dict(dark_min=round(float(max(0.35, np.percentile(col("dark_min"), 10))), 3), white_max=round(float(max(0.02, np.percentile(col("white_max"), 90))), 3),
                                blob_max=round(float(np.clip(np.percentile(col("blob"), 75), 0.35, 0.78)), 3), pieces_min=int(np.percentile(col("pieces"), 25)), snap_frames=int(np.clip(np.percentile(col("frames_to_full"), 25), 2, 4)))
        result["gaps"] = np.diff(hits).tolist()
    (a.out / "study.json").write_text(json.dumps(result, indent=1) + "\n")
    print(f"{len(files)} frames, {len(hits)} hits {'picked by eye' if picked else 'suggested: check them on the sheets, then run again with --hits'}")
    for r in rows:
        print("  " + "  ".join(f"{k} {v}" for k, v in r.items()))
    if "limits" in result:
        print("limits", result["limits"])


if __name__ == "__main__":
    main()
