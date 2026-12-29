"""Shared measurements for frames from a reference video or a rendered kit. Needs numpy, Pillow and, for video, ffmpeg."""
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

W, H = 640, 360


def frames_of(source, start=None, end=None, fps=30):
    """List of frame files. A video is unpacked into a temporary folder that the caller removes."""
    source = Path(source)
    if source.is_dir():
        files = sorted(p for p in source.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        return files[start or 0:end], None
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed to read a video")
    tmp = tempfile.TemporaryDirectory()
    cut = [] if start is None else ["-ss", f"{start / fps:.4f}"]
    many = [] if end is None else ["-frames:v", str(end - (start or 0))]
    subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", str(source), "-vf", f"fps={fps},scale={W}:-2", *many, "-q:v", "3", f"{tmp.name}/%06d.jpg"], check=True)
    return sorted(Path(tmp.name).iterdir()), tmp


def pieces(lit):
    """Number of separate lit shapes, found by joining the runs of each row with those of the row above."""
    parent, above, last = [], [], -2
    edge = np.diff(np.pad(lit.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    ys, xs = np.nonzero(edge == 1)
    ends = np.nonzero(edge == -1)[1]

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    row = []
    for y, a, b in zip(ys.tolist(), xs.tolist(), ends.tolist()):
        if y != last:
            above, row, last = (row if y == last + 1 else []), [], y
        me = len(parent)
        parent.append(me)
        for c, d, other in above:
            if c < b and a < d:
                parent[root(other)] = root(me)
        row.append((a, b, me))
    return sum(1 for i, p in enumerate(parent) if i == p)


def one(job):
    path, crop = job
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(tuple(int(c * s) for c, s in zip(crop, im.size * 2)))
    im = im.resize((W, H), Image.BILINEAR)
    x = np.asarray(im, np.float32) / 255
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    top = x.max(2)
    lit = top > 0.55
    mask = Image.fromarray((lit * 255).astype(np.uint8))
    blob = np.asarray(mask.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))) > 0
    calm = lit[int(H * 0.14):int(H * 0.92)]      # captions and letterbox bars live outside this band
    small = np.asarray(im.resize((160, 90), Image.BILINEAR), np.float32) / 255
    return dict(dark=float((lum < 0.25).mean()), white=float((lum > 0.92).mean()), lit=float(lit.mean()), pale=float((lum > 0.75).mean()),
                blob=float((blob & lit).sum() / max(1, lit.sum())), reach=float((top > 0.25).mean()), pieces=pieces(calm), small=small)


def measure(files, crop=None, jobs=4):
    """Per-frame arrays: dark, white, lit, pale, blob, reach, pieces and motion (mean change since the previous frame)."""
    with ProcessPoolExecutor(jobs) as pool:
        rows = list(pool.map(one, [(str(f), crop) for f in files], chunksize=8))
    out = {k: np.array([r[k] for r in rows]) for k in ("dark", "white", "lit", "pale", "blob", "reach", "pieces")}
    out["motion"] = np.array([0.0] + [float(np.abs(b["small"] - a["small"]).mean()) for a, b in zip(rows, rows[1:])])
    out["small"] = np.stack([r["small"] for r in rows])
    return out
