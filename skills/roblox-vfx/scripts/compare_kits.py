#!/usr/bin/env python3
"""Tell whether several moves look like one move in different colours.

    python3 compare_kits.py kits/storm/kit.json=/abs/storm kits/tide/kit.json=/abs/tide ... [--max 0.78] [--sheet out.jpg]
    python3 compare_kits.py --specs kits/*/kit.json

With rendered frames it takes the main hits of every kit, throws colour, place and size away and compares what is left:
where the light sits and which way its edges run. 1.00 is the same picture. With --specs it only reads the kits and lists
the large animated bodies that too many of them share. A recolour passes every other test, so run this whenever a pack
gets a new move.
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from check_kit import shown

LARGE = 12              # studs from which a card counts as a body
SHARED = {False: 2, True: 3}   # kits that may share one: a one-shot carries the hit, a loop is mostly surroundings
SURROUNDINGS = ("ground_smoke",)
BOX = 96


def bodies(kit, loops):
    out = set()
    for l in kit["layers"]:
        name = str(l.get("tex", ""))[5:].replace("_hit", "").replace("_mid", "")
        if l["t"] in ("card", "burst") and str(l.get("tex", "")).startswith("flip/") and name not in SURROUNDINGS and max(v for _, v in l["size"]) >= LARGE:
            out.add((name, loops[name]))
    return out


def reuse(kits, index):
    """Bodies that more kits share than they may, as {name: [kits]}."""
    loops = {k: v["loop"] for k, v in index.items()}
    use = {}
    for name, kit in kits.items():
        for body in bodies(kit, loops):
            use.setdefault(body, []).append(name)
    return {n: who for (n, loop), who in use.items() if len(who) > SHARED[loop]}


def portrait(path):
    """The lit part of one frame without its colour, moved to the middle and brought to one size."""
    g = np.asarray(Image.open(path).convert("RGB").resize((320, 180), Image.BOX), float) / 255
    g = g.max(2)
    lit = np.clip((g - np.median(g) - 0.10) / 0.6, 0, 1)
    if lit.sum() < 40:
        return None
    y, x = np.mgrid[0:180, 0:320]
    w = lit / lit.sum()
    cx, cy = (w * x).sum(), (w * y).sum()
    r = 2.1 * np.sqrt((w * ((x - cx) ** 2 + (y - cy) ** 2)).sum())
    im = Image.fromarray((lit * 255).astype(np.uint8)).crop([int(round(v)) for v in (cx - r, cy - r, cx + r, cy + r)])
    return np.asarray(im.resize((BOX, BOX), Image.BILINEAR), float) / 255


def traits(p):
    """Where the light is, and in every part of the picture which way the edges run."""
    gy, gx = np.gradient(p)
    size, way = np.hypot(gx, gy), (np.arctan2(gy, gx) % np.pi) / np.pi * 8
    cells = np.zeros((8, 8, 8))
    yy, xx = np.mgrid[0:BOX, 0:BOX] * 8 // BOX
    np.add.at(cells, (yy, xx, way.astype(int) % 8), size)
    cells /= np.linalg.norm(cells, axis=2, keepdims=True) + 0.4
    mass = p.reshape(8, BOX // 8, 8, BOX // 8).mean((1, 3))
    unit = lambda v: (v - v.mean()).ravel() / (np.linalg.norm(v - v.mean()) + 1e-9)
    return unit(mass), unit(cells)


def alike(a, b):
    return 0.5 * float(a[0] @ b[0]) + 0.5 * float(a[1] @ b[1])


def hits(kit, folder):
    order, files, out = shown(kit), sorted(Path(folder).glob("*.png")), []
    for h in kit["beats"]["snaps"]:
        for f in (h + 4, h + 9):
            if f not in kit["beats"].get("impact", []) and f < len(order):
                p = portrait(files[order[f]])
                if p is not None:
                    out.append((f, p, traits(p)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kits", nargs="+")
    ap.add_argument("--specs", action="store_true", help="only read the kits, no frames needed")
    ap.add_argument("--max", type=float, default=0.78)
    ap.add_argument("--sheet", type=Path)
    a = ap.parse_args()
    pairs = [k.split("=") if "=" in k else (k, None) for k in a.kits]
    kits = {Path(k).parent.name: json.loads(Path(k).read_text()) for k, _ in pairs}
    index = json.loads((Path(__file__).parent.parent / "assets/flipbooks/index.json").read_text())
    bad = 0
    for name, who in sorted(reuse(kits, index).items()):
        bad += 1
        print(f"FAIL  {name} is a large body in {len(who)} kits: {', '.join(sorted(who))}")
    if not a.specs:
        seen = {Path(k).parent.name: hits(kits[Path(k).parent.name], d) for k, d in pairs}
        for one, two in itertools.combinations(seen, 2):
            score, f, g = max((alike(p[2], q[2]), p[0], q[0]) for p in seen[one] for q in seen[two])
            bad += score > a.max
            print(f"{'FAIL' if score > a.max else 'ok  '}  {one} and {two}: {score:.2f} alike at frames {f} and {g}")
        if a.sheet:
            wide = max(len(v) for v in seen.values())
            im = Image.new("L", (wide * BOX * 2, len(seen) * BOX * 2))
            for j, (name, v) in enumerate(seen.items()):
                for i, (_, p, _) in enumerate(v):
                    im.paste(Image.fromarray((p * 255).astype(np.uint8)).resize((BOX * 2, BOX * 2)), (i * BOX * 2, j * BOX * 2))
                ImageDraw.Draw(im).text((4, j * BOX * 2 + 3), name, fill=255)
            im.save(a.sheet)
    print("every move has its own look" if not bad else f"{bad} problems")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
