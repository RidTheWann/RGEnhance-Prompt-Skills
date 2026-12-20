# After Effects production

Decide whether the target is a rendered sequence, promotional video, editable composition or real-time texture. Inspect the project working space, bit depth, source interpretation, timebase, pixel aspect, alpha convention and delivery requirements. Keep originals linked and work in a duplicate. Preserve editable source layers and font licensing information.

## Composite and time

1. Match dimensions to the delivery surface. Set a consistent origin and safe region. Separate editable controls, subject, holdouts, mattes, correction and optional finishing passes. Use stable layer identifiers and expression controls. Inspect broken expressions, missing effects and dependencies across nested comps.
2. Determine which transformations occur before and after precomposition. Check motion blur shutter, continuous rasterization, collapse transformations, track mattes and nested frame-rate behavior at final resolution. Inspect frame blending and time remapping around exact cues.
3. Shape velocity in the graph editor. Preserve deliberate holds, contact frames and ease continuity. Map composition markers to the shared action clock. Keep the work area end exclusive when counting frames. Verify nested offsets, nonzero start time, retiming and the final sampled frame.
4. Keep linear-light operations and display transforms deliberate. Match interpretation of straight and premultiplied sources. Inspect edges against both black and white. Avoid baking a matte or applying a display transform twice.

## Output and review

For reusable transparent textures choose a lossless RGBA sequence with verified alpha. For a sprite sheet, calculate rows, columns, per-frame dimensions and device texture cost before rendering. Keep the same pivot and padding per cell. Validate the actual supported Roblox flipbook layout. For video, match frame rate, codec, color metadata and audio requirements to the destination. Use a new output path and verify duration, first and last samples, dropped frames, audio sync and alpha after decoding.

Use [comp_audit.jsx](../scripts/comp_audit.jsx) via File → Scripts → Run Script File on the active composition. It reports composition timing, markers and direct-layer issues to a new UTF-8 TSV file, including each moving source's frame rate and a `frameRateMismatch` row where it differs from the composition, a common cause of stutter in exported sequences. It does not modify compositions, queue renders, inspect nested sources recursively or establish playback quality. If After Effects is unavailable, keep host-runtime checks explicitly pending.
