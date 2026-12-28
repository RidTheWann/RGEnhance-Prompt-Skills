# Combat VFX study

Three original attacks built from principles measured in two Roblox combat VFX showcase videos (4,924 frames). Nothing from those packs is copied: no names, designs, textures or meshes.

| Effect | Kind | Length at 30 fps | Files |
| --- | --- | --- | --- |
| Celurit Angin | Three-beat slash | 50 frames | `blender/` |
| Letusan Krakatau | Ground slam | 92 frames | `blender/`, `godot/`, `roblox/` |
| Keris Petir | Ultimate | 114 frames | `blender/` |

## What the videos show

Timing was measured on 26 hits picked by eye from contact sheets of every combat frame. "Core" is the screen area with luminance above 0.85, "bright" the area with any channel above 0.62. The camera pans and some neighbouring effects share the frame, so treat the numbers as ranges.

| Measure | Median | Middle half |
| --- | --- | --- |
| Brightness in the 4 frames before the hit, relative to its peak | 14% | 4 to 29% |
| Frames from hit to largest bright area | 5.5 | 3 to 7 |
| Frames until the white core drops below 35% of its peak | 9 | 6 to 16 |
| Frames until the bright area drops below 35% of its peak | 16.5 | 12 to 21 |

1. **Dark before bright.** Many hits are preceded by 3 to 8 frames with the lights off. The next white frame needs less energy to feel violent.
2. **No ease-in on the hit.** The flash is at full size on its first frame. Easing belongs to the decay.
3. **Value first, then hue.** White for 2 or 3 frames, saturated colour for about 10, then near-black remains. Black shards next to glowing ones give contrast that more glow cannot.
4. **One hue per attack.** A single 30 degree hue band holds a median 69% of the bright, saturated pixels.
5. **Shapes dissolve, they do not fade.** Noise eats the edge while the colour cools.
6. **The world answers.** Floor light, tilted tiles, cracks and debris sell weight. Later everything returns to a clean floor.
7. **Large attacks hit twice.** In the videos the second beat comes 16 to 36 frames later and has a different silhouette. Krakatau uses a tighter 10.
8. **Electricity steps.** Bolts jump to a new shape every 1 to 3 frames instead of moving smoothly.

## How the effects are built

Every layer reads three numbers: `heat` (dark, saturated, white-hot), `erode` (whole to dissolved) and `t` (noise scroll). `blender/fx_core.py` holds shaders and meshes, `fx_layers.py` the reusable layers and `fx_effects.py` the three timelines. Floor tiles carry their rest position as UVs, so the pattern lines up again after they fly home.

## Run it

```sh
# Blender 5.3: preview, full render, or an editable .blend
cd blender
blender -b --factory-startup --python-exit-code 1 --python render.py -- krakatau out --scale 25 --samples 4
blender -b --factory-startup --python-exit-code 1 --python render.py -- keris out --samples 12
blender -b --factory-startup --python-exit-code 1 --python render.py -- celurit - --save celurit.blend

# Rebake the assets that the engines use
blender -b --factory-startup --python-exit-code 1 --python export_assets.py -- ../godot/assets mesh   # or puff, flame

# Godot 4.8
godot --path ../godot --import && godot --path ../godot

# Roblox module against a stand-in API
cd ../roblox && npm install --no-save luau-web && node test.mjs
```

## What has been checked

- **Blender 5.3.1:** all 256 frames rendered with Cycles at 1280 × 720.
- **Godot 4.8:** ran and recorded in Forward+ on a software GPU. Frame rate on real hardware has not been measured.
- **Roblox:** the module ran in a Luau runtime at 144, 60, 30 and 7 fps against a stand-in for the engine API. The test covers timing, property names, tile return, cancellation and clean-up. It has not run in Studio, and the texture ids in `ASSETS` are empty until the files are uploaded.
- **Loop:** the change from frame 63 to 0 in `flame_8x8.png` (5.11) is no larger than an ordinary step between frames (mean 5.21, maximum 7.08).
