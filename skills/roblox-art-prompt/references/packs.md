# Reproducible packs

Use for batch requests or when the user wants machine-readable output. Resolve intent using SKILL.md and the surface guide first. For an ordinary chat reply, write the requested prompts directly.

## Fields

- The root object requires a style object and a nonempty assets array.
- style requires name, positive integer version and brief. Translate visual evidence to words that apply to every asset. Keep secrets, private paths and links outside the pack.
- Each asset requires a unique lowercase kebab-case id, [route](surfaces.md) and subject. Describe action, counts, layout and local details in the subject. Keep the free text consistent with the structured fields.
- ratio is a pair of positive integers separated by a colon. It is required for ui. background may be alpha or opaque. Tiles require opaque edges.
- Omit text for no lettering. Otherwise use a text object. Its mode must be none, live or baked. Live requires reserve describing a blank region. Baked requires copy and position. Specify font for project typography and reserve for additional live content. Keep live values out of the artwork.
- Use English for the helper's visual prose and preserve visible copy in its original language.

## Compile

Run [build_pack.mjs](../scripts/build_pack.mjs) with node and the UTF-8 JSON file as its positional argument. The --plain flag emits prompts in separate paragraphs. The default output includes the style and ordered assets with id, route, ratio, background and prompt. Retain the input for revisions.

Check meaning and visual constraints separately. This offline tool validates structure and assembles fields. Use a manually directed prompt when the defaults would conflict with the project.
