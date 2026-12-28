# Detail lists

Write the list before building. Frames are at 30 fps. Every line answers: when, what, how it arrives, how it leaves.

## The list

1. **Idea.** One sentence. What happens to the target, and what is the picture people remember?
2. **Stance.** Pose, how long it holds, and the smallest motion that shows power gathering.
3. **Gather.** What is pulled in, from where, in how many uneven waves.
4. **Telegraph.** The mark that tells the target where danger lands, and when it is readable.
5. **Hold.** The pause before the snap, at least 8 frames for a heavy move. What still moves by a little?
6. **Snap.** The hit frame: silhouette, palest point, impact frames, camera kick, sound.
7. **Answer.** The second beat with a different shape.
8. **Body.** The form that stands after the hit, such as a dome, a crown or open cuts. Its waves and its empty space.
9. **Contact.** Floor light, cracks, frost, thrown pieces.
10. **Remnant.** What stays, what it does while it cools.
11. **Exit.** The frame on which the screen is clean.
12. **Cheaper version.** What goes first on a weak device. Keep the telegraph and the hit.

## Blaze: Sunfall

*A small sun is wound out of fire, held for a breath, and thrown.* 180 frames. Hits at 62, 122, 125 and 134.

| Frames | What happens | Built from |
| --- | --- | --- |
| 3 to 40 | Crouch. Sparks pulled in from ten studs in six uneven waves, small hooked flames around the feet | `stroke`, `flame_hook`, `needle` |
| 13, 19, 30 | The sigil arrives in three snaps: star, outer ring, inner marks that turn the other way | `sigil_star`, `sigil_ring`, `sigil_core` |
| 41 to 63 | Whip of fire: two and a half turns that speed up unevenly, then a crack at 62 | `fire_whip`, `thin`, `comet`, `star_uneven` |
| 64 to 105 | Five strips orbit, climb and tighten. They start 0, 5, 7, 15 and 19 frames apart | `orbit_strip`, `thin` |
| 92 to 106 | The sun grows in three steps, never smoothly | `sun_disc`, `burst_lines` |
| 106 to 117 | Hold. The floor darkens and only the sun turns | dim |
| 119 to 122 | Throw: a stroke of light in three frames | `streaks`, `core` |
| 122, 123, 125 | Impact frames: lines on black, two flat values, then ink lines on deep red | `impact_frame` |
| 123 to 156 | Dome of flame. Ribs cross each other in four waves, then drain along their length | `fire_whip`, `fire_arc`, `flame_tall` |
| 123 to 176 | Burning mound: ten modelled rocks with glowing cracks stack up in seven steps, burn and sink | `rock_face`, `flame_fork`, `flame_low`, `steam` |

## Frost: Frozen Crown

*Light pours into the ground, the ground answers in ice, and a second of silence breaks it.* 186 frames. Hits at 90, 94, 103, 107, 136 and 139.

| Frames | What happens | Built from |
| --- | --- | --- |
| 5 to 63 | Funnel of light: thin lines from a wide ring in the sky to one point, in five waves | `thin`, `streaks`, `needle` |
| 30, 41, 46, 61 | Frost spreads in four snaps. Each ring is larger, off centre and turned | `frost_ring`, `frost_fan`, `snowflake` |
| 41 to 64 | Twelve small crystals follow the frost outward | modelled crystals |
| 90 to 107 | The crown: large crystals in four groups, the tallest last. Each overshoots and settles in 4 frames | modelled crystals, `burst_half`, `ice_shard` |
| 118 to 134 | Hold. The scene goes dark, three glints cross the points one after another | `glint`, `glitter` |
| 136, 137, 139 | Impact frames as the crown breaks | `impact_frame`, `star_uneven` |
| 136 to 170 | 176 pre-cut pieces fly, brake, fall and shrink. Cold drifts over the floor | shatter pieces, `ice_shard`, `curl` |

## Crimson: Crimson Hour

*The cuts are already done. They open when the blade goes home.* 150 frames. Hits at 27, 31, 40, 42, 46, 57, 86 and 88.

| Frames | What happens | Built from |
| --- | --- | --- |
| 2 to 25 | Draw stance, held for 17 frames. A glint on the guard at 22 | `tendril`, `needle`, `glint` |
| 26 to 57 | Dash and six cuts with gaps of 4, 9, 2, 4 and 11 frames. Each cut has its own plane and size | `slash_straight`, `slash_wide`, `slash_thin`, `slash_double` |
| 60 to 85 | Silence. Four thin lines hang in the air where the cuts were, petals fall, the blade slides home | `thin`, `petal` |
| 86, 88 | Click. Every cut opens at once, in two flat-value impact frames with one normal frame between them | `cut_cross`, `slash_wide`, `ink_splat` |
| 88 to 144 | Drops fall and stay near the floor, petals drift, a scar cools | `comet`, `scratch`, `petal` |
