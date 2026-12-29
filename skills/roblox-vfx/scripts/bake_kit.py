#!/usr/bin/env python3
"""Turn a kit spec into files for Roblox.

    python3 bake_kit.py kits/blaze/kit.json [--out DIR] [--check]
    python3 bake_kit.py all

Writes next to the spec:
    textures/   tinted PNGs to upload, one per texture, element and use; generated here, not stored in the repository
    Kit.luau    the spec as data for roblox/KitPlayer.luau
    assets.json every file to upload and the key it fills in Assets.luau
and gives every key a slot in roblox/Assets.luau. Ids that are already filled in are kept.

--check  write nothing, exit 1 when Kit.luau, assets.json or textures that exist no longer match the spec
"""
import argparse
import io
import json
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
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


def layout(l):
    """How Roblox reads the image. Beams and trails run along its height, top edge first, and a card that follows its
    velocity flies with its right edge in front. The masters run left to right and point up, so both get a clockwise turn."""
    if l["t"] in ("beam", "ribbon", "bolt"):
        return "pillar" if l.get("upright") else "strip"
    return "dart" if l.get("face") == "vel" else ""


def turn(im, kind, grid):
    if not kind:
        return im
    way = Image.ROTATE_180 if kind == "pillar" else Image.ROTATE_270
    if grid == 1:
        return im.transpose(way)
    out, c = im.copy(), im.width // grid       # cell by cell, or the frames would change places
    for i in range(grid * grid):
        box = (i % grid * c, i // grid * c, i % grid * c + c, i // grid * c + c)
        out.paste(im.crop(box).transpose(way), box[:2])
    return out


def cool(im, amount, grid):
    """Every pixel loses value with age, so thin parts reach the dark end of the ramp before thick ones do."""
    v, a = (np.asarray(im.getchannel(i), float) for i in (0, 1))
    n = grid * grid - 1
    age = np.kron(np.arange(grid * grid).reshape(grid, grid) / n, np.ones((im.height // grid, im.width // grid)))
    v = np.clip(v / 255 - amount * age ** 1.2, 0, 1) * 255
    return Image.merge("LA", [Image.fromarray(v.round().astype(np.uint8)), Image.fromarray(a.astype(np.uint8))])


def bleed(im, grid):
    """Give hidden pixels the colour of their nearest visible neighbour, or filtering draws a grey rim round every stroke."""
    a = np.asarray(im, float)
    rgb, alpha = a[..., :3].copy(), a[..., 3]
    c = im.width // grid if grid > 1 else None
    known = (alpha > 0).astype(float)
    if known.all():
        return im
    rgb *= known[..., None]
    for _ in range(6):
        total, weight = np.zeros_like(rgb), np.zeros_like(known)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            w = np.roll(known, (dy, dx), (0, 1))
            if c:      # nothing crosses a cell border
                edge = np.arange(im.width) % c
                w[(edge == (0 if dy > 0 else c - 1)) if dy else np.zeros(im.height, bool)] = 0
                if dx:
                    w[:, edge == (0 if dx > 0 else c - 1)] = 0
            total += np.roll(rgb, (dy, dx), (0, 1)) * w[..., None]
            weight += w
        new = (known == 0) & (weight > 0)
        rgb[new] = total[new] / weight[new][:, None]
        known[new] = 1
    rgb[known == 0] = rgb[known == 1].mean(0) if known.any() else 0
    return Image.fromarray(np.dstack([rgb, alpha]).round().astype(np.uint8))


def png(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def bake(path, have=None):
    """Everything a kit needs, by file name. With `have`, only the textures named there are painted, the others stay empty."""
    kit = json.loads(path.read_text())
    ramps = {**ELEMENTS, **kit.get("ramps", {})}
    files, keys = {}, {}
    layers, meshes = [], {}
    bounds = mesh_bounds()
    flips = json.loads((ROOT / "assets/flipbooks/index.json").read_text())
    for l in kit["layers"]:
        if l["t"] == "impact":
            stops = ramp(ramps[l["el"]])
            key, name = f"hits/impact_frame:{l['el']}", f"hits-impact_frame.{l['el']}.png"
            files[name], keys[key] = b"", name
            if have is None or name in have:
                lines = Image.open(ROOT / "assets/textures/hits/impact_frame.png").convert("LA")
                files[name] = png(Image.merge("RGBA", [Image.new("L", lines.size, int(c)) for c in stops[-1]] + [lines.getchannel(1)]))
            l = {**l, "tex": key, "hue": "#%02x%02x%02x" % tuple(int(c) for c in stops[2]), "pale": "#%02x%02x%02x" % tuple(int(c) for c in stops[4])}
        elif "tex" in l:
            kind, info = layout(l), flips.get(l["tex"][5:], {}) if l["tex"].startswith("flip/") else {}
            tag = (f"~{l['cool']:g}" if l.get("cool") else "") + (f"@{kind}" if kind else "")
            key = f"{l['tex']}:{l['el']}{tag}"
            name = l["tex"].replace("/", "-") + "." + l["el"] + tag.replace("~", ".cool").replace("@", ".") + ".png"
            hard = l["t"] in ("solid", "debris")
            if hard:
                # The right-hand strip of the atlas is the bevel: pale on crystals, dull on rock.
                stops, v = ramp(ramps[l["el"]]), l.get("line", 0.94)
                key, name = key + f"^{v:g}", name.replace(".png", f".line{v:g}.png")
                if l.get("crack"):         # molten rock: the lower end of the strip is its vein, and it runs hot in that colour
                    key, name = key + "!", name.replace(".png", ".vein.png")
                    l = {**l, "hot": "#%02x%02x%02x" % tuple(int(c) for c in stops[0])}
                for m in l["mesh"]:
                    meshes[m] = bounds[m]
                    if "shatter" in l:
                        meshes.update({k: b for k, b in bounds.items() if k.startswith(m + "_p")})
            keys[key] = name
            if have is not None and name not in have:
                files[name] = b""
            elif name not in files:
                im, grid = Image.open(master(l["tex"])), info.get("grid", 1)
                if hard:
                    a = np.asarray(tint(im, ramp(ramps[l["el"]])).convert("RGB")).copy()
                    a[:, int(a.shape[1] * 0.90):] = [np.interp(v, np.linspace(0, 1, len(stops)), stops[:, i]) for i in range(3)]
                    if l.get("crack"):
                        a[int(a.shape[0] * 0.90):, int(a.shape[1] * 0.90):] = stops[0]
                    im = Image.fromarray(a)
                else:
                    im = im.convert("LA")
                    im = cool(im, l["cool"], grid) if l.get("cool") else im
                    im = bleed(turn(tint(im, ramp(ramps[l["el"]])), kind, grid), grid)
                files[name] = png(im)
            if l["tex"].startswith("flip/"):
                l["flip"] = {k: info[k] for k in ("grid", "frames", "loop")}
            l = {**l, "tex": key}
        layers.append(l)
    keep = {k: kit[k] for k in ("name", "move", "fps", "length", "seed", "beats")}
    data = {**keep, "stops": kit.get("stops", []), "camera": kit["camera"]["keys"], "shake": kit["camera"].get("shake", []), "meshes": meshes, "layers": layers}
    text = f"-- Generated by scripts/bake_kit.py from kits/{path.parent.name}/kit.json. Edit the spec, not this file.\nreturn " + luau(data) + "\n"
    listing = {"upload": [{"file": "textures/" + f, "key": k} for k, f in sorted(keys.items())]}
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
    ap.add_argument("kit", type=Path, help="kit.json, or the word all")
    ap.add_argument("--out", type=Path, help="write everything into this folder instead of next to the spec")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if str(a.kit) == "all":
        with ProcessPoolExecutor(4) as pool:
            every = sorted((ROOT / "kits").glob("*/kit.json"))
            codes = list(pool.map(run, every, [a.check] * len(every)))
    else:
        every, codes = [a.kit], [run(a.kit, a.check, a.out)]
    if not a.check and not a.out:
        for kit in every:      # one after the other, they share a file
            if kit.resolve().parent.parent == ROOT / "kits":
                slots(kit.parent)
    sys.exit(max(codes))


def run(kit, check, home=None):
    spare, home = home, home or kit.parent
    out = bake(kit, {p.name for p in (home / "textures").glob("*.png")} if check else None)
    if check:
        same = lambda n, b: (home / n).exists() and (np.array_equal(np.asarray(Image.open(home / n).convert("RGBA")), np.asarray(Image.open(io.BytesIO(b)).convert("RGBA"))) if n.endswith(".png") else (home / n).read_bytes() == b)
        stale = [n for n, b in out.items() if b and not same(n, b)]
        extra = [p.name for p in (home / "textures").glob("*.png") if "textures/" + p.name not in out]
        if stale or extra:
            print(f"{kit.parent.name} is out of date: " + ", ".join(stale + extra), file=sys.stderr)
            return 1
        print(f"{kit.parent.name}: up to date")
        return 0
    (home / "textures").mkdir(parents=True, exist_ok=True)
    for p in (home / "textures").glob("*.png"):
        if "textures/" + p.name not in out:
            p.unlink()
    for n, b in out.items():
        (home / n).write_bytes(b)
    print(f"{kit.parent.name}: {len(out) - 2} textures, {sum(len(b) for b in out.values()) / 1e6:.1f} MB", flush=True)
    return 0


if __name__ == "__main__":
    main()
