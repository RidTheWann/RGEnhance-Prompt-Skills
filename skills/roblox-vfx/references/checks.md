# Checks

Three layers, from fast to slow: pictures and rhythm by number, side by side with the reference, and your own eyes in the real place. The tools need Python 3 with numpy and Pillow. Videos need ffmpeg, the preview needs Godot 4.8 or later, and rebuilding meshes needs Blender 5.

## Render the preview

From the skill folder, with absolute paths for the kit and the output:

```sh
godot --path preview --write-movie /abs/out/f.png --fixed-fps 30 --quit-after 181 -- kit=/abs/kits/blaze/kit.json
```

`--quit-after` is the kit length plus one, so the first file is frame 0. Without `--write-movie` the preview loops in a window, and `from=122` starts at a frame. On a machine without a display, run it under a virtual one such as Xvfb. The preview draws the same spec as the Roblox player, but light, bloom and impact frames are its own.

## Picture and motion

```sh
python3 scripts/check_kit.py kits/blaze/kit.json /abs/out --limits study/study.json
```

| Test | Passes when | Default |
| --- | --- | --- |
| Dark space | enough of the picture has luminance below 0.25 on every ordinary frame | 50% |
| No white-out | little of the picture has luminance above 0.92 | 7% |
| Impact frames | few, short and not all white | 3 frames, 2 in a row, 30% |
| Lines, not blobs | few lit pixels survive a 9 pixel opening at 640 × 360 | 60% |
| Snap | the hit reaches 70% of its area quickly | 3 frames |
| Hold | motion in the pause is small next to the snap | 35% |
| Uneven hits | gaps vary and no two neighbours are equal | spread 0.25 |
| Waves | a layer arrives in four or more waves, none on an even beat | |
| Clean ending | almost nothing is lit after the clear frame | 0.4% |

The defaults come from the 26 hits in [the study](study.md): the white limit is their ninetieth percentile, the blob limit is just above their median and the dark limit is just above their tenth percentile. Use limits from your own reference when you have one.

The tests read `beats` in the spec for hits, holds and snaps, so a wrong entry there can hide a fault. Compare it with the frames. They know nothing about beauty, taste or readability in a fight. A dull move can pass all of them.

## Side by side

```sh
python3 scripts/compare_reference.py --ref clip.mp4 --ref-hit 1862 --ours /abs/out --our-hit 122 --out sheet.png
```

Both rows line up on the hit, and two curves show lit and pale area over time. Read them in this order:

1. Does the light arrive as fast as in the reference?
2. Does the core stay pale as long? A pale curve that drops at once means that the colour cools too early.
3. Is there as much dark space at the brightest frame?
4. Would someone mistake one design for the other? If so, change the design.

Keep reference frames on your machine. They belong to their author, so do not commit or publish the sheet without permission.

## Files and player

`bake_kit.py --check` fails when the baked files no longer match the spec. The repository's tests also run the Roblox player against a stand-in for the engine at four frame rates and check hits, curve handles, crystal footing, cancelling and clean-up.
