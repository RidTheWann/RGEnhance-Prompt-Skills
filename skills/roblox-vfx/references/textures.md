# Texture catalogue

113 masters in 14 categories, all from one brush engine, so they sit together in one move. They are greyscale with alpha: dark at the edge of a stroke, pale at its core. Colour comes from a ramp.

## Recolour

Run `recolor.py --element ice assets/textures/fire out/` for one of the built-in elements: fire, ice, crimson, lightning, water, wind, earth, dark, holy, arcane, poison and ink. Use `--ramp` with your own colours from dark edge to pale core for anything else. A name describes the shape, not a limit: `flame_hook` in ice is a frozen lash, `frost_ring` in dark is a curse.

In a kit, set `el` on a layer to an element or to a ramp of the kit, and `tint` to change colour over life. `bake_kit.py` writes the tinted files.

## Flipbooks

Thirty-five animated masters in `assets/flipbooks/`, each a sheet of 1024 × 1024. A kit names them `flip/burst` and so on. Loops hold 16 frames. A one-shot also has a `_hit` sheet, such as `burst_hit`, with its first four frames at twice the size. Play that first, then the normal sheet from the same place. The twelve bodies made for main hits come in three parts: `_hit` for four frames, `_mid` for the next seven, then the normal sheet, which starts when the shape falls apart. That keeps a card sharp at 40 studs and more.

| Flipbook | Use | Kind |
| --- | --- | --- |
| `burst` | Billboard, torn jets thrown in every direction | one-shot |
| `burst_ground` | Upright card, curtain thrown up by a heavy impact | one-shot |
| `discharge` | Upright card, lightning that leaps out of the ground in a jagged fan | one-shot |
| `crown` | Upright card, wall of water that flares, grows fingers and lets go of drops | one-shot |
| `wind_cut` | Facing card, long bent lines of wind that cut across and roll up at their ends | one-shot |
| `wind_orbit` | Upright card, separate lines of wind that race around a body | one-shot |
| `gust_bloom` | Billboard or ground card, pinwheel of air hooks thrown off from the middle | one-shot |
| `fracture` | Billboard or ground card, air that breaks like glass and leaves a hole | one-shot |
| `glory` | Billboard or ground card, strict star of rays with drawn rings | one-shot |
| `wings` | Facing card, pair of wings that opens and sheds its feathers | one-shot |
| `ejecta` | Upright card, low wide cone of clods and dirt | one-shot |
| `ice_bloom` | Upright card, crystals that stab out of one point, hold and break | one-shot |
| `fire_bloom` | Upright card, fireball that rolls over itself on a neck of flame | one-shot |
| `ink_cut` | Facing card, one straight cut in dry ink that opens into a black gap | one-shot |
| `dome` | Upright card, half sphere that bursts out and tears. No kit uses it, because it fits everything and says nothing | one-shot |
| `spin_slash` | Upright card, cut that races around a body. No kit uses it any more: a ring looks the same in every element | one-shot |
| `slash_tear` | Facing card, crescent cut whose outer edge tears into the air | one-shot |
| `cone` | Velocity card, blast or gust pushed one way | one-shot |
| `crest` | Upright card, wave that rises, curls and breaks toward the right | one-shot |
| `rift` | Upright card, tear in the air that opens and shuts | one-shot |
| `implode` | Billboard, strokes pulled into one point | one-shot |
| `tongue_a`, `tongue_b` | Upright cards, tall flames. Mix both | one-shot |
| `splash` | Upright card, liquid or frost thrown up with droplets | one-shot |
| `dust_ring` | Ground card, pressure wave that rolls outward | one-shot |
| `arcs` | Billboard, electricity that jumps to a new path every second frame | one-shot |
| `fireball` | Billboard, fire that rolls up into lit smoke, 64 frames | one-shot |
| `ground_smoke` | Billboard, dust and smoke pushed out along the floor, 64 frames | one-shot |
| `vortex` | Upright card, funnel of torn wind, water, fire or sand | loop |
| `column` | Upright card, pillar of streaming strands | loop |
| `aura` | Upright card, shell of flames around a body | loop |
| `fire_loop` | Upright card, burning ground or body | loop |
| `whirl` | Ground or ceiling card, spiral arms that turn inward | loop |
| `accretion` | Billboard, black sphere with a bent disc of light | loop |
| `gate` | Facing card, open ring with rays inside | loop |

