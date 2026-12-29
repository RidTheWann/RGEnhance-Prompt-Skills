# Craft notes

What separates a modern move from a kid's game. Each rule has a sign that it is broken and a fix.

## Shape

- **Lines, not blobs.** *Sign:* the hit frame is a round glow with fuzzy edges. *Fix:* replace it with 8 to 20 tapered strokes of three clearly different lengths. Leave the centre small and the space between strokes dark.
- **No stamps.** *Sign:* a perfect circle, a mirrored star or the same card twice side by side. *Fix:* build rings from three to seven arcs with gaps, turn and scale every copy, mirror every second card, and mix two textures in one role.
- **Big, medium, small.** *Sign:* all particles have one size. *Fix:* one dominant shape, a few medium ones, many hairlines. Use `vary` with a range of at least two to one.
- **One body per element.** *Sign:* put the main hits of a pack side by side in grey and they are the same picture. *Fix:* give every element a body that no other one uses. A large one-shot may appear in two moves, never in more.
- **Rings and domes are defaults.** *Sign:* a round slash, a half sphere, a radial burst from one point on the floor. *Fix:* give the hit a direction, a slope or a hole. Fire runs away from the caster, stone tears a ridge across the arena, cuts cross at uneven angles, a halo hangs whole in the air.
- **Big things need their own mesh.** *Sign:* a small rock scaled up twenty times: smeared paint, cracks as wide as a door. *Fix:* model it at its size, one mesh with many small faces, as `crag_0` and `colossus` do.
- **Silhouette first.** Shrink the hit frame to a thumbnail in two values. If you cannot name the element or the action, change the shape before adding layers.

## Detail and depth

This is what separates a good effect from an epic one. The hits in the study show about 190 separate lit pieces at their richest moment, and most cheap effects show fewer than 100.

- **Bodies churn.** *Sign:* a big card only scales and fades. *Fix:* use a flipbook for every shape that fills more than a tenth of the screen. Its inside has to tear, not just its outline.
- **Dark inside the light.** *Sign:* the explosion is one bright patch. *Fix:* about half of the fibres in a flipbook are dark or deep. Keep `light` below 0.2 on them, because additive cards erase their own detail.
- **Three depths.** Smoke and rays behind, the body in the middle, and dark rocks, shards and sparks in front. Something should pass between the light and the camera.
- **Hard centre, soft surroundings.** Razor edges only where the energy starts and lands. When a move reads as noise, soften everything away from the core.
- **One anchor on the floor.** A tall or floating shape shows its size but not its place. Give it a ground card at its true radius.
- **Three sizes, many small ones.** One body, ten to twenty tongues or jets, and more than a hundred embers that outrun the body. The small ones carry the scale.
- **Hot parts stay few.** Let only sparks, glints and thin cores exceed full brightness. When the whole body does, orange clips to flat yellow and red to pink.
- **Smoke goes behind.** Dark, half-transparent smoke in front of a pale shape turns it grey. Sort smoke back and tint it deep.
- **No straight feet.** *Sign:* a flame ends in a flat line above the floor. *Fix:* ragged lower edges and roots that sit slightly below the ground.

## Value and colour

- **Pale core, coloured edge, dark remnant.** *Sign:* flat saturated colour from start to end. *Fix:* let value run from pale to hue to nearly black over the life. Keep the core pale for a third of the life. The side-by-side sheet shows at once when it cools too early.
- **A deep ramp for bodies.** *Sign:* a fluid body looks pastel or evenly orange. *Fix:* give flipbooks a ramp that starts nearly black and stays saturated until its fourth step, such as `ember` in the Blaze kit, `abyss` in Frost and `blood` in Crimson. Keep the paler element ramp for lines and sparks.
- **Never pure white for long.** *Sign:* the screen washes out and shapes merge. *Fix:* lower `light` toward 0.5 so overlaps stop adding up, and spend white on impact frames.
- **Shift value, not brightness.** *Sign:* ice or steel turns grey when you darken it. *Fix:* pick a lower step on the same ramp instead of dimming the pale one.
- **Contrast needs black.** Put something dark in front of the light: rocks, ink, the target's body. Dim the scene before the snap.

## Time

- **Uneven gaps.** *Sign:* it feels like a metronome. *Fix:* put a short gap next to a long one, such as 4, 9, 2, 4, 11.
- **Hold, then snap.** *Sign:* everything moves all the time. *Fix:* stop nearly everything for 8 to 25 frames, let one small thing move, then go to full size in 2 or 3 frames without easing in.
- **Waves.** *Sign:* thirty crystals appear on one frame. *Fix:* three to five groups with uneven steps, the most important piece last.
- **Fast out, long brake.** Launch at high speed with drag 2 to 4. Constant speed looks like confetti.
- **A dark breath.** One nearly black frame right before the flash is felt more than seen, and it makes the flash brighter without adding light.
- **Impact frames need a dark world.** Flat values only read as a silhouette when the sky and the floor go black with them. In a bright map, black them out for those two or three frames.
- **Steps for electricity.** A bolt jumps to a new shape every 1 to 3 frames. Smooth lightning reads as rope.

## Material

- **Solid things are meshes.** Ice, rock and blades need sides that catch light differently as the camera moves. Cut the shatter pieces from the same mesh, so the break looks true.
- **Painted faces.** Two or three light steps and a pale bevel. Smooth shading with a plastic highlight breaks the style.
- **Fire leans and hooks.** Tongues bend one way and curl at the tip. Symmetrical teardrops read as candle icons.
- **Smoke is strokes.** Roll hooked strokes outward. A stack of soft circles reads as bubbles.

## Weight

- The floor takes light on the same frame as the hit, breaks into slabs that tilt away from it, and keeps cracks, frost or dust.
- Thrown rocks follow gravity, bounce once and stay for a second. They give the eye a scale for everything else.
- A hit-stop makes a hit heavier than any extra particle. Give light hits none, medium ones a frame, and the main hit one or two frames followed by about ten at a third of the speed. Bodies, stone and large cards obey it. Sparks and embers are marked `free` and keep flying, and that contrast is what the eye reads as force.
- While time stands still, the struck body rattles from side to side and the rattle dies down. The attacker stays calm.
- The camera stands low, so the effect towers over the horizon. Shake from trauma: every hit adds some, it drains steadily, and the picture moves by its square with smooth noise. Small hits stay quiet and the last one wins.
- An ultimate is cut, not filmed in one move: gather, look up, a close hold, wide on the impact, aftermath. Hide a cut on a flash or behind something large.
- Bodies react: the target flashes for 2 to 4 frames and leaves its pose.
- A second and a third beat with a different silhouette tell the player that the hit was heavy: dome, then pillar, then a wave that runs outward.

## Leaving

- Layers dissolve, drain along their length, shrink or fall. A flat fade is the last choice.
- Something small stays longest: embers, glitter, petals. It tells the player that the move is over.
- The last frame is clean. Leftovers pile up in a real fight.

## In play

A showcase camera is kind, and so is the kit camera. Check the move from the player's camera and in daylight (`stage=day view=play` in the preview), over bright and dark ground, with three casts at once and with the interface on. The telegraph must survive all of it. Do not mark a team or a danger by hue alone.
