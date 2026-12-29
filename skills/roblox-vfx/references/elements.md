# Elements

How each element behaves, what makes it believable and what makes it cheap. Frames are at 30 fps. The physics gives the cue, the timing is a starting point. Each section names the kit that uses it.

## Lightning (`storm`)

- **Cue:** a faint, branched leader creeps down. Then the whole channel is there at once, brightest on its first frame. After a pause the same channel lights again, without branches, weaker each time.
- **Beats:** cloud turns, warning strikes at uneven gaps, leader for about ten frames, one dark breath, the strike, two or three restrikes, arcs that crawl over the floor.
- **Build:** the `bolt` layer keeps one path per strike. `leader` is its warning, `strikes` its restrikes with their strength.
- **Cheap:** a bolt that grows into the picture, smooth motion, a new random path for every flicker, or a whole screen that strobes.

## Water (`tide`)

- **Cue:** size is slowness. A first splash frame is small but complete and spiky, opens fast, then hangs at its top. In a breaking wave the lip runs ahead of the wave, and the splash after the landing rises higher than the wave stood.
- **Beats:** water gathers and turns, the sea draws back, waves that each stand taller, the landing, the higher second splash, rain.
- **Build:** `crest` for the wave, `burst_ground` and `splash` for the landing, `column` for the second rise.
- **Cheap:** round blobs, one constant speed, water that fades instead of tearing into sheets, strings and drops.

## Wind (`gale`)

- **Cue:** wind shows itself through what it carries. The wall of a tornado turns fastest at the edge of its core and slower outside. It is born from a swirl at the ground and leaves foot first.
- **Beats:** dust and leaves turn, the funnel climbs in three steps, a still moment, the cuts, the split.
- **Build:** `vortex` in two or three sizes with the outer one darker, ribbons that climb, `whirl` on the floor and under the cloud to close the open ends, leaves and rocks.
- **Cheap:** pale transparent swirls with nothing inside them, a funnel without floor contact.

## Void (`void`)

- **Cue:** a truly black disc, a thin pale ring around it, a disc of matter whose far side bends over the top, and one side brighter than the other. Inner matter is faster than outer matter.
- **Beats:** a slit, the hole behind it, feeding, a sudden overshoot, collapse to a point, real silence, the blast.
- **Build:** `accretion` with `light` at 0 so that the centre stays black, `whirl` behind it, `implode` again and again, rocks and slabs that lift.
- **Cheap:** a purple ball. Without black it is only a light.

## Holy (`radiant`)

- **Cue:** light from above falls in parallel shafts that are only visible in dust. Order is part of the look: rings, symmetry, marks that draw themselves.
- **Beats:** something opens above, a mark below, lances that fence the target in, a hairline of light, a bulge that races down it, the pillar, thinning in steps, motes that rise.
- **Build:** `gate` seen from below, `column` in two sizes, rings that slide down the pillar, feathers last.
- **Cheap:** a yellow beam that fades in and out.

## Earth (`terra`)

- **Cue:** nothing appears without a cause. The floor cracks and grit hops before stone comes. A heavy impact throws a thin open cone at about sixty degrees, not a round puff, and its foot runs outward and brakes hard.
- **Beats:** a stamp, a fissure with stone at its heels, a cage, a growing shadow, the weight, dust that rolls, heat from inside.
- **Build:** modelled stone that overshoots and settles, `drop` for the falling piece, `burst_ground`, slabs in four rings, `ground_smoke`.
- **Cheap:** brown particles. Mass needs meshes, a shadow and time to settle.

## Fire (`blaze`)

- **Cue:** separate tongues that narrow, sway and break off at the tip. The palest part sits low, the tip is dark red.
- **Beats:** pulses while charging, a body with ribs, a second eruption, burning ground under dark smoke.
- **Build:** `aura`, `tongue_a`, `tongue_b` and `fire_loop` for bodies, `dome` and `burst` for hits, `fireball` for smoke with light in it.
- **Cheap:** orange fog, feet in a straight line.

## Ice (`frost`)

- **Cue:** ice grows in jumps and stops dead. It breaks into pieces with flat faces.
- **Beats:** cold gathers, frost spreads in waves, crystals in groups with the tallest last, a hold, the shatter.
- **Build:** modelled crystals with pre-cut pieces, `splash` in a deep blue ramp, `frost_ring` on the floor.
- **Cheap:** transparent blue plastic, crystals that slide up at one speed.

## Blade (`crimson`)

- **Cue:** most of the arc is there on the first frame, and the tail tears before the head. The bright rim is thinner than you think.
- **Beats:** stillness, uneven cuts on different planes, silence, one release.
- **Build:** `slash_tear` for a cut seen from the front, `spin_slash` for one that goes round the body, `cone` for the push behind a dash.
- **Cheap:** the same crescent at the same angle for every cut.

## One element, many moves

Changing the ramp does not make a new move. A new move needs its own silhouette, its own motion, its own exit and at least its own main body. Ultimates also need company: a light hit, a heavy hit, a block, a dash and a landing in the same shapes and colours.