Large sheets, by name: `burst_hit`, `burst_ground_hit`, `dome_hit`, `spin_slash_hit`, `slash_tear_hit`, `cone_hit`, `crest_hit`, `rift_hit`, `implode_hit`, `tongue_a_hit`, `tongue_b_hit`, `splash_hit`, `dust_ring_hit`, `discharge_hit`, `crown_hit`, `wind_cut_hit`, `wind_orbit_hit`, `gust_bloom_hit`, `fracture_hit`, `glory_hit`, `wings_hit`, `ejecta_hit`, `ice_bloom_hit`, `fire_bloom_hit` and `ink_cut_hit`. With a middle part: `discharge_mid`, `crown_mid`, `wind_cut_mid`, `wind_orbit_mid`, `gust_bloom_mid`, `fracture_mid`, `glory_mid`, `wings_mid`, `ejecta_mid`, `ice_bloom_mid`, `fire_bloom_mid` and `ink_cut_mid`.

Shapes that live from their outline, such as lightning, glass, rays, wings, crystals and ink, are drawn frame by frame by [draw_flipbooks.py](../scripts/draw_flipbooks.py). Most other bodies are baked from Blender materials by [bake_materials.py](../scripts/bake_materials.py), as described in [From Unreal to Roblox](port.md). `splash`, `dust_ring` and `arcs` come from [sim_flipbooks.py](../scripts/sim_flipbooks.py), `fireball` and `ground_smoke` from [bake_volumes.py](../scripts/bake_volumes.py). The last two keep smoke in the lower half of the ramp and flame in the upper half, so give them a ramp whose lower half is dark, such as `burn` in the Blaze kit.

## Orientation

- **Upright cards** stand on their lower edge.
- **Velocity cards** point up in the file. Their head flies first.
- **Tiling strips** repeat along X and start at the left.
- **For Roblox** `bake_kit.py` turns strips and velocity cards, because the engine reads them along another axis. Upload its output, never a master.
- Use tiling strips for beams, trails and scrolling bands, never on a card.
- **Ground and facing cards** work at any angle. Turn every copy.

To change or add a master, edit its recipe in [paint_textures.py](../scripts/paint_textures.py) and run it with `--only`. The strokes themselves live in [brush.py](../scripts/brush.py). Recipes are deterministic, so the same script paints the same file.

## Fire (10)

| Texture | Use | Size |
| --- | --- | --- |
| `flame_tall` | Upright card, main tongue of a charge or mound | 512 × 512 |
| `flame_hook` | Upright card, a single tongue that hooks over | 512 × 512 |
| `flame_fork` | Upright card, three licks from one root | 512 × 512 |
| `flame_low` | Wide low card for burning ground | 512 × 512 |
| `fire_whip` | Tiling ribbon for a whip or flame trail | 1024 × 256 |
| `fire_arc` | Tiling strip for a dome rib, flames lean one way | 1024 × 256 |
| `fire_ring` | Ground card, ring of short flames seen from above | 512 × 512 |
| `fire_burst` | Billboard, curling strokes thrown out from a hit | 512 × 512 |
| `fire_spiral` | Ground or facing card, flames winding inward | 512 × 512 |
| `ember_trail` | Velocity card, a spark with a broken tail | 512 × 512 |

## Ice (9)

| Texture | Use | Size |
| --- | --- | --- |
| `crystal_face` | Tiling face texture for modelled crystals | 512 × 512 |
| `frost_fan` | Ground card, frost feathering outward on one side | 512 × 512 |
| `frost_ring` | Ground card, frost creeping out in a ring | 512 × 512 |
| `snowflake` | Sigil card or slow large particle | 512 × 512 |
| `ice_spike` | Upright card, one tall crystal for distance or cheap waves | 512 × 512 |
| `ice_cluster` | Upright card, uneven crystals from one root | 512 × 512 |
| `ice_shard` | Velocity card, thin splinter for a shatter | 512 × 512 |
| `ice_crack` | Ground card, fracture lines under a landing crystal | 512 × 512 |
| `frost_mist` | Tiling strip for cold air rolling along the floor | 1024 × 256 |

