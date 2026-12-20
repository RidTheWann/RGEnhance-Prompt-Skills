# Reproducible packs

Use for batch requests or when the user wants machine-readable output. Resolve intent using SKILL.md and the surface guide first. For an ordinary chat reply, write the requested prompts directly.

## Fields

- The root object requires a style object and a nonempty assets array.
- style requires name, positive integer version and brief. Translate visual evidence to words that apply to every asset. Keep secrets, private paths and links outside the pack.
- Each asset requires a unique lowercase kebab-case id, [route](surfaces.md) and subject. Describe action, counts, layout and local details in the subject. Keep the free text consistent with the structured fields.
- ratio is a pair of positive integers separated by a colon. It is required for ui. background may be alpha or opaque. Tiles require opaque edges.
- Omit text for no lettering. Otherwise use a text object. Its mode must be none, live or baked. Live requires reserve describing a blank region. Baked requires copy and position. Specify font for project typography and reserve for additional live content. Keep live values out of the artwork.
- avoid is an optional list of 1 to 12 distinct things the image should leave out, such as motion blur or extra rings. It becomes one sentence placed before the lettering rule. State wanted qualities in the subject and style first; keep this list for specific failures seen in earlier renders.
- refs is an optional list describing attached reference images, at most one per role: style, content, layout or palette. Each has a note naming what to take from that image, such as `line weight and shading`, so the model copies only that aspect. Attach the images in your image tool; the pack names their roles but cannot attach files.
- Use English for the helper's visual prose and preserve visible copy in its original language.

## Compile

Run [build_pack.mjs](../scripts/build_pack.mjs) with node and the UTF-8 JSON file as its positional argument. The --plain flag emits prompts in separate paragraphs. The default output includes the style and ordered assets with id, route, ratio, background and prompt. An asset also carries warnings when its subject quotes words in double quotes while its text mode is none or live, because image models tend to draw quoted words. With --plain, warnings go to standard error so the prompts stay clean. Retain the input for revisions.

Check meaning and visual constraints separately. This offline tool validates structure and assembles fields. Use a manually directed prompt when the defaults would conflict with the project.
