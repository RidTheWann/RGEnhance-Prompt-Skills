# Detail lists

Write the list before building. Frames are at 30 fps. Every line answers: when, what, how it arrives, how it leaves.

## The list

1. **Idea.** One sentence. What happens to the target, and what is the picture people remember?
2. **Stance.** Pose, how long it holds, and the smallest motion that shows power gathering.
3. **Gather.** What is pulled in, from where, in how many uneven waves.
4. **Telegraph.** The mark that tells the target where danger lands, and when it is readable.
5. **Hold.** The pause before the snap, at least 8 frames for a heavy move. What still moves by a little?
6. **Snap.** The hit frame: silhouette, palest point, impact frames, hit-stop, camera kick, sound.
7. **Answer.** The second beat with a different shape, and a third that runs outward.
8. **Body.** What churns inside it, and the form that stands after the hit, such as a dome, a crown or open cuts. Its waves and its empty space.
9. **Contact.** Floor light, broken slabs, cracks, frost, thrown rocks and how they land.
10. **Remnant.** What stays, what it does while it cools.
11. **Exit.** The frame on which the screen is clean.
12. **Cheaper version.** What goes first on a weak device. Keep the telegraph and the hit.

## Blaze: Sunfall

*A small sun is wound out of fire, held for a breath, and thrown.* 212 frames. Hits at 62, 122 and 134. The last two stop the clock and creep on.

| Frames | What happens | Built from |
| --- | --- | --- |
| 3 to 64 | Crouch. A shell of flame closes around the caster and climbs on every pulse, stones lift off the floor, sparks are pulled in from eleven studs in six uneven waves | `tongue_a`, `fire_loop`, `stroke`, rocks |
| 13, 19, 30 | The sigil arrives in three snaps: star, outer ring, inner marks that turn the other way | `sigil_star`, `sigil_ring`, `sigil_core` |
| 41 to 63 | Whip of fire: two and a half turns that speed up unevenly and set the ground alight, then a crack at 62 | `fire_whip`, `braid`, `tongue_b`, `burst` |
| 64 to 105 | Seven strips orbit, climb and tighten, each with its own tilt and delay. Threads of light rise from the ring to the sun | `orbit_strip`, `thin` |
| 92 to 106 | The sun grows in three steps. A turning ring of fire opens around it, and flames are sucked in at 104 and 110 | `sun_disc`, `gate`, `implode`, `cone` |
| 107 to 117 | Hold. The stage goes dark and only the sun turns | dim |
| 119 to 122 | Throw: a stroke of light in three frames | `streaks`, `core` |
| 122, 123, 134 | Impact frames: lines on black, flat values, then ink lines on deep red | `impact_frame` |
| 122 to 150 | Dome of flame, first in four large frames. Four rings of floor slabs tilt away from it, ribs cross in four waves, rocks fly in front | `dome`, `fire_whip`, `burst_ground`, `fireball`, slabs, rocks |
| 134 to 156 | Second beat: a pillar of streaming fire breaks out of a second dome, then a wave of flares runs outward in three rings | `column`, `dome`, `burst_ground`, `tongue_a`, `tongue_b` |
| 124 to 208 | Burning mound: ten modelled rocks stack up, burn under lit smoke, cool and sink with the slabs | `rock_face`, `fire_loop`, `ground_smoke` |

## Frost: Frozen Crown

*Light pours into the ground, the ground answers in ice, and a second of silence breaks it.* 214 frames. Hits at 90, 94, 103, 107, 136 and 158, with a hit-stop on 107, 136 and 158. The break at 136 creeps on in slow motion.

