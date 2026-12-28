#!/usr/bin/env python3
"""Turn a kit spec into files for Roblox.

    python3 bake_kit.py kits/blaze/kit.json [--turn-strips] [--check]

Writes next to the spec:
    textures/   tinted PNGs to upload, one per texture and element
    Kit.luau    the spec as data for roblox/KitPlayer.luau
    assets.json every file to upload and the key it fills in Assets.luau
and gives every key a slot in roblox/Assets.luau. Ids that are already filled in are kept.

--turn-strips  store beam and trail strips rotated by 90 degrees, for the case where Studio shows them sideways
--check        write nothing, exit 1 when the files on disk no longer match the spec
"""
import argparse
import io
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from recolor import ELEMENTS, ramp, tint

ROOT = Path(__file__).resolve().parent.parent
RESERVED = set("and break do else elseif end false for function if in local nil not or repeat return then true until while".split())


def mesh_bounds():
    """Centre and size of every mesh. The Roblox importer moves pivots to the box centre, so the player needs both."""
    raw = (ROOT / "assets/meshes/kit_meshes.glb").read_bytes()
    doc = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    out = {}
    for n in doc["nodes"]:
        box = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][n["mesh"]]["primitives"]]
        lo, hi = np.min([b["min"] for b in box], 0), np.max([b["max"] for b in box], 0)
        t = np.array(n.get("translation", [0, 0, 0]))
        out[n["name"]] = dict(center=[round(float(v), 4) for v in (lo + hi) / 2 + t], size=[round(float(v), 4) for v in hi - lo])
    return out


def luau(v, depth=0):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(round(v, 4)).removesuffix(".0") if isinstance(v, float) else str(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, list):
        return "{ " + ", ".join(luau(x) for x in v) + " }" if v else "{}"
    pad = "\t" * (depth + 1)
    return "{\n" + "".join(f"{pad}{k if k.isidentifier() and k not in RESERVED else '[' + json.dumps(k) + ']'} = {luau(x, depth + 1)},\n" for k, x in v.items()) + "\t" * depth + "}"


def master(tex):
    """Still masters live in assets/textures, animated ones in assets/flipbooks under the name flip/..."""
    return ROOT / "assets" / ("flipbooks" if tex.startswith("flip/") else "textures") / (tex.removeprefix("flip/") + ".png")


def png(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def bake(path, turn):
    kit = json.loads(path.read_text())
    ramps = {**ELEMENTS, **kit.get("ramps", {})}
    files, keys = {}, {}
    layers, meshes = [], {}
    bounds = mesh_bounds()
    flips = json.loads((ROOT / "assets/flipbooks/index.json").read_text())
    for l in kit["layers"]:
        if l["t"] == "impact":
            stops = ramp(ramps[l["el"]])
            lines = Image.open(ROOT / "assets/textures/hits/impact_frame.png").convert("LA")
            flat = Image.merge("RGBA", [Image.new("L", lines.size, int(c)) for c in stops[-1]] + [lines.getchannel(1)])
            key = f"hits/impact_frame:{l['el']}"
            files["hits-impact_frame." + l["el"] + ".png"], keys[key] = png(flat), "hits-impact_frame." + l["el"] + ".png"
            l = {**l, "tex": key, "hue": "#%02x%02x%02x" % tuple(int(c) for c in stops[2]), "pale": "#%02x%02x%02x" % tuple(int(c) for c in stops[4])}
        elif "tex" in l:
            key = f"{l['tex']}:{l['el']}"
            name = l["tex"].replace("/", "-") + "." + l["el"] + ".png"
            im = tint(Image.open(master(l["tex"])), ramp(ramps[l["el"]]))
            if l["t"] in ("solid", "debris"):
                # The right-hand strip of the atlas is the bevel: pale on crystals, dull on rock.
                a = np.asarray(im.convert("RGB")).copy()
                stops = ramp(ramps[l["el"]])
                v = l.get("line", 0.94)
                a[:, int(a.shape[1] * 0.90):] = [np.interp(v, np.linspace(0, 1, len(stops)), stops[:, i]) for i in range(3)]
                im = Image.fromarray(a)
                for m in l["mesh"]:
                    meshes[m] = bounds[m]
                    if "shatter" in l:
                        meshes.update({k: b for k, b in bounds.items() if k.startswith(m + "_p")})
            elif l["t"] in ("beam", "ribbon") and turn and not l.get("upright"):
                im = im.transpose(Image.ROTATE_90)
            files[name], keys[key] = png(im), name
            if l["tex"].startswith("flip/"):
                l["flip"] = {k: flips[l["tex"][5:]][k] for k in ("grid", "frames", "loop")}
            l = {**l, "tex": key}
        layers.append(l)
    keep = {k: kit[k] for k in ("name", "move", "fps", "length", "seed", "beats")}
    data = {**keep, "stops": kit.get("stops", []), "camera": kit["camera"]["keys"], "shake": kit["camera"].get("shake", []), "meshes": meshes, "layers": layers}
    text = f"-- Generated by scripts/bake_kit.py from kits/{path.parent.name}/kit.json. Edit the spec, not this file.\nreturn " + luau(data) + "\n"
    listing = {"upload": [{"file": "textures/" + f, "key": k} for k, f in sorted(keys.items())], "strips_turned": bool(turn)}
    return {**{"textures/" + n: b for n, b in files.items()}, "Kit.luau": text.encode(), "assets.json": (json.dumps(listing, indent=1) + "\n").encode()}


def slots(home):
    """Rewrite one kit's block in Assets.luau, keeping the ids that are already there."""
    path = ROOT / "roblox/Assets.luau"
    text, name = path.read_text(), json.loads((home / "kit.json").read_text())["name"]
    ids = dict(re.findall(r'\["([^"]+)"\] = "([^"]*)"', text))
    rows = [f'\t\t["{u["key"]}"] = "{ids.get(u["key"], "")}", -- {Path(u["file"]).name}\n' for u in json.loads((home / "assets.json").read_text())["upload"]]
    block = f"\t{name} = {{\n" + "".join(rows) + "\t},\n"
    old = re.search(rf"^\t{name} = \{{\n.*?^\t\}},\n", text, re.S | re.M)
    path.write_text(text[:old.start()] + block + text[old.end():] if old else re.sub(r"\}\s*$", lambda _: block + "}\n", text))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit", type=Path)
    ap.add_argument("--turn-strips", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = bake(a.kit, a.turn_strips)
    home = a.kit.parent
    if a.check:
        same = lambda n, b: (home / n).exists() and (np.array_equal(np.asarray(Image.open(home / n).convert("RGBA")), np.asarray(Image.open(io.BytesIO(b)).convert("RGBA"))) if n.endswith(".png") else (home / n).read_bytes() == b)
        stale = [n for n, b in out.items() if not same(n, b)]
        extra = [p.name for p in (home / "textures").glob("*.png") if "textures/" + p.name not in out]
        if stale or extra:
            sys.exit("out of date: " + ", ".join(stale + extra))
        print("up to date")
        return
    (home / "textures").mkdir(exist_ok=True)
    for p in (home / "textures").glob("*.png"):
        if "textures/" + p.name not in out:
            p.unlink()
    for n, b in out.items():
        (home / n).write_bytes(b)
    if home.resolve().parent == ROOT / "kits":
        slots(home)
    print(f"{a.kit.parent.name}: {len(out) - 2} textures, {sum(len(b) for b in out.values()) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
