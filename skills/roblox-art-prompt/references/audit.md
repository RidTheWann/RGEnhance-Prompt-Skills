# Read the alpha audit

Run `node alpha_audit.mjs FILE.png [...]` from the skill's scripts directory. The [audit](../scripts/alpha_audit.mjs) reads the default image of each PNG and prints one JSON object per file. It writes no files. Invalid or damaged input exits with status 2 and no output.

## Base fields

| Field | Meaning |
| --- | --- |
| `canvas`, `canvas_aspect` | Width and height in pixels, and width divided by height. |
| `transparent_fraction` | Share of pixels with alpha 0. |
| `any_alpha`, `half_alpha` | Bounds of the pixels with alpha of at least 1 and at least 128: `insets_ltrb` counts the empty columns or rows on the left, top, right and bottom, and `aspect` is the visible width divided by height. Null when no pixel reaches the threshold. |

## Surface checks

`checks` is null for images over 16,777,216 pixels (4096 × 4096), where the base fields still apply. Alpha and color use 8-bit values; 16-bit images are read by their high byte.

| Field | Meaning | How to read it |
| --- | --- | --- |
| `partial_alpha_fraction` | Share of pixels with alpha from 1 to 254. | Near 0 for pixel art and hard cutouts. Soft edges, shadows and glows raise it. |
| `alpha_levels` | Number of distinct alpha values. | 1 or 2 means hard alpha. Dozens or more mean smooth edges or a glow. |
| `colors`, `colors_capped` | Distinct colors among visible pixels, alpha included. Counting stops at 65,536, and `colors_capped` is true when there are more. | Compare with the intended palette of pixel art. Hundreds of colors in a small pixel item usually mean smoothing, noise or scaling. |
| `fringe` | Visible pixels that touch a fully transparent pixel: their count (`pixels`), the share that is near white (`light_fraction`, every channel at least 224) and the share that is near black (`dark_fraction`, every channel at most 32). Null when no visible pixel touches transparency. | A high light share on art without a white outline suggests a halo left by a light matte. A high dark share on art without a dark outline suggests a dark matte. |
| `circle_overflow` | On a square canvas, the share of pixels with alpha of at least 128 whose centers fall outside the inscribed circle. Null for other canvas shapes and for images with no such pixels. | Badges are shown inside a circle, so keep this near 0. A fully opaque square gives about 0.21: its corners will be cut. |
| `wrap_x`, `wrap_y` | For fully opaque images: the mean color difference across the seam when the image repeats horizontally or vertically (`edge`), and the mean difference between neighboring columns or rows inside the image (`interior`). Null when any pixel is not fully opaque. | An `edge` well above `interior` shows a visible seam when the tile repeats. Check a 3 × 3 repeat by eye as well, since matching edges can still repeat a visible motif. |
| `slice` | Inside the visible bounds, the longest run of matching columns (`x`) and rows (`y`) as first and last index. Neighbors match when every channel differs by at most 2; two fully transparent pixels match whatever color they store. Null when no two neighbors match. | A 9-slice center can stretch over columns `x[0]` to `x[1]` and rows `y[0]` to `y[1]`, which is the pixel rectangle from (`x[0]`, `y[0]`) to (`x[1]` + 1, `y[1]` + 1). Generated images often carry noise, so a null result may mean the art needs cleanup before slicing. |

To change the limits, call `audit(bytes, {maxCheckPixels, tolerance})` from a script: `maxCheckPixels` sets the pixel limit for `checks`, and `tolerance` sets the per-channel difference from 0 to 255 that still counts as matching.
