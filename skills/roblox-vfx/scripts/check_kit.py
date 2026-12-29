#!/usr/bin/env python3
"""Picture and motion tests for one kit.

    python3 check_kit.py kits/blaze/kit.json FRAMES_DIR [--limits limits.json] [--json report.json]

FRAMES_DIR holds the rendered frames in order, hit-stops included; repeated frames are skipped before measuring. Limits default to what was measured on 26 hits in two
Roblox combat VFX showcases; study_reference.py writes a limits file for your own reference. Exit status 1 means a test
failed. A pass says the picture and rhythm are in range. It does not say the move is beautiful, so look at it as well.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

from vfx_metrics import frames_of, measure

LIMITS = {
    "dark_min": 0.50,       # share of the screen that stays dark, at every frame that is not an impact frame
    "white_max": 0.07,      # near-white share outside impact frames (90th percentile of the reference)
    "impact_white_max": 0.30,
    "impact_frames_max": 3,
    "flashes_max": 3,       # flashes over a fifth of the picture within any second, the common photosensitivity limit
    "pieces_min": 145,      # separate lit shapes at the richest moment after the main hits, at 640x360 (25th percentile)
    "beats_min": 2,         # hits after which new pieces keep arriving: one burst that only fades looks cheap
    "blob_max": 0.75,       # share of lit pixels that survive a 9 px opening at 640x360: lines score low, blobs high (75th percentile)
    "snap_frames": 3,       # a hit reaches 70% of its area within this many frames
    "hold_ratio": 0.35,     # motion during a hold compared with the snap that follows it
    "gap_variation": 0.25,  # spread of the gaps between hits, standard deviation over mean
}


def shown(kit):
    """Playback frame that first shows every kit frame. A hit-stop repeats a frame, slow motion after it spreads them out."""
    out = []
    for f in range(kit["length"]):
        late = 0.0
        for at, hold, *slow in kit.get("stops", []):
            n, rate = slow if slow else (0, 1)
            if f <= at:
                break
            late += hold + min(n, (f - at) / rate) * (1 - rate)
        out.append(math.ceil(f + late - 1e-6))
    return out


def flashes(small, fps=30):
    """Most flashes in any second. One flash is a rise and a fall of at least a tenth over a fifth of the picture."""
    lum = small @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    turns, last = [], 0
    for f in range(1, len(lum)):
        change, dark = lum[f] - lum[f - 1], np.minimum(lum[f], lum[f - 1]) < 0.8
        up, down = ((change >= 0.1) & dark).mean(), ((change <= -0.1) & dark).mean()
        way = 1 if up >= 0.2 and up > down else -1 if down >= 0.2 else 0
        if way and way != last:
            turns.append(f)
            last = way
    worst = max((sum(f <= g < f + fps for g in turns) for f in turns), default=0)
    return worst / 2


def run(kit, m, lim):
    n, tests = len(m["lit"]), []
    beats = kit["beats"]
    hits, impact = beats["hits"], set(beats.get("impact", []))
    normal = np.array([f not in impact for f in range(n)])
    active = normal & (m["lit"] > 0.004)

    def add(name, ok, value, want):
        tests.append(dict(test=name, ok=bool(ok), value=value, want=want))

    f = int(np.argmin(np.where(normal, m["dark"], 9)))
    add("picture: dark space", m["dark"][f] >= lim["dark_min"], f"{m['dark'][f]:.0%} dark at frame {f}", f"at least {lim['dark_min']:.0%} on every frame")
    f = int(np.argmax(np.where(normal, m["white"], -1)))
    add("picture: no white-out", m["white"][f] <= lim["white_max"], f"{m['white'][f]:.1%} near white at frame {f}", f"at most {lim['white_max']:.0%}")
    if impact:
        f = max(impact, key=lambda q: m["white"][q])
        run_len = max(next(k for k in range(1, 30) if a + k not in impact) for a in impact)
        add("picture: impact frames", m["white"][f] <= lim["impact_white_max"] and run_len <= 2 and len(impact) <= lim["impact_frames_max"],
            f"{len(impact)} frames, {run_len} in a row, {m['white'][f]:.0%} near white", f"at most {lim['impact_frames_max']}, never more than 2 in a row, at most {lim['impact_white_max']:.0%} near white")
    if "flashes" in m:
        add("picture: flashing", m["flashes"] <= lim["flashes_max"], f"{m['flashes']:g} flashes in the busiest second", f"at most {lim['flashes_max']}")
    blob = float(np.median(m["blob"][active])) if active.any() else 1.0
    add("picture: lines, not blobs", blob <= lim["blob_max"], f"{blob:.0%} of lit pixels sit in blobs", f"at most {lim['blob_max']:.0%}, median over lit frames")

    if "pieces" in m:
        rich = [max((int(m["pieces"][f]) for f in range(h, min(h + 24, n)) if f not in impact), default=0) for h in beats.get("snaps", [])]
        full = sum(v >= lim["pieces_min"] for v in rich)
        add("picture: detail", full >= min(lim["beats_min"], len(rich)), f"{rich} separate lit pieces after the main hits", f"at least {lim['pieces_min']:.0f} after {min(lim['beats_min'], len(rich))} of them")

    for h in beats.get("snaps", []):
        base = m["lit"][h - 2]
        after = min([q for q in hits if q > h] + [n])
        win = m["lit"][h:min(h + 9, after)].copy()      # the next hit is not part of this one
        for i in range(len(win)):
            if h + i in impact:
                win[i] = np.nan
        first = win[~np.isnan(win)][:1]
        base = min([base, *first])      # after a camera cut the frames before the hit have another scale
        peak = np.nanmax(win) - base
        reach = next((i for i, v in enumerate(win) if v == v and v - base >= 0.7 * peak), 99)
        reach = min(reach, next((i for i in range(len(win)) if h + i in impact), 99))
        add(f"motion: snap at {h}", reach <= lim["snap_frames"], f"70% of full size after {reach} frames", f"within {lim['snap_frames']}")
    for a, b in beats.get("holds", []):
        after = m["motion"][b:b + 14].max()
        still = float(np.median(m["motion"][a + 1:b]))
        add(f"motion: hold {a}-{b}", still <= lim["hold_ratio"] * after, f"motion {still / max(after, 1e-6):.0%} of the snap that follows", f"at most {lim['hold_ratio']:.0%}")
    gaps = np.diff(hits)
    if len(gaps) >= 2:
        spread = float(gaps.std() / gaps.mean())
        twin = any(a == b for a, b in zip(gaps, gaps[1:]))
        add("motion: uneven hits", spread >= lim["gap_variation"] and not twin, f"gaps {gaps.tolist()}, spread {spread:.2f}", f"spread at least {lim['gap_variation']:.2f} and no equal neighbours")
    waves = [w for l in kit["layers"] for w in ([l["waves"]] if len(l.get("waves", [])) >= 4 else [])]
    even = [w for w in waves if len({b[0] - a[0] for a, b in zip(w, w[1:])}) == 1]
    add("motion: waves", waves and not even, f"{len(waves)} layers with 4 or more waves, {len(even)} on an even beat", "at least one, none on an even beat")
    c = beats["clear"]
    left = float(m["lit"][min(c, n - 1):].max())
    add("motion: clean ending", left <= 0.004, f"{left:.2%} still lit after frame {c}", "nothing left on screen")
    return tests


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit", type=Path)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--limits", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    kit = json.loads(a.kit.read_text())
    lim = {**LIMITS, **(json.loads(a.limits.read_text())["limits"] if a.limits else {})}
    files, tmp = frames_of(a.frames)
    order = shown(kit)
    if len(files) < kit["beats"]["clear"]:
        raise SystemExit(f"{len(files)} frames, but the kit runs to frame {kit['beats']['clear']}")
    m = measure(files)
    rate = flashes(m.pop("small"))
    if len(files) > order[-1]:
        m = {k: v[order] for k, v in m.items()}
        m["motion"] = m["motion"].copy()
    m["flashes"] = rate
    tests = run(kit, m, lim)
    for t in tests:
        print(f"{'ok  ' if t['ok'] else 'FAIL'}  {t['test']}: {t['value']} (want {t['want']})")
    if a.json:
        a.json.write_text(json.dumps(dict(kit=kit["name"], limits=lim, tests=tests), indent=1) + "\n")
    bad = sum(not t["ok"] for t in tests)
    print(f"{kit['name']}: {len(tests) - bad} of {len(tests)} passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
