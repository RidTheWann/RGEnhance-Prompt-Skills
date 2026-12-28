# Put a kit into Roblox

## Prepare

1. **Bake.** Run `bake_kit.py kits/blaze/kit.json` after every change to the spec. It writes `textures/`, `Kit.luau` and `assets.json`.
2. **Upload** the files in `kits/<kit>/textures/` and paste the ids into `Assets.luau`. Uploading publishes files under an account, so ask before doing it for someone.
3. **Meshes.** Import `kit_meshes.glb` with the 3D importer as separate parts and put the MeshParts in a Folder, for example `ReplicatedStorage.KitMeshes`. Names must stay as they are: `crystal_0`, `crystal_0_p0`, `rock_0`. The player sets size and position itself, so the import scale does not matter. Every kit uses them, Crimson for its broken floor.
4. **Place** `KitPlayer`, `Assets` and the kit modules where clients can require them.

## Play

```lua
local KitPlayer = require(Kits.KitPlayer)
local sunfall = KitPlayer.new(require(Kits.Blaze), {
	assets = require(Kits.Assets).Blaze,
	meshes = ReplicatedStorage.KitMeshes,
	quality = if UserInputService.TouchEnabled then 0.5 else 1,
})

CastEvent.OnClientEvent:Connect(function(origin: CFrame)
	sunfall:Play(origin, {
		onHit = function(index) HitSounds[index]:Play() end,
		flashes = not Settings.reduceFlashing,
		cinematic = isMyCast,
	})
end)
```

`cinematic` films the move with the camera path of the spec and gives the camera back afterwards, also after a cancel. Use it for the caster or a cutscene, never for everyone in a fight.

`origin` stands on the floor and faces the target along its look direction. The target of Blaze and Frost stands 17 studs ahead, the target of Crimson 13. For another distance, change `at` in the spec instead of moving the origin. `Play` restarts a running cast, `Cancel` clears it, `Destroy` frees it.

The server validates the cast and decides who is hit. Send the origin and a start time, and let each client draw. Character animation is not part of a kit: build it on the same frame numbers, which are listed under `beats` and in [the detail lists](moves.md). Entries in `stops` hold the effect for a few frames on a hit; hold the animation with them.

## Check first in Studio

These points could not be verified outside Studio. Look at them before judging the art:

- **Strips.** If the strokes of a whip or beam run across it instead of along it, bake again with `--turn-strips` and upload the strips again.
- **Flipbooks** are 4 × 4 or 8 × 8 sheets of 1024 pixels, played once over the life of the particle or looped. Upload them at full size. A sheet that arrives smaller loses its fine tears.
- **Sparks** should fly with the pale head in front.
- **Crystals** use Roblox lighting, so their shading is softer than in the preview. Paint and pale bevels come from the texture. A hot frame switches the part to Neon.
- **Impact frames** use a colour correction and a drawn overlay. They are close to the preview, not identical.
- **Bloom** in the place's lighting adds to the glow. Lower it before lowering `light` on every layer.
- **Mirrored cards** are not possible with particles, so `mirror` works in the preview only.

## Cost

Counted with the player in a stand-in, at full quality and over the whole move:

| Kit | Particles | Beams and solid parts at once | Instances |
| --- | --- | --- | --- |
| Blaze | 1498 | 169 | 822 |
| Frost | 1138 | 317 | 1007 |
| Crimson | 1093 | 72 | 495 |

These are ultimates, built to fill the screen for one caster. Emitters, beams and parts are created once per player and reused, so create the player while loading, not on the cast.

`quality` lowers the number of particles and thrown rocks, and below 0.6 it also drops every second shatter piece. It never removes single cards, so the telegraph and the hit stay. Frame time on phones has not been measured. Profile Frost first, because moving MeshParts cost more than particles. Limit simultaneous full-quality casts and play distant ones at low quality.
