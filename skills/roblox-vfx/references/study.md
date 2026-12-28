# Study a reference

Copy the feeling, not the design. The study answers four questions: how much of the screen is lit, how fast light arrives, how the beats are spaced, and what each beat is made of.

## Measure

1. Run `study_reference.py clip.mp4 study/`. It writes sheets of every frame and suggests hits where the lit area jumps. Pans, cuts and neighbouring effects also jump, so treat the list as a hint.
2. Open every sheet around a move and choose the hit yourself: the first frame of the main flash. Run the script again with `--hits`. Use `--crop` to leave out captions and interface, and `--range` for part of a long video.
3. Read `study.json`. Each hit gets an envelope: light before the hit, frames to full size, frames the core and the colour last, the least dark space, the most white, and the share of lit pixels that sit in blobs. With three or more hits the file also holds limits for `check_kit.py`.

## Read the frames

Go through each move frame by frame and write one line per change. Look for:

- **Structure.** Anticipation, dark beat, hit, colour, second beat, remnant, clean-up. Which beats are missing on purpose?
- **Silhouette.** Cover the colour in your mind. Is the shape on the hit frame readable in black and white? Where is the empty space?
- **Edges.** Tapered, torn, faceted or soft? What do the ends of a stroke do?
- **Value.** Where is the palest point, and how many frames does it stay pale? What is almost black next to it?
- **Motion.** Which parts jump and which drift? Do pieces fly fast and brake, or move at one speed? Which parts hold still, and for how long?
- **Spacing in time.** Write down the gaps between hits. Hand-timed work has a short gap next to a long one.
- **Contact.** What does the floor do? Light, cracks, dust, frost, tilted tiles.
- **Exit.** How does each layer leave: dissolve, drain along its length, shrink, sink, break?

## Turn it into a brief

End the study with five sentences: the emotion of the move, its rhythm in frames, its main silhouette, its material, and the one moment people will remember. Then list what you will do differently. A reference in another element or weapon helps, because it cannot be copied by accident.

## Measured example

Twenty-six hits in two Roblox combat VFX showcases, 4,924 frames at 30 fps. Hits were picked by eye. The camera pans and other effects share the frame, so read these as ranges.

| Measure | Median | Middle half |
| --- | --- | --- |
| Light in the 4 frames before the hit, compared with its peak | 14% | 4 to 29% |
| Frames from the hit to the largest lit area | 5.5 | 3 to 7 |
| Frames until the white core falls below 35% of its peak | 9 | 6 to 16 |
| Frames until the lit area falls below 35% of its peak | 16.5 | 12 to 21 |

Over the 18 frames after a hit, the least dark space was 70% of the picture at the median and 47% at the tenth percentile. The most near-white was 3.4% at the median and 6.8% at the ninetieth. That is why a screen that turns white looks wrong next to this kind of work.
