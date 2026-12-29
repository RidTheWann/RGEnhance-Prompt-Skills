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
| 92 to 106 | The sun grows in three steps. Flames are sucked in at 104 and 110 | `sun_disc`, `implode`, `cone` |
| 107 to 117 | Hold. The stage goes dark and only the sun turns | dim |
| 119 to 122 | Throw: a stroke of light in three frames | `streaks`, `core` |
| 122, 123, 134 | Impact frames: lines on black, flat values, then ink lines on deep red | `impact_frame` |
| 122 to 150 | The sun breaks on the floor and runs away from the caster, each row of flames taller than the last. Slabs tilt, rocks fly in front | `burst`, `tongue_a`, `tongue_b`, `cone`, `fireball`, slabs, rocks |
| 134 to 156 | Second beat: a cloud of fire rolls over itself on a neck of flame. Flares run outward in three rings | `fire_bloom`, `tongue_a`, `tongue_b` |
| 124 to 208 | Burning mound: ten modelled rocks stack up, burn under lit smoke, cool and sink with the slabs | `rock_face`, `fire_loop`, `ground_smoke` |

## Frost: Frozen Crown

*Light pours into the ground, the ground answers in ice, and a second of silence breaks it.* 214 frames. Hits at 90, 94, 103, 107, 136 and 158, with a hit-stop on 107, 136 and 158. The break at 136 creeps on in slow motion.

| Frames | What happens | Built from |
| --- | --- | --- |
| 5 to 66 | Funnel of light: thin lines from a wide ring in the sky to one point, in five waves, with bands of frost turning around it | `thin`, `streaks`, `frost_mist` |
| 30, 41, 46, 61 | Frost spreads in four snaps. Each ring is larger, off centre and turned, and throws spray | `frost_ring`, `splash`, `frost_fan`, `snowflake` |
| 41 to 64 | Twenty-six small crystals follow the frost outward | modelled crystals |
| 90 to 107 | The crown: large crystals with smaller ones at their feet, in four groups, the tallest last. The floor breaks around them and spikes stab out between them | modelled crystals, slabs, `ice_bloom`, `splash` |
| 118 to 134 | Hold. The scene goes dark, four glints cross the points one after another | `glint`, `glitter` |
| 136, 137, 158 | Impact frames as the crown breaks and the first lance lands | `impact_frame`, `star_uneven` |
| 136 to 170 | Spikes twice as tall as a house fill the picture, some of them modelled so that they come toward the camera. They hold for a breath and break from their tips. Pre-cut pieces fly past the camera, brake, fall and shrink | `ice_bloom`, `frost_ring`, shatter pieces, `ice_shard` |
| 148 to 158 | A low ring of sixteen crystals comes up around the wreck and breaks | modelled crystals, `splash` |
| 158 to 205 | Second beat: five lances of ice fall from the sky, point first, at uneven moments. They stand for a breath at 169, then go to pieces | modelled crystals with `drop`, `ice_crack`, `ice_shard` |
| 140 to 208 | Snow and cold mist settle over the broken floor | `glitter`, `ground_smoke` |

## Crimson: Crimson Hour

*The cuts are already done. They open when the blade goes home.* 170 frames. Hits at 27, 31, 40, 42, 46, 57, 86 and 98, with a hit-stop on 27, 57, 86 and 98. The release at 86 creeps on in slow motion.

| Frames | What happens | Built from |
| --- | --- | --- |
| 2 to 25 | Draw stance. The camera cuts close at 13, a red shell burns and is gone by 20, a glint on the guard at 22 | `aura`, `fire_loop`, `glint` |
| 26 to 57 | Dash and six cuts with gaps of 4, 9, 2, 4 and 11 frames. Long straight cuts in dry ink with two short crescents between them, each at its own angle | `ink_cut`, `slash_tear`, `cone` |
| 60 to 85 | Silence under a red moon. Six thin lines hang in the air where the cuts were, petals fall, the blade slides home | `bead`, `thin`, `petal` |
| 86, 88 | Click. Seen past the shoulder of the swordsman: five long cuts open one after another across the whole picture | `ink_cut`, `cut_cross`, `scratch`, `petal` |
| 98 to 118 | Second beat: one upright cut from floor to sky. The ground opens along the path of the blade and flares run after it | `ink_cut`, slabs in two rows, `tongue_a` |
| 90 to 164 | Embers and petals drift, dark mist thins, a scar cools | `petal`, `scratch`, `ground_smoke` |

## Storm: Thunder Verdict

*The sky takes aim three times before it means it.* 200 frames. Hits at 34, 47, 55, 78, then six from 100 to 117, and 134.

| Frames | What happens | Built from |
| --- | --- | --- |
| 4 to 66 | Arcs jump around the caster, stones lift. A cloud in three layers starts to turn overhead | `arcs`, `whirl`, `ground_smoke` |
| 34, 47, 55 | Three warning strikes around the target, each answered from the ground | bolts, `discharge`, `scar` |
| 67 to 77 | A faint leader creeps down, streamers rise from the ground, then one dark breath | bolt leader, `thin` |
| 78 to 97 | The strike, seen from close and low. The same channel lights four times, and bolts jump sideways to the pillars, one after another | bolts, `discharge`, `net`, `ground_arc` |
| 100 to 117 | A ring of six strikes closes in, unevenly | bolts, `discharge` |
| 119 to 133 | The camera looks up from below while bolts from every side feed the eye of the cloud | bolts, `arcs`, `cross_flare` |
| 134 to 168 | The spear: three channels in one place, and a tree of lightning stands up out of the floor | bolts, `discharge`, `net` |
| 142 to 196 | Arcs crawl over broken floor, sparks drift | `ground_arc`, `bead` |

