# The kit file

A kit is one `kit.json`. The preview and the Roblox player read the same fields, so a change shows up in both. Start from the closest kit and change it; this page explains the words.

Units: frames at 30 fps, studs, degrees. The caster stands at `[0, 0, 0]` and looks along −Z, the target usually stands at `[0, 0, -17]`. Colours are hex without `#`. A **curve** is a list of `[x, value]` pairs. Over the life of a layer x runs from 0 to 1, in `keys` and `heat` x is a frame. A **range** `[low, high]` picks a value per particle.

## The head

| Field | Meaning |
| --- | --- |
| `name`, `move`, `summary` | Names for the module and for people |
| `fps`, `length`, `seed` | Leave `fps` at 30. The seed makes every cast identical |
| `ramps` | Extra colour ramps, five colours from dark edge to pale core. Built-in elements work without an entry |
| `beats` | `hits`, `holds`, `snaps` (the main hits), `impact` (impact frames) and `clear` (the clean frame). The checks and `onHit` read them |
| `stops` | `[frame, held frames, slow frames, rate]`. The last two are optional |
| `camera` | `keys` of `[frame, x, y, z, look x, y, z, field of view]`. Two keys a tenth of a frame apart are a cut. `shake` is a list of `[frame, trauma]` |
| `actors` | Mannequins for the preview: `path`, `poses` from `preview/poses.json`, `skin`, `yaw`, `sword`, `heat`. The Roblox player ignores them |

## Fields that most layers share

| Field | Meaning |
| --- | --- |
| `t` | Type of the layer, see below |
| `tex` | `category/name` from the [catalogue](textures.md), or `flip/name` for a flipbook |
| `el` | Element or ramp that colours it |
| `f`, `life` | First frame and length in frames |
| `waves` | `[[frame, count], …]` instead of `f`. `loose` scatters the start by up to that many frames |
| `at` | Position |
| `size`, `fade`, `tint` | Curves over life: studs, opacity, a colour that multiplies |
| `light` | 0 covers like paint, 1 adds like light. Bodies sit near 0.4, sparks near 0.8, smoke near 0.1 |
| `glow` | Brightness. Values above about 1.5 feed the bloom |
| `z` | Pulls a card toward the camera or pushes it back. Plates −3, smoke −2, bodies −1 to 1, flashes 3 |
| `free` | Keeps moving while a stop holds everything else. For sparks and embers |

## Layers

**`card`** is one picture, **`burst`** is many.

- `face`: `cam` turns to the camera, `up` stands on the floor, `flat` lies in the plane given by `dir`, `vel` points where it flies. `foot` puts the lower edge on `at` instead of the middle.
- `rot` and `spin`: angle and degrees per second. `mirror` flips every second card in the preview.
- `cool`: how much value a flipbook loses by its last frame, 0 to 0.4. Thin parts darken first.
- `blend`: cross-fades flipbook frames. Set by itself when a sheet is stretched.
- `burst` adds `shape` (`point`, `ring`, `disc`, `sphere`, `box`, or `line` with two points), `dir` (a vector, `out` or `in`), `rise` for an upward share, `spread`, `speed`, `drag`, `acc`, `floor` for a height to bounce at, `vary` for size, and `march` for frames between neighbours on a line.

**`beam`** is a strip between `from` and `to`. Give points, or `{r, y, span, at}` for many beams around a circle.

- `w` is the width at both ends, `wide` a curve on it over life. `taper: false` keeps square ends.
- `grow` and `drain`: frames for the head to arrive and for the tail to follow.
- `c0`, `c1`: handles that bend it, outward and up. `axis` is the centre they bend away from, `open` spreads the curve over life.
- `rough` jitters the ends, `scatter: false` spaces beams evenly. `tile` repeats the texture every so many studs, `scroll` moves it. `upright` stands it up like a wall. `flicker` blinks it.

**`bolt`** is lightning from `from` to `to`: `w`, `rough`, `branches`, `leader` for frames of warning, and `strikes` as `[[delay, strength], …]`. All strikes use one channel.

**`ribbon`** pulls strips along a `path` of `[frame, angle, radius, height]` around `at`. `n` strips differ by `phase`, `late`, `lift` and `tilt`. `w` is the width, `width` a curve along the strip, `len` the frames it trails and `tile` its repeat.

**`solid`** places meshes from `mesh`. Each entry of `items` has `f`, `at`, height `h`, width `w`, `lean` toward the direction `a`, `turn`, and `m` for the mesh.

- `rise`: frames to come up, with overshoot. `drop: [height, frames]` lets it fall onto its frame instead.
- `shatter`: frame on which the pre-cut pieces take over. `burst` is their speed, `pieces` their number.
- `sink` and `end`: when it goes down and when it is gone.
- `line` is the value of the pale edge, `crack` the value below which paint glows. `flash` and `heat` make it white-hot, or as hot as its vein. `ambient`, `depth` and `lit` shade the preview only.

**`debris`** throws meshes on real arcs with one bounce: `mesh`, `waves`, `at`, `shape`, `rise`, `speed`, `size`, `life`, `gravity`, and the look fields of `solid`.

**`light`** is a real light with `color`, `range` and `keys` of `[frame, strength]`. **`dim`** darkens the scene with `keys` from 0 to 1.

**`impact`** draws impact frames on the frames in `f`. `style` 1 is pale on black, 2 is pale and hue on a deep tone with ink lines, 3 is the flat picture in the hue. `at` is the point the lines run to.

## A new move in four passes

1. Copy a kit, rename it, clear `layers`, set `beats`, `stops` and `camera`. Add one `card` per hit and one `light`. Watch the rhythm.
2. Add the main bodies: a `_hit` sheet for four frames, its `_mid` sheet for seven if it has one, then the normal sheet, all with the same `at`, `size` and `rot`.
3. Add contact: `solid` slabs, `debris`, a `flat` card at the true radius, smoke behind.
4. Add sparks marked `free`, the second beat, and what remains. Then run the [checks](checks.md).
