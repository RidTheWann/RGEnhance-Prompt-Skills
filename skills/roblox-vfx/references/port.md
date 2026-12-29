# From Unreal to Roblox

Roblox has no custom effect shaders, so the look of an Unreal effect cannot be exported. It can be rebuilt offline and baked. The work moves from the material graph to Blender, and Roblox plays the result as textures, meshes, beams and particles.

## What makes the Unreal look

Most of it comes from a few steps, in this order of value:

1. **Noise times noise.** One tiling noise sampled at scales 0.5, 1 and 2 and multiplied, then cut by a soft mask. The inside churns while the silhouette stays. Scales close to each other shimmer.
2. **Erosion instead of fading.** `alpha = smoothstep(lo, lo + soft, map)` with a threshold that rises over life. Holes open and edges stay crisp to the last frame. A thin band above the threshold gets extra value: the hot edge. Keep that band off while nothing erodes, and off at the feet of a card, or it draws a line on the floor.
3. **Colour last.** The picture is value only and a ramp colours it. Lower the value with age, so thin parts reach the dark end before thick ones. A colour curve on the whole card cannot do that. In a kit this is `cool`.
4. **Bent coordinates.** A second noise shifts the first by 5 to 10% of the picture. Strokes flow instead of scrolling.
5. **Shells.** Nested surfaces with a pale rim and a darker far wall give volume that one card never has. Bake rims with a soft exponent; a hard one is thinner than a pixel.
6. **A dark plate behind energy.** Unreal artists prefer blend-add to pure additive: the card darkens what is behind it and then adds light. In a kit, `light` below 0.2 and a `plate` copy behind the body do the same. It is what keeps a move readable at noon.

## Rebuild and bake

[bake_materials.py](../scripts/bake_materials.py) holds these steps as Blender nodes with ordinary arithmetic, so a graph reads like a formula. Each sheet is a function that builds meshes and calls `finish(body, cut, tone, ...)`.

```sh
blender -b --factory-startup --python-exit-code 1 --python scripts/bake_materials.py -- /abs/bakes vortex,dome
python3 scripts/sim_flipbooks.py assets/flipbooks --volume /abs/bakes/vortex.npy
```

- **Loops without a seam:** the noise lives on a torus in four dimensions. It repeats around the mesh, along it and in time, so a loop needs no cross-fade. Every speed is a whole number of turns per loop.
- **Draw what a simulation cannot.** Lightning, glass, rays, wings and crystals live from their outline. [draw_flipbooks.py](../scripts/draw_flipbooks.py) paints them frame by frame with the same brush as the still textures.
- **Two sheets per hit:** four frames at 512 pixels for the moment everyone looks at, then sixteen at 256. A hit-stop shows exactly those first frames. In a kit they are two cards with the same place, size and turn, four frames apart. A card larger than about 30 studs needs a third sheet between them, or its lines show steps.
- **Values:** the baker spreads them so that a few are nearly black, most sit in the middle and few reach the top. A bake that is mostly pale has no detail left after tinting.
- **Clear borders:** leave about 6% of a cell empty on each side, or frames bleed into each other in small mips.
- **Hidden pixels:** `bake_kit.py` gives them the colour of the nearest visible pixel. Black or average fill draws a grey rim around every stroke.
- **Light on baked or modelled pieces** should come from above the viewer's shoulder. A fixed light leaves a side camera with the dark half of everything.
- **Motion blur** in Blender does not see animated noise. If a shape needs smear, render steps in between and average them.
- **Gas** with real volume comes from [bake_volumes.py](../scripts/bake_volumes.py). Set the world to black for any lit bake.

## Substitutes

| In Unreal | In Roblox |
| --- | --- |
| Panning, distortion and dissolve in the material | Baked flipbook. For round shapes, spin a mesh instead |
| Mesh particle with an animated material | Flipbook seen from the usual camera height, or a Start and End mesh that is scaled, spun and faded |
| Ribbon renderer | Trail for a blade path, Beam for a link between two points |
| Motion vectors between frames | Real frames in between. `FlipbookBlendFrames` only cross-fades |
| Screen distortion | A dark and pale rim ring and a camera kick. Glass bends only solid things and never on phones |
| Several bloom sizes | Two BloomEffects, one tight and one wide, plus a wide glow painted into the art for weak devices |
| Light renderer | One PointLight per beat, up to 120 studs |
| Chaos fracture | Pieces cut in advance from the same mesh |
| Depth fade | Automatic on stronger devices only. Paint ragged feet for the rest |

A Studio beta from December 2026 adds a scrolling detail layer, a warp layer and alpha erosion to ParticleEmitter. Published games ignored it when this was written. Check its state before use, switch it on by hand rather than by testing whether the property exists, and keep the baked sheet as the version that ships.

## Honest limits

A bake is a picture from one height. It holds from the usual low combat camera and falls apart from straight above, so give tall shapes a ground card at their true radius. Up close, a 256 pixel cell gets soft: put several smaller cards at different phases instead of one huge card.