| Frames | What happens | Built from |
| --- | --- | --- |
| 5 to 66 | Funnel of light: thin lines from a wide ring in the sky to one point, in five waves around a streaming column, with bands of frost and a blizzard turning around it | `column`, `vortex`, `thin`, `streaks`, `frost_mist` |
| 30, 41, 46, 61 | Frost spreads in four snaps. Each ring is larger, off centre and turned, and throws spray | `frost_ring`, `splash`, `frost_fan`, `snowflake` |
| 41 to 64 | Twenty-six small crystals follow the frost outward | modelled crystals |
| 90 to 107 | The crown: large crystals with smaller ones at their feet, in four groups, the tallest last. The floor breaks around them under a dome of frost | modelled crystals, slabs, `dome`, `burst_ground`, `splash` |
| 118 to 134 | Hold. The scene goes dark, four glints cross the points one after another, and light is drawn into the crown at 125 | `glint`, `glitter`, `implode` |
| 136, 137, 158 | Impact frames as the crown and later the ring break | `impact_frame`, `star_uneven` |
| 136 to 170 | A wide ring of cold cuts through the dome. Pre-cut pieces fly past the camera, brake, fall and shrink | `spin_slash`, `dome`, shatter pieces, `ice_shard`, `burst` |
| 148 to 176 | Second beat: a wider ring of sixteen crystals erupts and breaks at 158 | modelled crystals, `splash`, `tongue_a` |
| 140 to 208 | Snow and cold mist settle over the broken floor | `glitter`, `ground_smoke` |

## Crimson: Crimson Hour

*The cuts are already done. They open when the blade goes home.* 170 frames. Hits at 27, 31, 40, 42, 46, 57, 86 and 98, with a hit-stop on 27, 57, 86 and 98. The release at 86 creeps on in slow motion.

| Frames | What happens | Built from |
| --- | --- | --- |
| 2 to 25 | Draw stance. The camera cuts close at 13, a red shell burns and is swallowed again by 20, a glint on the guard at 22 | `aura`, `implode`, `fire_loop`, `glint` |
| 26 to 57 | Dash and six cuts with gaps of 4, 9, 2, 4 and 11 frames. Each cut has its own plane and tears at its outer edge. The fifth and sixth go all the way around | `slash_tear`, `spin_slash`, `slash_thin`, `cone`, `burst` |
| 60 to 85 | Silence under a red moon. Six thin lines hang in the air where the cuts were, petals fall, the blade slides home | `bead`, `thin`, `petal` |
| 86, 88 | Click. Every cut opens at once, the floor lifts in three rings, and a wound stays open in the air until 124 | `dome`, `spin_slash`, `rift`, `cut_cross`, slabs |
| 98 to 118 | Second beat: the ground splits along the path of the blade and flares run after it one by one | `slash_straight`, `tongue_a`, `splash` |
| 90 to 164 | Embers and petals drift, dark mist thins, a scar cools | `petal`, `scratch`, `ground_smoke` |

## Storm: Thunder Verdict

*The sky takes aim three times before it means it.* 200 frames. Hits at 34, 47, 55, 78, then six from 100 to 117, and 134.

| Frames | What happens | Built from |
| --- | --- | --- |
| 4 to 66 | Static climbs around the caster, arcs jump, stones lift. A cloud in three layers starts to turn overhead | `aura`, `arcs`, `whirl`, `ground_smoke` |
| 34, 47, 55 | Three warning strikes around the target, each with its own crater | bolts, `burst_ground`, `scar` |
| 67 to 77 | A faint leader creeps down, streamers rise from the ground, then one dark breath | bolt leader, `thin` |
| 78 to 91 | The strike. The same channel lights four times, weaker each time | bolt, `dome`, slabs |
| 100 to 117 | A ring of six strikes closes in, unevenly | bolts, `ground_arc` |
| 119 to 133 | The camera looks up from below while light gathers in the eye of the cloud | `implode`, `cross_flare` |
| 134 to 164 | The spear: a pillar with three bolts around it and a second, wider dome | `column`, bolts, `dome` |
| 142 to 196 | Arcs crawl over broken floor, sparks drift | `ground_arc`, `bead` |

## Tide: Drowned Moon

*The sea steps back before it falls.* 200 frames. Hits at 24, 40, 46, 90, 94, 101, 112 and 128.

