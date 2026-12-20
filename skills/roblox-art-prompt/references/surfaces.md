# Choose the surface

These are art direction defaults for source images. Check the actual destination before promising an upload size. Preserve explicit crops, counts and aspect ratios. For ambiguous requests, ask about the use that changes the composition.

| Destination and cues | Route | Composition and background | Check after rendering |
| --- | --- | --- | --- |
| Discovery page, cover, thumbnail | `thumbnail` | 16:9 opaque, full bleed. Pick one real gameplay beat. Stage the actor, obstacle and outcome in distinct planes. Leave title space only if requested. | At small size, can a player tell what is happening? No misleading rewards. |
| Experience icon, game icon | `game-icon` | 1:1, painted depth. One dominant readable subject or tightly grouped motif. Strong value separation, restrained background. | Reduce to 64 px. Recognize the main shape without words. |
| Inventory, HUD glyph, loot, isolated item | `cutout` | Square by default. One complete isolated element, transparent exterior, centered with breathing room. Keep highlights, strokes and effects within bounds. | Inspect over light and dark swatches for clipped glow and white halos. |
| Button, bar, panel, border, frame | `ui` | Match the widget's proportions. Transparent exterior, quiet interior. Specify solid panel vs open frame. Keep scalable edges straight, ornament at corners. Separate moving fill from the track when requested. | In Studio test ImageLabel or ImageButton, ScaleType.Slice with measured SliceCenter for resizable art. Check long labels on mobile. |
| Achievement, badge | `badge` | Square source, compact emblem, keep important content inside an inscribed circle. Transparent outside the medallion by default. | Test the circle mask. Identify the achievement by shape. |
| Pass, VIP entitlement, gamepass | `pass` | Square source for a pass icon. One benefit symbol in a circular safe area with a simple painted field. A rectangular shop offer is a UI card. | Mask the corners. Ensure the benefit is truthful. Keep live prices separate. |
| Pixel loot, sprite item | `pixel-item` | Isolated transparent sprite, orthographic view, consistent pixel grid, hard edges, small palette. Respect declared native grid. | Check at 1× and integer zoom. No smoothed edges. |
| Seamless floor or wall, repeating texture | `tile` | Opaque full bleed, orthographic. Match opposite edges and limit directional gradients. Use a hard pixel grid only for pixel art. | Repeat 3×3. Check seams, accidental focal spots and cadence. |

Use the destination to decide which rules control layout. Apply texture or art style within that layout. Distinguish open centers from solid panels and independent files from a single composed interface.

If the model lacks true alpha, request a plain matte contrasting with every edge, then remove it and inspect fringes before exporting RGBA. If the target ratio is unavailable, compose inside a safe crop and export to the requested ratio. For exact pixel grids, redraw or quantize to the target palette and inspect manually. Never claim these steps are complete from a prompt alone.

After export, run the alpha audit and read the surface checks that apply: `fringe` for cutouts, `slice` for resizable UI, `circle_overflow` for badges and pass icons, `wrap_x` and `wrap_y` for tiles. [Audit fields](audit.md) explains each value and its limits.
