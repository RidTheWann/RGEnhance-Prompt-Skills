--!strict
--[[
	Letusan Krakatau for Roblox. Client-side visual only: decide hits and damage on the server.

		local Krakatau = require(path.Krakatau)
		local fx = Krakatau.play(CFrame.new(position))   -- position is on the floor
		fx:Cancel()                                      -- optional, safe to call at any time

	Every time below is a frame at 30 fps and matches blender/fx_effects.py and godot/krakatau.gd.

	Before use, upload the baked files and fill in ASSETS:
		godot/assets/puff_8x8.png    -> puff     (8x8 flipbook, one shot)
		godot/assets/flame_8x8.png   -> flame    (8x8 flipbook, seamless loop)
		godot/assets/krakatau.glb    -> import at the world origin, put its Slab_00..Slab_45 MeshParts in a Folder and pass that as options.tiles
	Empty ids fall back to built-in textures and tiles fall back to plain blocks, so the timing can be tested right away.
]]

local RunService = game:GetService("RunService")

local FPS = 30
local HIT, SECOND, HEAL, TOTAL = 24, 34, 72, 92
local RADIUS = 9 -- studs
local ASSETS = {
	puff = "",
	flame = "",
	spark = "rbxasset://textures/particles/sparkles_main.dds",
	glow = "rbxasset://textures/particles/fire_main.dds",
}

local CORE = Color3.fromRGB(255, 249, 225)
local TINT = Color3.fromRGB(255, 194, 70)
local HUE = Color3.fromRGB(249, 101, 20)
local DEEP = Color3.fromRGB(128, 26, 8)
local DARK = Color3.fromRGB(26, 8, 5)

export type Options = { parent: Instance?, tiles: Instance?, scale: number?, quality: number?, seed: number?, onHit: ((beat: number) -> ())? }
export type Handle = { Cancel: (self: Handle) -> () }

type Tile = { part: BasePart, home: CFrame, out: Vector3, inner: boolean, start: number, amount: number, velocity: Vector3, spin: Vector3, heal: number }

local Krakatau = {}

-- Curves ------------------------------------------------------------------

local function outBack(x: number): number
	local y = math.clamp(x, 0, 1) - 1
	return 1 + 3.2 * y * y * y + 2.2 * y * y