## Tide: Drowned Moon

*The sea steps back before it falls.* 200 frames. Hits at 24, 40, 46, 90, 94, 101, 112 and 128.

| Frames | What happens | Built from |
| --- | --- | --- |
| 8 to 86 | A whirlpool opens under the target and sends up thick coils of water that carry the target | `whirl`, `water_ribbon`, `splash` |
| 69 to 89 | The water is pulled up and back until 86. Close shot of the caster, then quiet | `stroke`, `ripple` |
| 90, 94, 101 | Three waves, each taller, each nearer | `crest`, `splash` |
| 112 to 127 | The last one lands. The clock stops and creeps on, a crown of water stands up and sheds its drops | `crown`, `splash`, `foam` |
| 128 to 156 | What fell comes up again, higher than the wave stood, seen from behind the target | `column`, `crown`, `splash` |
| 136 to 190 | Rain, ripples, mist | `needle`, `ripple`, `ground_smoke` |

## Gale: Sky Sever

*Three cuts to hold the storm still, one to end it.* 194 frames. Hits at 24, 35, 51, 86, 91, 98, 111 and 126.

| Frames | What happens | Built from |
| --- | --- | --- |
| 4 to 24 | Wind is breathed in, leaves turn, lines of wind circle the caster | `gust`, `petal`, `wind_orbit` |
| 24, 35, 51 | The tornado climbs in three steps, closed by a pinwheel below and one above | `vortex`, `gust_bloom`, `wind_ribbon` |
| 81 to 85 | Close shot, blade low | pose |
| 86, 91, 98 | Three cuts race around the funnel at different heights and tilts | `wind_orbit`, `wind_cut` |
| 103 to 110 | Seen from below, one thin line drops through the sky | `thin` |
| 111 to 125 | The line opens. The tornado is thrown apart, and the floor opens in one long line behind the target | `wind_cut`, `gust_bloom`, `vortex`, slabs in two rows |
| 126 to 190 | Seen from above: a pinwheel the size of the arena spreads and thins, leaves fall | `gust_bloom`, `wind_orbit`, `petal` |

## Void: Hollow Star

*It eats until there is nothing left to hear.* 198 frames. Hits at 16, 34, 114 and 133.

| Frames | What happens | Built from |
| --- | --- | --- |
| 5 to 30 | Roots of shadow rise in a ring. A slit tears the air | `tendril`, `rift` |
| 34 to 92 | The star opens behind the slit and feeds on light, stone and floor | `accretion`, `whirl`, `implode`, slabs |
| 92 to 102 | It swells, then falls into one point | `accretion` |
| 104 to 113 | Nothing, for ten frames. One glint | `glint` |
| 114 to 132 | Seen from behind the caster, the air breaks like glass around a black hole. Panes come loose and fall | `fracture`, `void_ring`, `ice_shard`, crystal pieces |
| 133 to 146 | Five smaller wounds open around it, one after another | `rift` |

## Radiant: Seventh Dawn

*Judgement is patient.* 196 frames. Hits at 14, 23, 31, seven lances from 40 to 67, 90 and 142.

| Frames | What happens | Built from |
| --- | --- | --- |
| 14, 23, 31 | Three gates open in the sky, one behind the other. Shafts of light fall through the dust | `gate`, `shaft`, `ring_broken` |
| 40 to 67 | Seven lances fence the target in and stay, each with its own star | `streaks`, `core`, `glory` |
| 77 to 89 | A hairline of light, silence, a bulge that races down it | `thin` |
| 90 to 127 | Seen from the front: a sheaf of straight light, a star behind it and a seal on the floor. Nothing breaks | `shaft`, `core`, `glory`, `gate`, `sigil_ring` |
| 142 to 194 | Wings open behind the caster, hold, and shed their feathers from the tips | `wings`, `glory`, `feather` |

## Terra: Grave of Giants

*The floor remembers who is buried in it.* 204 frames. Hits at 14, 40, 47, 55, 92 and 130.

| Frames | What happens | Built from |
| --- | --- | --- |
| 4 to 30 | Grit hops, the stamp, a fissure with spikes at its heels | `ejecta`, `crack_line`, modelled stone |
| 40, 47, 55 | Basalt closes around the target in three groups | modelled stone, `ejecta`, `ground_smoke` |
| 62 to 91 | A shadow shrinks on the floor, the camera looks up, sparks fall ahead of something large | `bead`, `needle` |
| 92 to 110 | A colossal sword lands. Four rings of floor tilt away, a cone of clods goes up and comes down | modelled sword, `ejecta`, slabs |
| 100 to 129 | It heats from inside | `fire_loop`, `stroke` |
| 130 to 200 | It breaks, and a bank of bedrock tears across the arena, away from the caster, with lava in its seams and molten rock in arcs above it | modelled bedrock, shatter pieces, `comet`, `fire_loop` |