## Hits (10)

| Texture | Use | Size |
| --- | --- | --- |
| `star_four` | Billboard, the first frame of a clean hit | 512 × 512 |
| `star_uneven` | Billboard, heavier hit with one dominant direction | 512 × 512 |
| `cut_cross` | Billboard, two crossing cuts with split ends | 512 × 512 |
| `burst_lines` | Billboard, thin lines with an empty middle | 512 × 512 |
| `burst_half` | Upright card, lines thrown up from a surface | 512 × 512 |
| `cone` | Velocity card, spray leaving a hit on one side | 512 × 512 |
| `ring_broken` | Billboard, snap ring for a parry or landing | 512 × 512 |
| `scratch` | Billboard, three claw marks of different length | 512 × 512 |
| `petal_hit` | Billboard, curved petals for a softer hit | 512 × 512 |
| `impact_frame` | Full-screen overlay, 1 or 2 frames | 1024 × 576 |

## Beams (8)

| Texture | Use | Size |
| --- | --- | --- |
| `core` | Tiling beam, one loaded stroke with split edges | 1024 × 256 |
| `thin` | Tiling beam, telegraph or funnel line | 1024 × 128 |
| `braid` | Tiling beam, three strands crossing | 1024 × 256 |
| `streaks` | Tiling beam, broken fast lines | 1024 × 256 |
| `pillar` | Upright card, column with a pale side | 256 × 1024 |
| `fan` | Upright card, shafts opening from a point | 512 × 512 |
| `muzzle` | Velocity card, mouth of a beam | 512 × 512 |
| `end_splash` | Billboard, where a beam meets a surface | 512 × 512 |

## Lightning (8)

| Texture | Use | Size |
| --- | --- | --- |
| `bolt_strike` | Upright card, main strike with branches | 512 × 1024 |
| `bolt_thin` | Upright card, second frame of a strike | 512 × 1024 |
| `bolt_fork` | Billboard, short fork from a hand or weapon | 512 × 512 |
| `arc_ring` | Billboard, current running around a body | 512 × 512 |
| `spark_cluster` | Billboard, small discharge at a contact point | 512 × 512 |
| `bolt_band` | Tiling beam, swap between two offsets every other frame | 1024 × 256 |
| `net` | Billboard, static crawling over a surface | 512 × 512 |
| `ground_arc` | Ground card, current spreading after a strike | 512 × 512 |

## Water (8)

| Texture | Use | Size |
| --- | --- | --- |
| `crest` | Upright card, wave lip curling over | 512 × 512 |
| `splash_crown` | Upright card, crown splash from a landing | 512 × 512 |
| `splash_side` | Velocity card, sheet of water torn by speed | 512 × 512 |
| `water_ribbon` | Tiling ribbon, stream around a body | 1024 × 256 |
| `ripple` | Ground card, ripples drawn with broken arcs | 512 × 512 |
| `drop` | Particle, one drop with a tail | 512 × 512 |
| `whirl` | Ground card, whirlpool lines | 512 × 512 |
| `foam` | Tiling strip, foam along an edge | 1024 × 128 |

## Wind (8)

| Texture | Use | Size |
| --- | --- | --- |
| `slash_wide` | Facing card, main cut with a dry inner edge | 512 × 512 |
| `slash_thin` | Facing card, fast light cut | 512 × 512 |
| `slash_double` | Facing card, two offset cuts | 512 × 512 |
| `slash_straight` | Facing card, quick-draw line | 1024 × 256 |
| `gust` | Velocity card, speed lines around a dash | 512 × 512 |
| `spiral` | Upright card, updraft winding around a body | 512 × 512 |
| `wind_ribbon` | Tiling ribbon, clean sword trail | 1024 × 256 |
| `dust_curl` | Upright card, dust curling off a step | 512 × 512 |

## Earth (8)