end

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function curve(points: { { number } }, f: number): number
	if f <= points[1][1] then
		return points[1][2]
	end
	for i = 2, #points do
		local a, b = points[i - 1], points[i]
		if f <= b[1] then
			return a[2] + (b[2] - a[2]) * (f - a[1]) / math.max(b[1] - a[1], 1e-6)
		end
	end
	return points[#points][2]
end

local function sequence(...: number): NumberSequence
	local raw, points = { ... }, {}
	for i = 1, #raw, 2 do
		table.insert(points, NumberSequenceKeypoint.new(raw[i], raw[i + 1]))
	end
	return NumberSequence.new(points)
end

-- White core first, then hue, then a dark remnant. The hit reads by value even without bloom.
local BURN = ColorSequence.new({
	ColorSequenceKeypoint.new(0, CORE),
	ColorSequenceKeypoint.new(0.12, TINT),
	ColorSequenceKeypoint.new(0.4, HUE),
	ColorSequenceKeypoint.new(0.8, DEEP),
	ColorSequenceKeypoint.new(1, DARK),
})
local GATHER = ColorSequence.new({
	ColorSequenceKeypoint.new(0, DEEP),
	ColorSequenceKeypoint.new(0.6, HUE),
	ColorSequenceKeypoint.new(1, CORE),
})

local LIGHT = {
	{ 3, 0 }, { HIT - 5, 1.5 }, { HIT - 4, 0 }, { HIT - 0.02, 0 }, { HIT, 14 }, { HIT + 2, 10 }, { HIT + 8, 5 },
	{ SECOND, 11 }, { SECOND + 3, 8 }, { SECOND + 14, 3 }, { SECOND + 30, 0.8 }, { 88, 0 },
}

-- Layers ------------------------------------------------------------------

local function emitter(parent: Instance, name: string, texture: string, props: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.Enabled = false
	e.Texture = texture
	e.LightInfluence = 0
	e.LightEmission = 1
	for key, value in props do
		(e :: any)[key] = value
	end
	e.Parent = parent
	return e
end

local function anchor(parent: Instance, name: string, cf: CFrame, size: Vector3): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.Transparency = 1
	p.Size = size
	p.CFrame = cf
	p.Parent = parent
	return p
end

local function buildTiles(parent: Instance, origin: CFrame, scale: number, random: Random, source: Instance?): { Tile }
	local tiles: { Tile } = {}
	local function add(part: BasePart, flat: Vector3)
		local k = flat.Magnitude / (RADIUS * scale)
		local out = if flat.Magnitude > 0.01 then flat.Unit else Vector3.xAxis
		part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
		part.Parent = parent
		table.insert(tiles, {
			part = part,
			home = part.CFrame,
			out = origin:VectorToWorldSpace(out),
			inner = k < 0.52,
			start = HIT + math.round(k * 2.2),
			amount = math.clamp(1.25 - math.abs(k - 0.8) * 2.2, 0, 1) * random:NextNumber(0.65, 1.25),
			velocity = (origin:VectorToWorldSpace(out) * random:NextNumber(4, 13) + Vector3.yAxis * 18 * random:NextNumber(0.8, 1.7)) * scale,
			spin = Vector3.new(random:NextNumber(-7, 7), random:NextNumber(-7, 7), random:NextNumber(-7, 7)),
			heal = HEAL + random:NextInteger(0, 5),
		})
	end
	if source then
		-- The file is authored in metres around the world origin. Fit whatever size the importer produced to the crater.
		local parts: { BasePart }, reach = {}, 0
		for _, child in source:GetChildren() do
			if child:IsA("BasePart") then
				table.insert(parts, child)
				reach = math.max(reach, Vector3.new(child.Position.X, 0, child.Position.Z).Magnitude)
			end
		end
		local fit = RADIUS * scale * 0.94 / math.max(reach, 0.01)
		for _, child in parts do
			local part = child:Clone()
			local offset = child.Position * fit
			part.Size = child.Size * fit
			part.CFrame = origin * CFrame.new(offset) * child.CFrame.Rotation
			add(part, Vector3.new(offset.X, 0, offset.Z))
		end
	else
		for ring, count in { 5, 9, 13 } do
			for i = 1, count do
				local angle = (i + ring * 0.37) / count * math.pi * 2
				local flat = Vector3.new(math.cos(angle), 0, math.sin(angle)) * (ring - 0.45) * RADIUS * scale / 3
				local part = Instance.new("Part")
				part.Size = Vector3.new(random:NextNumber(2.4, 3.6), 1, random:NextNumber(2.2, 3.2)) * scale
				part.Material = Enum.Material.Slate
				part.Color = Color3.fromRGB(58, 60, 78)
				part.CFrame = origin * CFrame.new(flat - Vector3.yAxis * 0.49 * scale) * CFrame.Angles(0, -angle, 0)
				add(part, flat)
			end
		end
	end
	return tiles
end

local function moveTile(tile: Tile, f: number, floorY: number, scale: number)
	local cf = tile.home
	if f >= tile.start then
		if tile.inner then
			local t, drag = (f - tile.start) / FPS, 0.7
			local e = math.exp(-drag * t)
			local offset = tile.velocity * (1 - e) / drag + Vector3.new(0, -38 * scale, 0) * (t / drag - (1 - e) / drag ^ 2)
			local position = tile.home.Position + offset
			position = Vector3.new(position.X, math.max(position.Y, floorY + 0.2 * scale), position.Z)
			local spin = tile.spin * math.min(t, 0.95) ^ 0.9
			cf = CFrame.new(position) * CFrame.Angles(spin.X, spin.Y, spin.Z) * tile.home.Rotation
		else
			local g = outBack((f - tile.start) / 6) * tile.amount
			local tangent = Vector3.yAxis:Cross(tile.out)
			cf = CFrame.new(tile.home.Position + (tile.out * 1.2 + Vector3.yAxis * 2.1) * g * scale) * CFrame.fromAxisAngle(tangent, 0.8 * g) * tile.home.Rotation
		end
	end
	tile.part.CFrame = cf:Lerp(tile.home, smooth((f - tile.heal) / 11))
end

-- Playback ----------------------------------------------------------------

function Krakatau.play(origin: CFrame, options: Options?): Handle
	local opt: Options = options or {}
	local scale, quality = opt.scale or 1, math.clamp(opt.quality or 1, 0.1, 1)
	local random = Random.new(opt.seed or 23)
	local root = Instance.new("Folder")
	root.Name = "KrakatauFX"

	local ground = anchor(root, "Ground", origin * CFrame.new(0, 0.4 * scale, 0), Vector3.new(RADIUS * 1.4, 0.4, RADIUS * 1.4) * scale)
	local wide = anchor(root, "Wide", origin * CFrame.new(0, 3.2 * scale, 0), Vector3.new(RADIUS * 3.4, 6, RADIUS * 3.4) * scale)
	local core = anchor(root, "Core", origin * CFrame.new(0, 3 * scale, 0), Vector3.new(2, 2, 2) * scale)
	local flameTexture = if ASSETS.flame ~= "" then ASSETS.flame else ASSETS.glow
	local puffTexture = if ASSETS.puff ~= "" then ASSETS.puff else "rbxasset://textures/particles/smoke_main.dds"
	local flameBook = if ASSETS.flame ~= "" then Enum.ParticleFlipbookLayout.Grid8x8 else Enum.ParticleFlipbookLayout.None
	local puffBook = if ASSETS.puff ~= "" then Enum.ParticleFlipbookLayout.Grid8x8 else Enum.ParticleFlipbookLayout.None

	-- 1. Anticipation: born on a wide cylinder, pulled inward, dim to bright.
	local gather = emitter(wide, "Gather", ASSETS.spark, {
		Shape = Enum.ParticleEmitterShape.Cylinder, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface, ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward,
		EmissionDirection = Enum.NormalId.Top,
		Orientation = Enum.ParticleOrientation.VelocityParallel, Speed = NumberRange.new(24 * scale, 34 * scale), Lifetime = NumberRange.new(0.32, 0.46),
		Squash = sequence(0, 1, 1, 2.4), Size = sequence(0, 0, 0.25, 1.1 * scale, 1, 0.5 * scale), Color = GATHER, Brightness = 3,
	})
	-- 2. Dark beat: one soft black particle drawn in front, normal blending.
	local void = emitter(core, "Void", ASSETS.glow, {
		Lifetime = NumberRange.new(4 / FPS), Speed = NumberRange.new(0), Size = sequence(0, 20 * scale, 1, 27 * scale), Color = ColorSequence.new(Color3.new()),
		LightEmission = 0, Transparency = sequence(0, 0.45, 0.4, 0.05, 1, 0.05), ZOffset = 4, LockedToPart = true,
	})
	-- 3. Hit: full size on the first frame, gone in three.
	local flash = emitter(core, "Flash", ASSETS.spark, {
		Lifetime = NumberRange.new(3 / FPS), Speed = NumberRange.new(0), Size = sequence(0, 26 * scale, 1, 34 * scale), Color = ColorSequence.new(CORE, TINT),
		Transparency = sequence(0, 0, 0.5, 0.15, 1, 1), Brightness = 8, ZOffset = 5, LockedToPart = true, Rotation = NumberRange.new(0, 360),
	})
	-- 4. Wall: upright flame cards on the rim. Positive Squash makes them tall and narrow.
	local wall = emitter(ground, "Wall", flameTexture, {
		Shape = Enum.ParticleEmitterShape.Cylinder, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface, EmissionDirection = Enum.NormalId.Top,
		Orientation = Enum.ParticleOrientation.FacingCameraWorldUp, FlipbookLayout = flameBook, FlipbookMode = Enum.ParticleFlipbookMode.Loop, FlipbookStartRandom = true,
		FlipbookFramerate = NumberRange.new(30), Speed = NumberRange.new(8 * scale, 20 * scale), Drag = 4, SpreadAngle = Vector2.new(16, 16),
		Lifetime = NumberRange.new(0.5, 0.85), Size = sequence(0, 5 * scale, 0.12, 11 * scale, 1, 7 * scale), Squash = sequence(0, 0.4, 0.2, 1.3, 1, 1.8),
		Color = if ASSETS.flame ~= "" then ColorSequence.new(Color3.new(1, 1, 1), HUE) else BURN, Transparency = sequence(0, 0, 0.45, 0.15, 1, 1), Brightness = 3,
	})
	-- 5. Comets: velocity-aligned, stretched while fast, braking hard through Drag.
	local comets = emitter(ground, "Comets", ASSETS.spark, {
		Orientation = Enum.ParticleOrientation.VelocityParallel, EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(72, 72), Speed = NumberRange.new(30 * scale, 74 * scale),
		Drag = 1.9, Acceleration = Vector3.new(0, -40 * scale, 0), Lifetime = NumberRange.new(0.5, 1.15), Squash = sequence(0, 2.6, 1, 0.3),
		Size = sequence(0, 1.9 * scale, 0.6, 1.2 * scale, 1, 0), Color = BURN, Brightness = 6,
	})
	-- 6. Smoke: the baked flipbook already holds shape, heat and dissolve, so keep the tint white.
	local smoke = emitter(ground, "Smoke", puffTexture, {
		Shape = Enum.ParticleEmitterShape.Disc, EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(70, 70), Speed = NumberRange.new(9 * scale, 18 * scale), Drag = 4.2,
		Acceleration = Vector3.new(0, 3 * scale, 0), Lifetime = NumberRange.new(1, 1.5), FlipbookLayout = puffBook, FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
		Size = sequence(0, 3 * scale, 0.3, 8.5 * scale, 1, 10 * scale), Rotation = NumberRange.new(-30, 30), RotSpeed = NumberRange.new(-14, 14), LightEmission = 0.1, LightInfluence = 0.15,
		Color = if ASSETS.puff ~= "" then ColorSequence.new(Color3.new(1, 1, 1)) else ColorSequence.new(HUE, DARK),
		Transparency = if ASSETS.puff ~= "" then sequence(0, 0, 0.9, 0, 1, 1) else sequence(0, 0.2, 0.5, 0.5, 1, 1),
	})
	-- 7. Embers: small, slow, late. They tell the player that it is over.
	local embers = emitter(ground, "Embers", ASSETS.spark, {
		EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(50, 50), Speed = NumberRange.new(3 * scale, 10 * scale), Drag = 1, Acceleration = Vector3.new(0, 4 * scale, 0),
		Lifetime = NumberRange.new(0.8, 1.5), Size = sequence(0, 0.5 * scale, 1, 0), Color = ColorSequence.new(TINT, DEEP), Brightness = 3,
	})

	local light = Instance.new("PointLight")
	light.Color = Color3.fromRGB(255, 150, 60)
	light.Range = 60
	light.Brightness = 0
	light.Shadows = false
	light.Parent = core

	local tiles = buildTiles(root, origin, scale, random, opt.tiles)
	local function emit(e: ParticleEmitter, count: number)
		e:Emit(math.max(1, math.round(count * quality)))
	end
	-- Each cue fires once, in order, even when a slow frame skips past several of them.
	local cues: { { any } } = {
		{ 2, function() emit(gather, 22) end },
		{ 7, function() emit(gather, 22) end },
		{ 11, function() emit(gather, 18) end },
		{ HIT - 4, function() void:Emit(1) end },
		{ HIT, function()
			flash:Emit(2)
			emit(wall, 26)
			emit(comets, 70)
			if opt.onHit then opt.onHit(1) end
		end },
		{ HIT + 5, function() emit(smoke, 11) end },
		{ SECOND, function()
			flash:Emit(1)
			emit(wall, 18)
			emit(comets, 45)
			if opt.onHit then opt.onHit(2) end
		end },
		{ SECOND + 6, function() emit(smoke, 6) end },
		{ HIT + 22, function() emit(embers, 36) end },
	}

	root.Parent = opt.parent or workspace
	local started, nextCue, done = os.clock(), 1, false
	local connection: RBXScriptConnection? = nil
	local handle = {} :: Handle

	function handle.Cancel(_: Handle)
		if done then
			return
		end
		done = true
		if connection then
			connection:Disconnect()
		end
		root:Destroy()
	end

	connection = RunService.RenderStepped:Connect(function()
		local f = (os.clock() - started) * FPS
		while not done and nextCue <= #cues and f >= cues[nextCue][1] do
			nextCue += 1
			cues[nextCue - 1][2]()
		end
		if done then
			return -- an onHit callback cancelled the effect
		end
		light.Brightness = curve(LIGHT, f)
		for _, tile in tiles do
			moveTile(tile, f, origin.Position.Y, scale)
		end
		if f >= TOTAL then
			handle:Cancel()
		end
	end)
	return handle
end

return Krakatau
