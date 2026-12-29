---
name: roblox-vfx
description: "Make combat VFX for Roblox that look modern and hand-painted: study a reference, plan a move in detail, build it from 113 recolourable painted textures, flipbooks baked from Unreal-style materials in Blender, and modelled pieces, start from nine ultimate kits, and test picture and motion against the reference. Use for skills, ultimates, slashes, auras, impacts, elemental effects and effects that look cheap or childish."
---

# Roblox combat VFX

Deliver the working effect, not advice about one. Use the project's art direction, scale, controls and timing. The kits are starting points: change design, element and structure to fit the request. Answer in the user's language.

## Start from what you have

| You have | Start here |
| --- | --- |
| A reference video or game to match in feeling | [Study a reference](references/study.md), then plan the move |
| An idea or an element, no reference | [Elements](references/elements.md) for how it behaves, then [Detail lists](references/moves.md) and the closest kit |
| An effect that looks flat, small, noisy or childish | [Craft notes](references/craft.md): find the failing rule, fix it, measure again |
| An Unreal or Niagara effect to bring to Roblox | [From Unreal to Roblox](references/port.md): rebuild it in Blender, bake it, know what is lost |
| A move to put into a Roblox place | [Roblox](references/roblox.md): bake, upload, play |
| A need for one texture or a new element | [Texture catalogue](references/textures.md) |

## What is inside

- **Kits** in `kits/`. Each `kit.json` is one timed spec that both the preview and the Roblox player read.
  - `blaze`: Sunfall, a fire ultimate with a charge, a whip of fire, orbiting strips, a sigil star, impact frames, a dome of flame that opens the floor, a second eruption and a burning mound.
  - `frost`: Frozen Crown, an ice ultimate with a funnel of light, frost that builds in waves, modelled crystals that rise, hold and shatter, and a second ring that erupts around the first.
  - `crimson`: Crimson Hour, a katana move with a still stance, a dash through uneven cuts, silence under a red moon, one release on the sheathe and a line of flares that chases the blade.
  - `storm`: Thunder Verdict, lightning from a turning cloud with a leader, one channel lit again and again, a ring of strikes and a spear.
  - `tide`: Drowned Moon, water that climbs into a vortex, draws back, comes as three waves and rises again after the crash.
  - `gale`: Sky Sever, a tornado in three steps, three cuts around it and one that splits it, the sky and the floor.
  - `void`: Hollow Star, a slit, a dark star that feeds, a collapse into silence, the blast and five wounds around it.
  - `radiant`: Seventh Dawn, gates in the sky, seven lances, a hairline of light, the judgement and a second dawn.
  - `terra`: Grave of Giants, a fissure with stone at its heels, a basalt cage, a shadow, a colossal sword and the fire it wakes.
- **Textures** in `assets/textures/`: 113 greyscale masters in 14 categories. They store value only, dark edge to pale core, so any of them takes any element.
- **Flipbooks** in `assets/flipbooks/`: 35 animated masters, with large sheets for the first frames of a hit and a body of its own for every element. [draw_flipbooks.py](scripts/draw_flipbooks.py) draws lightning, glass, wings, crystals and cuts frame by frame. [bake_materials.py](scripts/bake_materials.py) rebuilds engine materials in Blender, [bake_volumes.py](scripts/bake_volumes.py) bakes gas with volume, [sim_flipbooks.py](scripts/sim_flipbooks.py) draws spray and packs everything.
- **Meshes** in `assets/meshes/kit_meshes.glb`: five crystals with pre-cut shatter pieces, five rocks, six broken floor slabs, two banks of bedrock, a colossal stone sword and a katana. [build_meshes.py](scripts/build_meshes.py) models them in Blender.
- **Runtime** in `roblox/` and a Godot preview in `preview/` that renders a kit without Studio.

## Build a move

1. **Study.** With a reference, run [study_reference.py](scripts/study_reference.py), look at the sheets frame by frame and pick the hits by eye. Take tone, rhythm and structure. Never copy names, characters, textures or models from someone else's work.
2. **Plan.** Write the detail list from [moves.md](references/moves.md): beats with frame numbers, what each beat shows, its silhouette, its texture and how it leaves. Decide the one idea that makes this move different.
3. **Assemble.** Copy the closest kit folder and edit `kit.json`. [The kit file](references/spec.md) explains every field. Block the beats with few layers and check the timing first. Add detail when the rhythm works: back, middle and front layers, three sizes of particle, and a floor that breaks, as in [Craft notes](references/craft.md).
4. **Look.** Render the preview and view every beat, plus the frames before and after each hit. A number cannot see an ugly silhouette.
5. **Test.** Run [check_kit.py](scripts/check_kit.py), with the limits from your study when there is one. When a test fails, fix the move. Loosen a limit only when the reference itself breaks it.
6. **Compare.** In a pack, run [compare_kits.py](scripts/compare_kits.py), which finds moves that look alike without their colour. With a reference, run [compare_reference.py](scripts/compare_reference.py) and read the curves: how fast the light arrives, how long the core stays pale, how much of the screen stays dark.
7. **Bake and play.** Run [bake_kit.py](scripts/bake_kit.py) and follow [Roblox](references/roblox.md). Verify in Studio before calling it finished.

Commands, limits and what each test can miss are in [Checks](references/checks.md).

## Rules that decide the look

- **Lines, not blobs.** Tapered strokes with dark space between them. Never a soft round glow as the main shape.
- **Snap, then cool.** Full size in 2 or 3 frames, then a long decay in which the core stays pale before the hue takes over.
- **Dark first.** At least half the screen stays dark on ordinary frames. Dim the scene before the big hit.
- **Uneven time.** No two neighbouring gaps between hits are equal. The pose holds before the snap. Rings and crystals arrive in waves.
- **Solid things are solid.** Ice, rock and blades are meshes with painted faces. Energy is flipbooks, cards and strips.
- **The world answers.** Real light, broken floor, thrown rock and lit smoke on the frame of the hit. An effect that touches nothing looks like a sticker.
- **Every element has its own body.** Look at the hits of a pack in grey. If two of them could be swapped, one of them needs another shape, not another colour.
- **Heavy hits stop time.** Bodies freeze for a moment and creep on, sparks keep flying. Light hits do not stop anything.
- **One hue per move**, with a dark remnant and a pale core. Use a second hue only for a material, such as rock or steel.

## Boundaries

The server owns hits, damage and cooldowns; a kit is a client visual with an `onHit` callback for sounds and camera work. Offer `flashes = false` for players who are sensitive to flashing, never let one flash stay for more than three shown frames, and never flash more than three times in a second. State what was tested where: the preview proves timing and picture in Godot, the Luau test proves the player's logic, and only Studio proves the look in Roblox.
