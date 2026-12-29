# Put a kit into Roblox

## Prepare

1. **Bake.** Run `bake_kit.py kits/blaze/kit.json`, or `bake_kit.py all`, before the first use and after every change to a spec. It writes `Kit.luau`, `assets.json` and `textures/`. The textures are not stored in the repository, because nine kits come to about 100 MB.
2. **Upload** the files in `kits/<kit>/textures/` and paste the ids into `Assets.luau`. Uploading publishes files under an account, so ask before doing it for someone.
3. **Meshes.** Import `kit_meshes.glb` with the 3D importer as separate parts and put the MeshParts in a Folder, for example `ReplicatedStorage.KitMeshes`. Names must stay as they are: `crystal_0`, `crystal_0_p0`, `rock_0`. The player sets size and position itself, so the import scale does not matter. Every kit uses them, if only for its broken floor.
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
		bodies = { caster, target },
		onStop = function(seconds) freezeAnimations(seconds) end,
	})
end)
```

`cinematic` films the move with the camera path of the spec and gives the camera back afterwards, also after a cancel. Use it for the caster or a cutscene, never for everyone in a fight.

`origin` stands on the floor and faces the target along its look direction. The target stands 17 studs ahead, for Crimson 13. For another distance, change `at` in the spec instead of moving the origin. `Play` restarts a running cast, `Cancel` clears it, `Destroy` frees it.

The server validates the cast and decides who is hit. Send the origin and a start time, and let each client draw. Character animation is not part of a kit: build it on the same frame numbers, which are listed under `beats` and in [the detail lists](moves.md). `bodies` turns the characters into flat silhouettes on impact frames, the first pale and the others black. An entry in `stops` is a frame, the frames it is held, and then optional frames of slow motion with their rate. `onStop` tells you to hold the animations for the same time, for example with `AnimationTrack:AdjustSpeed(0.01)`. In daylight the player also puts a black sheet behind the effect and one on the floor for those frames, because a bright map would turn the whole screen white. It looks at `Lighting.ClockTime`; set `blackout` to true or false to decide yourself. `boost` in the setup raises brightness for places in full daylight and lowers it for caves.

## Check first in Studio

These points could not be verified outside Studio. Look at them before judging the art:

- **Strips and sparks.** Beams and trails read an image along its height, with the top edge at Attachment0 or at the newest end. A card that follows its velocity flies with its right edge in front. `bake_kit.py` turns the masters to match. This rests on measurements by several developers, so confirm it once with one whip and one spark.
- **Flipbooks** are 2 × 2, 4 × 4 or 8 × 8 sheets of 1024 pixels, played once over the life of the particle or looped. Upload them at full size. A sheet that arrives smaller loses its fine tears.
- **Crystals** use Roblox lighting, so their shading is softer than in the preview. Paint and pale bevels come from the texture. A hot frame switches the part to Neon, in the colour of its vein for molten rock.
- **Impact frames** use a colour correction and a drawn overlay. They are close to the preview, not identical.
- **Black sheets.** The one on the floor lies 0.03 studs above the origin. On hilly ground it leaves parts of the map visible. Move the origin or set `blackout = false` there.
- **Bloom** in the place's lighting adds to the glow. Lower it before lowering `light` on every layer.
- **Mirrored cards** are not possible with particles, so `mirror` works in the preview only.

## Cost

Counted with the player in a stand-in, at full quality and over the whole move:

| Kit | Emitters | Particles | Beams and solid parts at once | Instances |
| --- | --- | --- | --- | --- |
| Blaze | 52 | 1893 | 168 | 581 |
| Frost | 48 | 1154 | 314 | 791 |
| Crimson | 77 | 1241 | 72 | 385 |
| Storm | 72 | 1395 | 287 | 1965 |
| Tide | 42 | 1154 | 71 | 269 |
| Gale | 61 | 1124 | 79 | 359 |
| Void | 62 | 1431 | 103 | 510 |
| Radiant | 67 | 1662 | 75 | 495 |
| Terra | 51 | 936 | 286 | 647 |

These are ultimates, built to fill the screen for one caster. Emitters, beams and parts are created once per player and reused, so create the player while loading, not on the cast.

`quality` lowers the number of particles and thrown rocks, and below 0.6 it also drops every second shatter piece. It never removes single cards, so the telegraph and the hit stay. Frame time on phones has not been measured. Profile Frost and Terra first, because moving MeshParts cost more than particles, and Storm for its many short beams. Limit simultaneous full-quality casts and play distant ones at low quality.

## Facts that shape an effect

Checked against the engine reference, staff posts and developer measurements in December 2026. The engine moves fast, so look them up again before building on one.

- **One emitter is one draw call.** All its particles share it, separate emitters do not. Shape a burst with `Shape`, `ShapeStyle` and `ShapePartial` on one part instead of using many emitters. Sphere and Cylinder need a part as parent, an attachment does not work. Buyers of ultimates commonly ask for 80 emitters at most.
- **Caps.** An emitter's `Rate` gives at most 400 particles per second, 100 on phones. Flipbooks play at up to 30 frames per second. Bursts with `Emit` are not thinned by graphics quality, so thin them yourself with `quality`.
- **Memory follows pixels**, not file size. Reuse one sheet with other tints and turns. Phones that run low on memory switch flipbooks off, so the main silhouette should also exist as a beam, a mesh or a still card.
- **First use can be blurry**, because textures stream in. Warm up the few large sheets when the ability is equipped, not on the cast.
- **Off screen** an `Emit` can wait until the emitter comes into view. Do not hang gameplay on it.
- **Transparent things sort by object**, not by pixel. Give core, body and glow clearly different `ZOffset` values, and cut a dome or funnel made of mesh into arcs.
- **A mesh shows painted transparency** only when its own `Transparency` is at least 0.02. It cannot scroll its texture, so spin it.
- **ColorCorrection darkens everything**, the effect too. Raise contrast instead of only lowering brightness.
- **A Highlight** costs a draw call per body. Create it once and switch it.
- **Low graphics levels** have no shadows, no refraction and little bloom. The glow must be in the paint.
