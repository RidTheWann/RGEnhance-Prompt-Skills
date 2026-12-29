# Elements

How each element behaves, what makes it believable and what makes it cheap. Frames are at 30 fps. The physics gives the cue, the timing is a starting point. Each section names the kit that uses it.

## Lightning (`storm`)

- **Cue:** a faint, branched leader creeps down. Then the whole channel is there at once, brightest on its first frame. After a pause the same channel lights again, without branches, weaker each time.
- **Beats:** cloud turns, warning strikes at uneven gaps, leader for about ten frames, one dark breath, the strike, two or three restrikes, arcs that crawl over the floor.
- **Shape:** jagged, branched, rooted in the ground. Nothing round.
- **Build:** the `bolt` layer keeps one path per strike. `leader` is its warning, `strikes` its restrikes with their strength. Let bolts jump sideways to walls and pillars first. `discharge` answers from the floor, `net` and `ground_arc` lie on it.
- **Cheap:** a bolt that grows into the picture, smooth motion, a new random path for every flicker, or a whole screen that strobes.

## Water (`tide`)

- **Cue:** size is slowness. A first splash frame is small but complete and spiky, opens fast, then hangs at its top. In a breaking wave the lip runs ahead of the wave, and the splash after the landing rises higher than the wave stood.
- **Beats:** water gathers and turns, the sea draws back, waves that each stand taller, the landing, the higher second splash, rain.
- **Shape:** curved and heavy, with lips, fingers and drops.
- **Build:** `crest` for the wave, `crown` and `splash` for the landing, `column` for the second rise, thick ribbons for water that climbs. Foam and ripples take the floor. No embers at all.
- **Cheap:** round blobs, one constant speed, water that fades instead of tearing into sheets, strings and drops.

## Wind (`gale`)

- **Cue:** wind shows itself through what it carries. The wall of a tornado turns fastest at the edge of its core and slower outside. It is born from a swirl at the ground and leaves foot first.
- **Beats:** dust and leaves turn, the funnel climbs in three steps, a still moment, the cuts, the split.
- **Shape:** long bent lines that roll up at their ends, with a lot of air between them.
- **Build:** `vortex` in two or three sizes with the outer one darker, `wind_orbit` for lines that race around a body, `wind_cut` for a gust that cuts, `gust_bloom` on the floor and in the sky. Leaves and streaks carry the force.
- **Cheap:** pale transparent swirls with nothing inside them, a funnel without floor contact.

## Void (`void`)

- **Cue:** a truly black disc, a thin pale ring around it, a disc of matter whose far side bends over the top, and one side brighter than the other. Inner matter is faster than outer matter.
- **Beats:** a slit, the hole behind it, feeding, a sudden overshoot, collapse to a point, real silence, the blast.
- **Shape:** a perfect black hole, and glass around it that breaks.
- **Build:** `accretion` with `light` at 0 so that the centre stays black, `whirl` behind it, `implode` again and again, rocks and slabs that lift. `fracture` for the blast, splinters instead of embers, `rift` for what stays open.
- **Cheap:** a purple ball. Without black it is only a light.

## Holy (`radiant`)

- **Cue:** light from above falls in parallel shafts that are only visible in dust. Order is part of the look: rings, symmetry, marks that draw themselves.
- **Beats:** something opens above, a mark below, lances that fence the target in, a hairline of light, a bulge that races down it, the pillar, thinning in steps, motes that rise.
- **Shape:** straight, symmetrical, drawn with a ruler. The floor stays whole.
- **Build:** `gate` seen from below, a sheaf of `shaft` and `core` beams for the pillar, `glory` whole in the air behind it and flat on the floor as a seal, `wings` for the last hit, feathers and crosses of light. Film it from the front.
- **Cheap:** a yellow beam that fades in and out.

## Earth (`terra`)

- **Cue:** nothing appears without a cause. The floor cracks and grit hops before stone comes. A heavy impact throws a thin open cone at about sixty degrees, not a round puff, and its foot runs outward and brakes hard.
- **Beats:** a stamp, a fissure with stone at its heels, a cage, a growing shadow, the weight, dust that rolls, heat from inside.
- **Shape:** low, wide and lumpy, with chunks that fall back.
- **Build:** modelled stone that overshoots and settles, `drop` for the falling piece, `ejecta`, slabs in four rings, `ground_smoke`. For the last hit, let the ground itself be the shape: a bank of blunt, heavy blocks that tears across the arena. Thin pointed slabs read as ice. Molten stone flies in arcs under strong gravity.
- **Cheap:** brown particles. Mass needs meshes, a shadow and time to settle.

## Fire (`blaze`)

- **Cue:** separate tongues that narrow, sway and break off at the tip. The palest part sits low, the tip is dark red.
- **Beats:** pulses while charging, a body with ribs, a second eruption, burning ground under dark smoke.
- **Shape:** tongues that lick upward and a cloud that rolls over itself.
- **Build:** `aura`, `tongue_a`, `tongue_b` and `fire_loop` for bodies, a row of tongues that runs away from the caster for a hit, `fire_bloom` for the last one, `fireball` for smoke with light in it. Embers belong here.
- **Cheap:** orange fog, feet in a straight line.

## Ice (`frost`)

- **Cue:** ice grows in jumps and stops dead. It breaks into pieces with flat faces.
- **Beats:** cold gathers, frost spreads in waves, crystals in groups with the tallest last, a hold, the shatter.
- **Shape:** spikes with flat planes and pale edges.
- **Build:** modelled crystals with pre-cut pieces, `ice_bloom` for what stabs out around them, `splash` in a deep blue ramp, `frost_ring` and `ice_crack` on the floor, shards and glitter in the air. A second beat needs another direction: two crystals back to back make a lance that falls from the sky with `drop`.
- **Cheap:** transparent blue plastic, crystals that slide up at one speed.

## Blade (`crimson`)

- **Cue:** most of the arc is there on the first frame, and the tail tears before the head. The bright rim is thinner than you think.
- **Beats:** stillness, uneven cuts on different planes, silence, one release.
- **Shape:** straight, long and thin, in dry ink. One curve among them at most.
- **Build:** `ink_cut` for a cut that opens into a gap, `slash_tear` for a short crescent between them. Give neighbours another angle, another length and another kind. Petals and ink flecks fly, the floor splits along the blade.
- **Cheap:** the same crescent at the same angle for every cut.

## One element, many moves

Changing the ramp does not make a new move. A new move needs its own silhouette, its own motion, its own exit and its own main body. The hit matters most: a dome, a radial burst and a dust ring under every hit make nine moves look like one, however different their openings are. Change six things per element: the body of the hit, the shape of its cuts, the bits that fly, what the floor does, how it leaves, and where the camera stands. [compare_kits.py](../scripts/compare_kits.py) tells you when two moves are alike without their colour. Ultimates also need company: a light hit, a heavy hit, a block, a dash and a landing in the same shapes and colours.
