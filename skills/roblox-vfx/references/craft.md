# Craft notes

What separates a modern move from a kid's game. Each rule has a sign that it is broken and a fix.

## Shape

- **Lines, not blobs.** *Sign:* the hit frame is a round glow with fuzzy edges. *Fix:* replace it with 8 to 20 tapered strokes of three clearly different lengths. Leave the centre small and the space between strokes dark.
- **No stamps.** *Sign:* a perfect circle, a mirrored star or the same card twice side by side. *Fix:* build rings from three to seven arcs with gaps, turn and scale every copy, mirror every second card, and mix two textures in one role.
- **Big, medium, small.** *Sign:* all particles have one size. *Fix:* one dominant shape, a few medium ones, many hairlines. Use `vary` with a range of at least two to one.
- **Silhouette first.** Shrink the hit frame to a thumbnail in two values. If you cannot name the element or the action, change the shape before adding layers.

## Value and colour

- **Pale core, coloured edge, dark remnant.** *Sign:* flat saturated colour from start to end. *Fix:* let value run from pale to hue to nearly black over the life. Keep the core pale for a third of the life. The side-by-side sheet shows at once when it cools too early.
- **Never pure white for long.** *Sign:* the screen washes out and shapes merge. *Fix:* lower `light` toward 0.5 so overlaps stop adding up, and spend white on impact frames.
- **Shift value, not brightness.** *Sign:* ice or steel turns grey when you darken it. *Fix:* pick a lower step on the same ramp instead of dimming the pale one.
- **Contrast needs black.** Put something dark in front of the light: rocks, ink, the target's body. Dim the scene before the snap.

## Time

- **Uneven gaps.** *Sign:* it feels like a metronome. *Fix:* put a short gap next to a long one, such as 4, 9, 2, 4, 11.
- **Hold, then snap.** *Sign:* everything moves all the time. *Fix:* stop nearly everything for 8 to 25 frames, let one small thing move, then go to full size in 2 or 3 frames without easing in.
- **Waves.** *Sign:* thirty crystals appear on one frame. *Fix:* three to five groups with uneven steps, the most important piece last.
- **Fast out, long brake.** Launch at high speed with drag 2 to 4. Constant speed looks like confetti.
- **Steps for electricity.** A bolt jumps to a new shape every 1 to 3 frames. Smooth lightning reads as rope.

## Material

- **Solid things are meshes.** Ice, rock and blades need sides that catch light differently as the camera moves. Cut the shatter pieces from the same mesh, so the break looks true.
- **Painted faces.** Two or three light steps and a pale bevel. Smooth shading with a plastic highlight breaks the style.
- **Fire leans and hooks.** Tongues bend one way and curl at the tip. Symmetrical teardrops read as candle icons.
- **Smoke is strokes.** Roll hooked strokes outward. A stack of soft circles reads as bubbles.

## Weight

- The floor takes light on the same frame as the hit, and cracks, frost or dust stay after it.
- The camera kicks once and settles in about 6 frames. Constant shake hides the work.
- Bodies react: the target flashes for 2 to 4 frames and leaves its pose.
- A second beat with a different silhouette tells the player that the hit was heavy.

## Leaving

- Layers dissolve, drain along their length, shrink or fall. A flat fade is the last choice.
- Something small stays longest: embers, glitter, petals. It tells the player that the move is over.
- The last frame is clean. Leftovers pile up in a real fight.

## In play

A showcase camera is kind. Check the move from the player's camera, over bright and dark ground, with three casts at once and with the interface on. The telegraph must survive all of it. Do not mark a team or a danger by hue alone.
