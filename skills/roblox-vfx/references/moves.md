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

*A small sun is wound out of fire, held for a breath, and thrown.* 212 frames. Hits at 62, 122 and 134, with a hit-stop on the last two.

| Frames | What happens | Built from |
| --- | --- | --- |
| 3 to 40 | Crouch. Fire climbs around the caster on every pulse, stones lift off the floor, sparks are pulled in from eleven studs in six uneven waves | `tongue_a`, `fire_loop`, `stroke`, rocks |
| 13, 19, 30 | The sigil arrives in three snaps: star, outer ring, inner marks that turn the other way | `sigil_star`, `sigil_ring`, `sigil_core` |
| 41 to 63 | Whip of fire: two and a half turns that speed up unevenly and set the ground alight, then a crack at 62 | `fire_whip`, `braid`, `tongue_b`, `burst` |
| 64 to 105 | Seven strips orbit, climb and tighten, each with its own tilt and delay. Threads of light rise from the ring to the sun | `orbit_strip`, `thin` |
| 92 to 106 | The sun grows in three steps. Its corona is torn gusts, not a glow | `sun_disc`, `cone`, `burst_lines` |
| 107 to 117 | Hold. The stage goes dark and only the sun turns | dim |
| 119 to 122 | Throw: a stroke of light in three frames | `streaks`, `core` |
| 122, 123, 134 | Impact frames: lines on black, flat values, then ink lines on deep red | `impact_frame` |
| 122 to 150 | Dome of flame. Four rings of floor slabs tilt away from it, ribs cross in four waves, rocks fly in front | `fire_whip`, `burst_ground`, `fireball`, slabs, rocks |
| 134 to 156 | Second beat: a pillar breaks out of the dome, then a wave of flares runs outward in three rings | `pillar`, `tongue_a`, `tongue_b` |
| 124 to 208 | Burning mound: ten modelled rocks stack up, burn under lit smoke, cool and sink with the slabs | `rock_face`, `fire_loop`, `ground_smoke` |

## Frost: Frozen Crown

*Light pours into the ground, the ground answers in ice, and a second of silence breaks it.* 214 frames. Hits at 90, 94, 103, 107, 136 and 158, with a hit-stop on 107, 136 and 158.

| Frames | What happens | Built from |
| --- | --- | --- |
| 5 to 66 | Funnel of light: thin lines from a wide ring in the sky to one point, in five waves, with bands of frost turning around it | `thin`, `streaks`, `cone`, `frost_mist` |
| 30, 41, 46, 61 | Frost spreads in four snaps. Each ring is larger, off centre and turned, and throws spray | `frost_ring`, `splash`, `frost_fan`, `snowflake` |
| 41 to 64 | Twenty-six small crystals follow the frost outward | modelled crystals |
| 90 to 107 | The crown: large crystals with smaller ones at their feet, in four groups, the tallest last. The floor breaks around them | modelled crystals, slabs, `splash`, `tongue_a` |
| 118 to 134 | Hold. The scene goes dark, four glints cross the points one after another | `glint`, `glitter` |
| 136, 137, 158 | Impact frames as the crown and later the ring break | `impact_frame`, `star_uneven` |
| 136 to 170 | Pre-cut pieces fly past the camera, brake, fall and shrink | shatter pieces, `ice_shard`, `burst` |
| 148 to 176 | Second beat: a wider ring of sixteen crystals erupts and breaks at 158 | modelled crystals, `splash`, `tongue_a` |
| 140 to 208 | Snow and cold mist settle over the broken floor | `glitter`, `ground_smoke` |

## Crimson: Crimson Hour

*The cuts are already done. They open when the blade goes home.* 170 frames. Hits at 27, 31, 40, 42, 46, 57, 86 and 98, with a hit-stop on 27, 57, 86 and 98.

| Frames | What happens | Built from |
| --- | --- | --- |
| 2 to 25 | Draw stance. The camera cuts close at 13, red fire licks upward, a glint on the guard at 22 | `fire_loop`, `needle`, `glint` |
| 26 to 57 | Dash and six cuts with gaps of 4, 9, 2, 4 and 11 frames. Each cut has its own plane and tears at its outer edge | `slash_tear`, `slash_thin`, `cone`, `burst` |
| 60 to 85 | Silence under a red moon. Six thin lines hang in the air where the cuts were, petals fall, the blade slides home | `bead`, `thin`, `petal` |
| 86, 88 | Click. Every cut opens at once, the floor lifts in three rings | `cut_cross`, `slash_tear`, `burst_ground`, slabs |
| 98 to 118 | Second beat: the ground splits along the path of the blade and flares run after it one by one | `slash_straight`, `tongue_a`, `splash` |
| 90 to 164 | Embers and petals drift, dark mist thins, a scar cools | `petal`, `scratch`, `ground_smoke` |