| Texture | Use | Size |
| --- | --- | --- |
| `crack_radial` | Ground card, cracks under a slam | 512 × 512 |
| `crack_line` | Ground card, a fissure running forward | 1024 × 256 |
| `rock_face` | Tiling face texture for rocks and mounds | 512 × 512 |
| `ember_cracks` | Tiling glow mask for burning rock | 512 × 512 |
| `rubble` | Upright card, chips thrown from the ground | 512 × 512 |
| `dust_ring` | Ground card, dust pushed out by a landing | 512 × 512 |
| `stone_spike` | Upright card, rock tooth | 512 × 512 |
| `scar` | Ground card, gouge left by a blade | 1024 × 256 |

## Dark (8)

| Texture | Use | Size |
| --- | --- | --- |
| `ink_slash` | Facing card, loaded ink cut with spatter | 512 × 512 |
| `ink_splat` | Billboard, ink thrown from a cut | 512 × 512 |
| `tendril` | Upright card, reaching shadow | 512 × 512 |
| `ink_ribbon` | Tiling ribbon, ink trail behind a blade | 1024 × 256 |
| `void_ring` | Billboard, dark centre with a thin lit rim | 512 × 512 |
| `claw` | Facing card, five hooked marks | 512 × 512 |
| `bloom` | Ground card, shadow opening like a flower | 512 × 512 |
| `curse_mark` | Ground or facing sigil with torn edges | 512 × 512 |

## Holy (7)

| Texture | Use | Size |
| --- | --- | --- |
| `halo` | Ground or facing card, thin ring with ticks | 512 × 512 |
| `feather` | Slow particle, one feather | 512 × 512 |
| `shaft` | Upright card, soft light falling | 256 × 1024 |
| `sun_disc` | Facing card, small sun with uneven rays | 512 × 512 |
| `glint` | Billboard, one-frame shine on an edge | 512 × 512 |
| `wing` | Facing card, one wing of light | 512 × 512 |
| `cross_flare` | Billboard, vertical flare for judgement or revive | 512 × 1024 |

## Arcane (8)

| Texture | Use | Size |
| --- | --- | --- |
| `sigil_star` | Ground card, hand-drawn star that snaps in first | 512 × 512 |
| `sigil_ring` | Ground card, outer rings that arrive after the star | 512 × 512 |
| `sigil_core` | Ground card, inner marks that spin the other way | 512 × 512 |
| `rune_band` | Tiling strip of invented glyphs | 1024 × 128 |
| `rune` | Particle or card, single invented glyph | 512 × 512 |
| `orbit_strip` | Tiling strip, energy band circling a body | 1024 × 128 |
| `plate` | Facing card, hexagonal barrier piece | 512 × 512 |
| `eye` | Facing card, watching glyph | 512 × 512 |

## Explosions (7)

| Texture | Use | Size |
| --- | --- | --- |
| `rays` | Billboard, first two frames of a blast | 512 × 512 |
| `ball` | Billboard, painted blast body | 512 × 512 |
| `side` | Velocity card, blast pushed one way | 512 × 512 |
| `ring` | Ground card, pressure ring | 512 × 512 |
| `ground` | Upright card, blast rising from the floor | 512 × 512 |
| `column` | Upright card, tall rising blast | 512 × 1024 |
| `flash_petals` | Billboard, wide tapered petals | 512 × 512 |

## Smoke (7)

| Texture | Use | Size |
| --- | --- | --- |
| `puff_round` | Billboard, base smoke mass | 512 × 512 |
| `puff_torn` | Billboard, second variant with open edges | 512 × 512 |
| `curl` | Upright card, one drawn curl | 512 × 512 |
| `wisp` | Upright card, thin rising line | 256 × 1024 |
| `trail` | Tiling ribbon, smoke left by a projectile | 1024 × 256 |
| `ring` | Ground or facing card, rolling smoke ring | 512 × 512 |
| `steam` | Upright card, light steam strokes | 512 × 512 |

## Particles (7)

| Texture | Use | Size |
| --- | --- | --- |
| `stroke` | Velocity particle, the default spark | 256 × 256 |
| `comet` | Velocity particle, heavier head | 256 × 256 |
| `needle` | Velocity particle, hairline | 256 × 256 |
| `petal` | Slow particle, one petal | 256 × 256 |
| `glitter` | Twinkling particle | 256 × 256 |
| `ash` | Slow particle, torn flake | 256 × 256 |
| `bead` | Small round particle with a hard edge | 256 × 256 |