| Frames | What happens | Built from |
| --- | --- | --- |
| 8 to 86 | A whirlpool opens under the target and climbs into a vortex in three steps, with ribbons that rise around it | `whirl`, `vortex`, `water_ribbon` |
| 69 to 89 | The water is pulled up and back until 86. Close shot of the caster, then three frames of quiet | `implode`, `ripple` |
| 90, 94, 101 | Three waves, each taller, each nearer | `crest`, `splash` |
| 112 | The last one lands. The clock stops and creeps on | `burst_ground`, `dome`, slabs |
| 128 to 156 | What fell comes up again, higher than the wave stood | `column`, `burst_ground` |
| 136 to 190 | Rain, ripples, mist | `needle`, `ripple`, `ground_smoke` |

## Gale: Sky Sever

*Three cuts to hold the storm still, one to end it.* 194 frames. Hits at 24, 35, 51, 86, 91, 98, 111 and 126.

| Frames | What happens | Built from |
| --- | --- | --- |
| 4 to 24 | Wind is breathed in, leaves turn | `gust`, `petal`, `aura` |
| 24, 35, 51 | The tornado climbs in three steps, closed by a swirl below and one above | `vortex`, `whirl`, `wind_ribbon` |
| 81 to 85 | Close shot, blade low | pose |
| 86, 91, 98 | Three cuts race around the funnel at different heights and tilts | `spin_slash`, `slash_tear` |
| 103 to 110 | Seen from below, one thin line drops through the sky | `thin` |
| 111 to 125 | The line opens. The tornado is thrown apart, a fissure runs on behind the target | `slash_tear`, `vortex`, `crack_line` |
| 126 to 190 | A dome and a wide ring close the move, leaves fall | `dome`, `spin_slash`, `petal` |

## Void: Hollow Star

*It eats until there is nothing left to hear.* 198 frames. Hits at 16, 34, 114 and 133.

| Frames | What happens | Built from |
| --- | --- | --- |
| 5 to 30 | Roots of shadow rise in a ring. A slit tears the air | `tendril`, `rift` |
| 34 to 92 | The star opens behind the slit and feeds on light, stone and floor | `accretion`, `whirl`, `implode`, slabs |
| 92 to 102 | It swells, then falls into one point | `accretion` |
| 104 to 113 | Nothing, for ten frames. One glint | `glint` |
| 114 to 132 | The blast: burst, dome, ring and ink | `burst`, `dome`, `gate`, `ink_splat` |
| 133 to 146 | Five smaller wounds open around it, one after another | `rift`, `tongue_a` |

## Radiant: Seventh Dawn

*Judgement is patient.* 196 frames. Hits at 14, 23, 31, seven lances from 40 to 67, 90 and 142.

| Frames | What happens | Built from |
| --- | --- | --- |
| 14, 23, 31 | Three gates open in the sky, one behind the other. Shafts of light fall through the dust | `gate`, `shaft`, `ring_broken` |
| 40 to 67 | Seven lances fence the target in and stay | `streaks`, `core`, `burst_ground` |
| 77 to 89 | A hairline of light, silence, a bulge that races down it | `thin`, `cone` |
| 90 to 138 | The pillar slams, holds, and thins in steps while rings slide down it | `column`, `gate`, `dome` |
| 142 to 194 | A second dawn opens outward, then feathers and motes | `dome`, `spin_slash`, `feather` |

## Terra: Grave of Giants

*The floor remembers who is buried in it.* 204 frames. Hits at 14, 40, 47, 55, 92 and 130.

| Frames | What happens | Built from |
| --- | --- | --- |
| 4 to 30 | Grit hops, the stamp, a fissure with spikes at its heels | `burst_ground`, `crack_line`, modelled stone |
| 40, 47, 55 | Basalt closes around the target in three groups | modelled stone, `ground_smoke` |
| 62 to 91 | A shadow shrinks on the floor, the camera looks up, sparks fall ahead of something large | `bead`, `needle` |
| 92 to 110 | A colossal sword lands. Four rings of floor tilt away, dust rolls | modelled sword, `dome`, slabs |
| 100 to 129 | It heats from inside | `fire_loop`, `implode` |
| 130 to 200 | It breaks, and what it held down comes up | shatter pieces, `column`, `fireball` |
