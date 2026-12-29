--!strict
--[[
	Plays a kit made by scripts/bake_kit.py. Client-side visual only: the server decides hits and damage.

		local KitPlayer = require(path.KitPlayer)
		local sunfall = KitPlayer.new(require(path.Blaze), { assets = require(path.Assets).Blaze, meshes = ReplicatedStorage.KitMeshes })
		sunfall:Play(rootPart.CFrame * CFrame.new(0, -3, 0), {
			onHit = function(index) ... end,   -- once per entry of beats.hits, in order
			flashes = not reducedMotion,       -- false removes impact frames and camera shake
			cinematic = isCaster,              -- true films the move with the kit's own camera path
			bodies = { character, target },    -- turned into flat silhouettes on impact frames
			onStop = function(seconds) ... end, -- a hit-stop begins: hold the animations for this long
		})
		sunfall:Cancel()
		sunfall:Destroy()

	The caster stands at the origin and faces -Z. The target of every kit stands 13 to 17 studs ahead.
	One player reuses its instances. Create a second one when two casts must overlap.
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local FALLBACK = "rbxasset://textures/particles/sparkles_main.dds"
local MAX_LINE = 16 -- a marching line needs one emitter per step, every other burst is one emitter

type Curve = { { any } }
type Layer = { [string]: any }
export type Kit = { name: string, fps: number, length: number, seed: number, beats: { [string]: any }, stops: { { number } }?, camera: { { number } }?, shake: { { number } }, meshes: { [string]: any }, layers: { Layer } }
export type Setup = { assets: { [string]: string }?, meshes: Instance?, parent: Instance?, quality: number?, boost: number? }
export type PlayOptions = { onHit: ((index: number) -> ())?, onEnd: ((finished: boolean) -> ())?, flashes: boolean?, cinematic: boolean?, bodies: { Instance }?, blackout: boolean?, onStop: ((seconds: number) -> ())?, speed: number? }

local KitPlayer = {}
KitPlayer.__index = KitPlayer

-- Curves ------------------------------------------------------------------

local function at(points: any, x: number): number
	if type(points) == "number" then
		return points
	end
	if x <= points[1][1] then
		return points[1][2]
	end
	for i = 2, #points do
		local a, b = points[i - 1], points[i]
		if x <= b[1] then
			return a[2] + (b[2] - a[2]) * (x - a[1]) / math.max(b[1] - a[1], 1e-6)
		end
	end
	return points[#points][2]
end

-- Kit frame shown at playback frame `shown`, and how fast time runs there.
-- A stop is { frame, frames held, frames of slow motion, its rate }.
local function warp(stops: { { number } }?, shown: number): (number, number)
	local late = 0
	for _, s in stops or {} do
		local past, slow, rate = shown - s[1] - late, s[3] or 0, s[4] or 1
		if past < 0 then
			break
		elseif past < s[2] then
			return s[1], 0
		elseif past < s[2] + slow then
			return s[1] + (past - s[2]) * rate, rate
		end
		late += s[2] + slow * (1 - rate)
	end
	return shown - late, 1
end

local function vec(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function hex(text: string): Color3
	return Color3.fromHex((string.gsub(text, "#", "")))
end

local function colorAt(points: Curve?, x: number): Color3
	if not points then
		return Color3.new(1, 1, 1)
	end
	for i = 2, #points do
		if x <= points[i][1] then
			local a, b = points[i - 1], points[i]
			return hex(a[2]):Lerp(hex(b[2]), math.clamp((x - a[1]) / math.max(b[1] - a[1], 1e-6), 0, 1))
		end
	end
	return hex(points[#points][2])
end

local function colors(points: Curve?): ColorSequence
	if not points then
		return ColorSequence.new(Color3.new(1, 1, 1))
	end
	local keys = {}
	if points[1][1] > 0 then
		table.insert(keys, ColorSequenceKeypoint.new(0, hex(points[1][2])))
	end
	for _, p in points do
		table.insert(keys, ColorSequenceKeypoint.new(p[1], hex(p[2])))
	end
	if points[#points][1] < 1 then
		table.insert(keys, ColorSequenceKeypoint.new(1, hex(points[#points][2])))
	end
	return ColorSequence.new(keys)
end

local function numbers(points: any, map: (number) -> (number, number)): NumberSequence
	local list: Curve = if type(points) == "number" then { { 0, points }, { 1, points } } else points
	local keys = {}
	local function add(t: number, v: number)
		local value, spread = map(v)
		table.insert(keys, NumberSequenceKeypoint.new(t, value, math.min(spread, value)))
	end
	if list[1][1] > 0 then
		add(0, list[1][2])
	end
	for _, p in list do
		add(p[1], p[2])
	end
	if list[#list][1] < 1 then
		add(1, list[#list][2])
	end
	return NumberSequence.new(keys)
end

local function span(v: any): (number, number)
	if type(v) == "table" then
		return v[1], v[2]
	end
	return v or 0, v or 0
end

local FADE = { { 0, 1 }, { 0.6, 1 }, { 1, 0 } }

local function clear(v: number): (number, number)
	return 1 - v, 0
end

-- Basis with +Y along `up`, used for emitters that throw along their attachment.
local function aim(position: Vector3, up: Vector3): CFrame
	local side = up:Cross(if math.abs(up.Y) > 0.99 then Vector3.zAxis else Vector3.yAxis).Unit
	return CFrame.fromMatrix(position, side, up)
end

local function make(class: string, parent: Instance?, props: { [string]: any }): any
	local o: any = Instance.new(class :: any)
	for key, value in props do
		o[key] = value
	end
	o.Parent = parent
	return o
end

local function part(parent: Instance, name: string): Part
	return make("Part", parent, { Name = name, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Transparency = 1, Size = Vector3.new(0.1, 0.1, 0.1) })
end

-- Building ----------------------------------------------------------------

function KitPlayer.new(kit: Kit, setup: Setup?)
	local s: Setup = setup or {}
	local self: any = setmetatable({}, KitPlayer)
	self.kit = kit
	self.random = Random.new(kit.seed)
	self.quality = math.clamp(s.quality or 1, 0.1, 1)
	self.boost = s.boost or 1 -- above 1 for places in full daylight, below 1 for dark caves
	self.assets = s.assets or {}
	self.meshes = s.meshes
	self.missing = {} :: { [string]: boolean }
	self.root = make("Folder", nil, { Name = kit.name .. "VFX" })
	self.home = s.parent or workspace
	self.anchor = part(self.root, "Anchor")
	self.cues = {} :: { { any } }
	self.live = {} :: { (number) -> () }
	self.resets = {} :: { () -> () }
	self.places = {} :: { { any } } -- parts that sit still in the space of the origin
	self.masks, self.sheets, self.style = {} :: { Highlight }, {} :: { Part }, 0
	self.held = {} :: { ParticleEmitter } -- emitters that obey a hit-stop
	for _, layer in kit.layers do
		local build = (KitPlayer :: any)["_" .. layer.t]
		if build then
			build(self, layer)
		end
	end
	for i, f in kit.beats.hits do
		table.insert(self.cues, { f, function()
			if self.options.onHit then
				self.options.onHit(i)
			end
		end })
	end
	for i, cue in self.cues do
		cue[3] = i -- table.sort is not stable, and layers on the same frame must keep their order
	end
	table.sort(self.cues, function(a, b)
		return if a[1] == b[1] then a[3] < b[3] else a[1] < b[1]
	end)
	return self
end

function KitPlayer._texture(self: any, key: string): string
	local id = self.assets[key]
	if id and id ~= "" then
		return id
	end
	self.missing[key] = true
	return FALLBACK
end

-- Particles. One emitter per layer, because every emitter is a draw call. The part it sits on gives the shape.
function KitPlayer._burst(self: any, l: Layer)
	if l.face == "flat" then
		return self:_flat(l)
	end
	local random: Random, fps = self.random, self.kit.fps
	local waves = l.waves or { { l.f, l.n or 1 } }
	local most = 0
	for _, w in waves do
		most = math.max(most, w[2])
	end
	local shape = l.shape or { "point" }
	local lowV, highV = span(l.vary or 1)
	local lowS, highS = span(l.speed)
	local lowL, highL = span(l.life)
	local lowR, highR = span(l.rot)
	local lowW, highW = span(l.spin)
	local face = l.face or "cam"
	local final = l.size[#l.size][2] * (lowV + highV) / 2
	local center = vec(l.at or { 0, 0, 0 })
	if face == "up" and l.foot then
		center += Vector3.yAxis * final * 0.5 -- upright cards grow from the floor, emitters place their centre
	end
	local radial = type(l.dir) == "string"
	local up = if radial or not l.dir then Vector3.yAxis else vec(l.dir).Unit
	local props: { [string]: any } = {
		Enabled = false,
		Texture = self:_texture(l.tex),
		LightInfluence = 0,
		LightEmission = l.light or 0.6,
		Brightness = (l.glow or 1) * self.boost,
		EmissionDirection = Enum.NormalId.Top,
		SpreadAngle = Vector2.new(l.spread or 0, l.spread or 0),
		Speed = NumberRange.new(math.max(lowS, 0.01), math.max(highS, 0.01)),
		Drag = l.drag or 0,
		Acceleration = if l.acc then vec(l.acc) else Vector3.zero,
		Lifetime = NumberRange.new(lowL / fps, highL / fps),
		Rotation = NumberRange.new(lowR, highR),
		RotSpeed = NumberRange.new(lowW, highW),
		Size = numbers(l.size, function(v)
			return v * (lowV + highV) / 2, v * (highV - lowV) / 2
		end),
		Transparency = numbers(l.fade or FADE, clear),
		Color = colors(l.tint),
		ZOffset = (l.z or 0) * 2,
		Orientation = if face == "vel"
			then Enum.ParticleOrientation.VelocityParallel
			elseif face == "up" then Enum.ParticleOrientation.FacingCameraWorldUp
			else Enum.ParticleOrientation.FacingCamera,
	}
	local flip = l.flip
	if flip then
		props.FlipbookLayout = if flip.grid == 8 then Enum.ParticleFlipbookLayout.Grid8x8 elseif flip.grid == 2 then Enum.ParticleFlipbookLayout.Grid2x2 else Enum.ParticleFlipbookLayout.Grid4x4
		-- One-shot sheets stretch over the life of the particle, so the framerate only matters for loops.
		props.FlipbookMode = if flip.loop then Enum.ParticleFlipbookMode.Loop else Enum.ParticleFlipbookMode.OneShot
		props.FlipbookFramerate = NumberRange.new(fps)
		props.FlipbookStartRandom = flip.loop
		if l.blend ~= nil then
			props.FlipbookBlendFrames = l.blend
		else
			props.FlipbookBlendFrames = flip.grid == 8 or lowL > flip.frames * 1.3
		end
	end
	local list: { ParticleEmitter } = {}
	local kind = shape[1]
	if kind == "line" then
		for i = 1, math.min(MAX_LINE, most) do
			local k = math.clamp((i - 0.5 + random:NextNumber(-0.35, 0.35)) / math.min(MAX_LINE, most), 0, 1)
			local holder = make("Attachment", self.anchor, { Name = "Step", CFrame = aim(center + vec(shape[2]):Lerp(vec(shape[3]), k), up) })
			table.insert(list, make("ParticleEmitter", holder, props))
		end
	elseif kind == "point" and not radial then
		table.insert(list, make("ParticleEmitter", make("Attachment", self.anchor, { Name = "Point", CFrame = aim(center, up) }), props))
	else
		local width = math.max((shape[2] or 0.25) * 2, 0.1)
		local size = Vector3.new(width, width, width)
		if radial then
			-- `rise` lifts the spray: only the upper cap of the ball throws.
			local low, high = span(l.rise)
			props.Shape, props.ShapeStyle = Enum.ParticleEmitterShape.Sphere, Enum.ParticleEmitterShapeStyle.Surface
			props.ShapeInOut = if l.dir == "in" then Enum.ParticleEmitterShapeInOut.Inward else Enum.ParticleEmitterShapeInOut.Outward
			props.ShapePartial = if l.rise then math.clamp(1 - (low + high) * 0.3, 0.3, 1) else 1
		elseif kind == "box" then
			props.Shape, props.ShapeStyle = Enum.ParticleEmitterShape.Box, Enum.ParticleEmitterShapeStyle.Volume
			size = Vector3.new(shape[2] * 2, shape[3] * 2, shape[4] * 2)
		elseif kind == "sphere" then
			props.Shape, props.ShapeStyle = Enum.ParticleEmitterShape.Sphere, Enum.ParticleEmitterShapeStyle.Volume
		else
			props.Shape, props.ShapeStyle = Enum.ParticleEmitterShape.Disc, Enum.ParticleEmitterShapeStyle.Volume
			props.ShapePartial = if kind == "ring" then 0.92 else 0
			size = Vector3.new(width, math.max(shape[3] or 0, 0.1), width)
		end
		local holder = part(self.root, "Emitter")
		holder.Size = size
		table.insert(self.places, { holder, if kind == "box" then CFrame.new(center) else aim(center, up) })
		if kind == "box" and up.Y < 0 then
			props.EmissionDirection = Enum.NormalId.Bottom
		end
		table.insert(list, make("ParticleEmitter", holder, props))
	end
	if not l.free then
		for _, e in list do
			table.insert(self.held, e)
		end
	end
	local turn = 0
	for _, w in waves do
		local count = if w[2] <= 2 then w[2] else math.max(1, math.round(w[2] * self.quality))
		local late: { [number]: number } = {}
		for i = 1, count do
			local d = (if l.loose then random:NextInteger(0, l.loose) else 0) + math.floor((i - 1) * (l.march or 0))
			late[d] = (late[d] or 0) + 1
		end
		for d, share in late do
			table.insert(self.cues, { w[1] + d, function()
				if #list == 1 then
					return list[1]:Emit(share)
				end
				for _ = 1, share do
					turn = turn % #list + 1 -- a marching line walks through its steps
					list[turn]:Emit(1)
				end
			end })
		end
	end
	table.insert(self.resets, function()
		turn = 0
		for _, e in list do
			e:Clear()
		end
	end)
end

KitPlayer._card = KitPlayer._burst

-- Cards with a fixed plane, such as sigils and cuts. A surface keeps the exact angle that particles cannot promise.
function KitPlayer._flat(self: any, l: Layer)
	local p = part(self.root, "Card")
	local normal = vec(l.dir).Unit
	local ref = if math.abs(normal.Y) > 0.9 then -Vector3.zAxis else Vector3.yAxis
	local right = ref:Cross(normal).Unit
	local plane = CFrame.fromMatrix(vec(l.at), right, normal:Cross(right), normal)
	local labels = {}
	for _, face in { Enum.NormalId.Back, Enum.NormalId.Front } do
		local gui = make("SurfaceGui", p, { Face = face, LightInfluence = 0, Brightness = (1 + (l.light or 0.6)) * self.boost, SizingMode = Enum.SurfaceGuiSizingMode.FixedSize, CanvasSize = Vector2.new(512, 512), Enabled = false })
		local label = make("ImageLabel", gui, { BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Image = self:_texture(l.tex) })
		if face == Enum.NormalId.Front then
			label.ImageRectOffset, label.ImageRectSize = Vector2.new(512, 0), Vector2.new(-512, 512) -- mirrored, as seen from behind
		end
		table.insert(labels, { gui, label })
	end
	local start, life = l.f, (span(l.life))
	local flip = l.flip
	local cell = if flip then 1024 / flip.grid else 0
	local shown = false
	local function show(on: boolean)
		if shown ~= on then
			shown = on
			for _, pair in labels do
				pair[1].Enabled = on
			end
		end
	end
	table.insert(self.live, function(f: number)
		local x = (f - start) / life
		if x < 0 or x >= 1 then
			return show(false)
		end
		local size = at(l.size, x)
		p.Size = Vector3.new(size, size, 0.05)
		p.CFrame = self.origin * plane * CFrame.Angles(0, 0, math.rad((l.rot or 0) + (l.spin or 0) * (f - start) / self.kit.fps))
		local color, hidden = colorAt(l.tint, x), 1 - at(l.fade or FADE, x)
		for i, pair in labels do
			pair[2].ImageColor3, pair[2].ImageTransparency = color, hidden
			if flip then
				local n = if flip.loop then math.floor(f - start) % flip.frames else math.min(math.floor(x * flip.frames), flip.frames - 1)
				local corner = Vector2.new(n % flip.grid, n // flip.grid) * cell
				pair[2].ImageRectOffset = if i == 2 then corner + Vector2.new(cell, 0) else corner
				pair[2].ImageRectSize = Vector2.new(if i == 2 then -cell else cell, cell)
			end
		end
		show(true)
	end)
	table.insert(self.resets, function()
		show(false)
	end)
end

-- Beams: attachments and curve handles follow the same Bezier as the preview.
function KitPlayer._beam(self: any, l: Layer)
	local random: Random = self.random
	local waves = l.waves or { { l.f, 1 } }
	local total, rough = 0, l.rough or 0.12
	for _, w in waves do
		total += w[2]
	end
	local axis = vec(l.axis or { 0, 0, 0 })
	local index = 0
	for _, w in waves do
		for _ = 1, w[2] do
			local slot = (index * 0.618034 % 1) * total + random:NextNumber(-0.3, 0.3)
			local wide = if total > 1 then random:NextNumber(0.65, 1.25) else 1
			local jr, jy = 1 + random:NextNumber(-rough, rough), 1 + random:NextNumber(-rough, rough)
			index += 1
			local function place(p: any): Vector3
				if p[1] then
					return vec(p)
				end
				local a = math.rad((p.a or 0) + (p.span or 360) * slot / total)
				return vec(p.at or { 0, 0, 0 }) + Vector3.new(math.cos(a) * p.r * jr, (p.y or 0) * jy, math.sin(a) * p.r * jr)
			end
			local a, b = place(l.from), place(l.to)
			local flat = Vector3.new(a.X - axis.X, 0, a.Z - axis.Z)
			local out = if flat.Magnitude > 0.01 then flat.Unit else Vector3.xAxis
			local p1 = if l.c0 then a + out * l.c0[1] + Vector3.yAxis * l.c0[2] else a:Lerp(b, 0.33)
			local p2 = if l.c1 then b + out * l.c1[1] + Vector3.yAxis * l.c1[2] else a:Lerp(b, 0.67)
			local a0 = make("Attachment", self.anchor, { Name = "From" })
			local a1 = make("Attachment", self.anchor, { Name = "To" })
			local beam: Beam = make("Beam", self.anchor, {
				Attachment0 = a0,
				Attachment1 = a1,
				Enabled = false,
				FaceCamera = true,
				Segments = l.segments or 20,
				Texture = self:_texture(l.tex),
				TextureMode = if l.tile then Enum.TextureMode.Wrap else Enum.TextureMode.Stretch,
				TextureLength = l.tile or 1,
				TextureSpeed = l.scroll or 0,
				LightInfluence = 0,
				LightEmission = l.light or 0.6,
				Brightness = (l.glow or 1) * self.boost,
				ZOffset = l.z or 0,
			})
			local start = w[1]
			local low, high = span(l.life)
			local life = random:NextNumber(low, high)
			local function handle(from: Vector3, toward: Vector3): (CFrame, number)
				local d = toward - from
				if d.Magnitude < 1e-3 then
					return CFrame.new(from), 0
				end
				local x = d.Unit
				local up = if math.abs(x.Y) > 0.99 then Vector3.zAxis else Vector3.yAxis
				local z = x:Cross(up).Unit
				return CFrame.fromMatrix(from, x, z:Cross(x)), d.Magnitude
			end
			table.insert(self.live, function(f: number)
				local age = f - start
				if age < 0 or age >= life then
					beam.Enabled = false
					return
				end
				local x = age / life
				local pull = at(l.open or 1, x)
				local function open(p: Vector3): Vector3
					return if l.open then Vector3.new(axis.X + (p.X - axis.X) * pull, p.Y * pull, axis.Z + (p.Z - axis.Z) * pull) else p
				end
				a0.CFrame, beam.CurveSize0 = handle(open(a), open(p1))
				-- The second handle lies on the far side of Attachment1, against its X axis.
				local cf, size = handle(open(b), open(p2))
				a1.CFrame, beam.CurveSize1 = cf * CFrame.Angles(0, math.pi, 0), size
				beam.Width0, beam.Width1 = l.w[1] * wide, l.w[2] * wide
				beam.Color = ColorSequence.new(colorAt(l.tint, x))
				local grown = 1 - (1 - math.clamp((age + 1) / math.max(l.grow or 1, 1), 0, 1)) ^ 2
				local drained = if l.drain then math.clamp((age - (life - l.drain)) / l.drain, 0, 1) else 0
				local head, tail = math.clamp(grown, 0.04, 1), math.clamp(drained, 0, 0.94)
				local hidden = 1 - at(l.fade or FADE, x)
				if head - tail < 0.03 then
					beam.Enabled = false
					return
				end
				local soft = math.min((head - tail) * 0.3, 0.12)
				local keys = { NumberSequenceKeypoint.new(0, 1) }
				if tail > 0 then
					table.insert(keys, NumberSequenceKeypoint.new(tail, 1))
				end
				table.insert(keys, NumberSequenceKeypoint.new(tail + soft, hidden))
				table.insert(keys, NumberSequenceKeypoint.new(head - soft, hidden))
				if head < 1 then
					table.insert(keys, NumberSequenceKeypoint.new(head, 1))
				end
				table.insert(keys, NumberSequenceKeypoint.new(1, 1))
				beam.Transparency = NumberSequence.new(keys)
				beam.Enabled = true
			end)
			table.insert(self.resets, function()
				beam.Enabled = false
			end)
		end
	end
end

-- Lightning: one channel that every stroke lights again. Only the leader and the first stroke show branches.
local FLASH = { 1, 0.72, 0.30, 0.14, 0.09, 0.06, 0.045, 0.03, 0.02, 0.01 }

function KitPlayer._bolt(self: any, l: Layer)
	local random: Random = self.random
	local texture = self:_texture(l.tex)
	local function sideways(d: Vector3): Vector3
		local other = Vector3.new(random:NextNumber(-1, 1), random:NextNumber(-1, 1), random:NextNumber(0.1, 1))
		local side = d:Cross(other)
		return if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	end
	local function jag(a: Vector3, b: Vector3, rough: number, levels: number): { Vector3 }
		local p = { a, b }
		for _ = 1, levels do
			local q = { p[1] }
			for i = 2, #p do
				local d = p[i] - p[i - 1]
				table.insert(q, (p[i] + p[i - 1]) * 0.5 + sideways(d) * d.Magnitude * rough * random:NextNumber(-1, 1))
				table.insert(q, p[i])
			end
			p = q
		end
		return p
	end
	local hue = hex(l.hue or "8f78ff")
	local function line(points: { Vector3 }, color: Color3): { Beam }
		local beams, last = {}, nil
		for _, q in points do
			local here = make("Attachment", self.anchor, { Name = "Joint", Position = q })
			if last then
				table.insert(beams, make("Beam", self.anchor, { Attachment0 = last, Attachment1 = here, Enabled = false, FaceCamera = true, Segments = 1, Texture = texture, TextureMode = Enum.TextureMode.Stretch, TextureLength = 1, TextureSpeed = 0,
					LightInfluence = 0, LightEmission = l.light or 1, Brightness = (l.glow or 1) * self.boost, Color = ColorSequence.new(color), ZOffset = l.z or 0 }))
			end
			last = here
		end
		return beams
	end
	local a, b = vec(l.from), vec(l.to)
	local levels = if self.quality >= 0.6 then 4 else 3
	local main = jag(a, b, l.rough or 0.16, levels)
	local halo, core = line(main, hue), line(main, Color3.new(1, 1, 1))
	local twigs = {}
	for _ = 1, math.round((l.branches or 4) * self.quality) do
		local k = random:NextInteger(3, #main - 3)
		local d = (b - a).Unit
		local tip = main[k] + (d * 0.75 + sideways(d)).Unit * (b - a).Magnitude * random:NextNumber(0.14, 0.34)
		table.insert(twigs, { k / #main, line(jag(main[k], tip, 0.24, 2), Color3.new(1, 1, 1):Lerp(hue, 0.35)) })
	end
	local w, lead = l.w or 1, l.leader or 0
	local function show(beams: { Beam }, reach: number, width: number, alpha: number)
		for i, beam in beams do
			local on = alpha > 0.012 and i <= math.ceil(#beams * reach)
			beam.Enabled = on
			if on then
				beam.Width0, beam.Width1 = width, width
				beam.Transparency = NumberSequence.new(1 - math.min(alpha, 1))
			end
		end
	end
	local dark = true
	local function draw(power: number, branch: number, reach: number)
		if power <= 0.012 and dark then
			return
		end
		dark = power <= 0.012
		if dark then
			power, branch = 0, 0 -- twigs are weighted up, so they must go out with the trunk
		end
		show(halo, reach, w * 3.4, 0.55 * power)
		show(core, reach, w * (0.35 + 0.65 * power), power * 1.6)
		for _, t in twigs do
			show(t[2], 1, w * 0.42 * (0.4 + 0.6 * power), if t[1] <= reach then branch * 1.3 else 0)
		end
	end
	table.insert(self.live, function(f: number)
		local age = f - l.f
		if age < -lead then
			return draw(0, 0, 0)
		elseif age < 0 then
			return draw(0.16, 0.7, math.clamp((age + lead + 1) / lead, 0, 1))
		end
		local best, first = 0, false
		for i, s in l.strikes or { { 0, 1 }, { 4, 0.6 }, { 8, 0.35 } } do
			local v = s[2] * (if age >= s[1] then FLASH[math.floor(age - s[1]) + 1] or 0 else 0)
			if v > best then
				best, first = v, i == 1
			end
		end
		draw(best, if first then best else 0, 1)
	end)
	table.insert(self.resets, function()
		draw(0, 0, 0)
	end)
end

-- Ribbons: a trail pulled along the painted path.
function KitPlayer._ribbon(self: any, l: Layer)
	local fps = self.kit.fps
	local function pick(list: { number }?, i: number): number
		return if list then list[(i - 1) % #list + 1] else 0
	end
	local function column(k: number): Curve
		local out = {}
		for _, p in l.path do
			table.insert(out, { p[1], p[k] })
		end
		return out
	end
	local angle, radius, height = column(2), column(3), column(4)
	for i = 1, l.n or 1 do
		local p = part(self.root, "Ribbon")
		local top = make("Attachment", p, { Position = Vector3.new(0, l.w / 2, 0) })
		local bottom = make("Attachment", p, { Position = Vector3.new(0, -l.w / 2, 0) })
		local trail: Trail = make("Trail", p, {
			Attachment0 = top,
			Attachment1 = bottom,
			Enabled = false,
			FaceCamera = true,
			Lifetime = l.len / fps,
			MinLength = 0.05,
			Texture = self:_texture(l.tex),
			TextureMode = Enum.TextureMode.Wrap,
			TextureLength = l.tile or 8,
			WidthScale = numbers(l.width or { { 0, 1 }, { 1, 0 } }, function(v)
				return math.clamp(v, 0, 1), 0
			end),
			Transparency = numbers(l.fade or { { 0, 1 }, { 0.7, 1 }, { 1, 0 } }, clear),
			Color = colors(l.tint),
			LightInfluence = 0,
			LightEmission = l.light or 0.6,
			Brightness = (l.glow or 1) * self.boost,
		})
		local tilt, lift, phase, first, last = math.rad(pick(l.tilt, i)), pick(l.lift, i), pick(l.phase, i), l.f[1] + pick(l.late, i), l.f[2]
		local running = false
		table.insert(self.live, function(f: number)
			if f < first or f > last then
				if running then
					running, trail.Enabled = false, false
				end
				return
			end
			local a, r = math.rad(at(angle, f) + phase), at(radius, f)
			local q = Vector3.new(math.cos(a) * r, math.sin(a) * r * math.sin(tilt) + at(height, f) + lift, math.sin(a) * r * math.cos(tilt))
			p.CFrame = self.origin * CFrame.new(vec(l.at or { 0, 0, 0 }) + q)
			if not running then
				trail:Clear()
				running, trail.Enabled = true, true
			end
		end)
		table.insert(self.resets, function()
			running, trail.Enabled = false, false
			trail:Clear()
		end)
	end
end

function KitPlayer._mesh(self: any, name: string, texture: string): MeshPart?
	local source = self.meshes and self.meshes:FindFirstChild(name)
	if not source then
		self.missing[if self.meshes then name else "meshes"] = true
		return nil
	end
	local p = source:Clone()
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.TextureID, p.Color, p.Transparency = texture, Color3.fromRGB(244, 253, 255), 1
	p.Parent = self.root
	return p
end

-- Debris: real rocks on closed-form arcs with one bounce. No physics, so every client sees the same flight.
function KitPlayer._debris(self: any, l: Layer)
	local random: Random, fps, info = self.random, self.kit.fps, self.kit.meshes
	local texture, g = self:_texture(l.tex), l.gravity or 62
	local lowS, highS = span(l.speed)
	local lowZ, highZ = span(l.size)
	local lowL, highL = span(l.life)
	local lowR, highR = span(l.rise or 1)
	local shape = l.shape or { "point" }
	for _, w in l.waves or { { l.f, l.n or 1 } } do
		for i = 1, math.max(1, math.round(w[2] * self.quality)) do
			local name = l.mesh[random:NextInteger(1, #l.mesh)]
			local p = self:_mesh(name, texture)
			if not p then
				continue
			end
			local angle = (i + random:NextNumber(0, 0.9)) / w[2] * math.pi * 2
			local out = Vector3.new(math.cos(angle), 0, math.sin(angle))
			local home = vec(l.at or { 0, 0, 0 }) + out * (shape[2] or 0) + Vector3.yAxis * random:NextNumber() * (shape[3] or 0)
			local v = (out + Vector3.yAxis * random:NextNumber(lowR, highR)).Unit * random:NextNumber(lowS, highS)
			local along = Vector3.new(v.X, 0, v.Z)
			local start, life = w[1] + random:NextNumber(0, l.loose or 0), random:NextNumber(lowL, highL)
			local axis, spin = Vector3.new(random:NextNumber(-1, 1), random:NextNumber(-1, 1), random:NextNumber(0.1, 1)).Unit, random:NextNumber(-12, 12)
			local size = vec(info[name].size) * random:NextNumber(lowZ, highZ) * Vector3.new(1, random:NextNumber(0.6, 1), random:NextNumber(0.7, 1.2))
			local land = if g > 0 then (v.Y + math.sqrt(math.max(v.Y ^ 2 + 2 * g * math.max(home.Y - 0.1, 0), 0))) / g else math.huge
			table.insert(self.live, function(f: number)
				local x, t = (f - start) / life, (f - start) / fps
				local on = x >= 0 and x < 1
				p.Transparency = if on then 0 else 1
				if not on then
					return
				end
				local q, turned
				if t < land then
					q, turned = home + v * t - Vector3.yAxis * 0.5 * g * t * t, spin * t
				else
					local u, hop = t - land, (g * land - v.Y) * 0.32
					local air = 2 * hop / g
					q = home + along * (land + math.min(u, air) * 0.55 + 0.1 * (1 - math.exp(-math.max(u - air, 0) * 9)))
					q = Vector3.new(q.X, if u < air then hop * u - 0.5 * g * u * u else 0, q.Z)
					turned = spin * land + spin * 0.4 * math.min(u, air)
				end
				local shrink = 1 - math.clamp((x - 0.78) / 0.22, 0, 1)
				p.Size = size * math.max(shrink, 0.02)
				p.CFrame = self.origin * CFrame.new(q.X, math.max(q.Y, 0.1) + size.Y * 0.2, q.Z) * CFrame.fromAxisAngle(axis, turned)
			end)
			table.insert(self.resets, function()
				p.Transparency = 1
			end)
		end
	end
end

-- Solids: imported MeshParts that rise with overshoot, hold, then swap for pre-cut pieces.
function KitPlayer._solid(self: any, l: Layer)
	local random: Random, fps, info = self.random, self.kit.fps, self.kit.meshes
	local texture = self:_texture(l.tex)
	local function clone(name: string): MeshPart?
		return self:_mesh(name, texture)
	end
	-- Neon without a texture is the closest thing to a white-hot frame.
	local function heat(p: MeshPart, hot: boolean)
		local id = if hot then "" else texture
		if p.TextureID ~= id then
			p.TextureID = id
			p.Material = if hot then Enum.Material.Neon else Enum.Material.SmoothPlastic
			p.Color = if hot and l.hot then hex(l.hot) else Color3.fromRGB(244, 253, 255)
		end
	end
	local fall = l.drop or { 0, 0 } -- { height, frames }: comes down fast and lands on its frame
	local cut, last, most = l.shatter or math.huge, l["end"] or math.huge, l.pieces or math.huge
	for i, item in l.items do
		local name = l.mesh[(item.m or i - 1) % #l.mesh + 1]
		local whole = clone(name)
		if whole then
			local az = math.rad(item.a or 0)
			local lean = CFrame.fromAxisAngle(Vector3.new(math.sin(az), 0, -math.cos(az)), -math.rad(item.lean or 0)) * CFrame.Angles(0, item.turn or (i - 1) * 1.7, 0)
			local size = Vector3.new(item.w or item.h, item.h, item.w or item.h)
			local spot = vec(item.at)
			local pieces = {}
			if l.shatter then
				local k = 0
				while info[name .. "_p" .. k] and k < most do
					-- Low quality keeps every second piece: moving parts cost more than particles.
					local piece = if self.quality >= 0.6 or k % 2 == 0 then clone(name .. "_p" .. k) else nil
					if piece then
						local box = info[name .. "_p" .. k]
						local offset = lean * (vec(box.center) * size)
						local dir = Vector3.new(offset.X * 0.9 + random:NextNumber(-1, 1), random:NextNumber(0, 1.4), offset.Z * 0.9 + random:NextNumber(-1, 1)).Unit
						local low, high = span(l.burst or { 14, 34 })
						table.insert(pieces, {
							part = piece, offset = offset, dir = dir, speed = random:NextNumber(low, high), size = vec(box.size) * size, life = random:NextNumber(16, 34),
							axis = Vector3.new(random:NextNumber(-1, 1), random:NextNumber(-1, 1), random:NextNumber(0.1, 1)).Unit, spin = random:NextNumber(-9, 9),
						})
					end
					k += 1
				end
			end
			local box = info[name]
			table.insert(self.live, function(f: number)
				local age = f - item.f
				local on = age >= -fall[2] and f < cut and f < last
				whole.Transparency = if on then 0 else 1
				if on then
					local x = if fall[2] > 0 then 0 else math.clamp((age + 1) / (l.rise or 4), 0, 1) - 1
					local high = fall[1] * (1 - math.clamp(1 + age / math.max(fall[2], 1), 0, 1) ^ 2.2)
					local g = math.max(1 + 2.6 * x ^ 3 + 1.6 * x ^ 2, 0.02)
					local sink = math.clamp((f - (l.sink or math.huge)) / 14, 0, 1)
					local thick = math.min(1, 0.55 + 0.45 * g)
					local now = size * Vector3.new(thick, g, thick)
					whole.Size = vec(box.size) * now
					whole.CFrame = self.origin * CFrame.new(spot + Vector3.yAxis * (high - sink * sink * (3 - 2 * sink) * size.Y * 1.1)) * lean * CFrame.new(vec(box.center) * now)
					heat(whole, math.max((l.flash or 0.9) * math.exp(-math.abs(age) / 3), at(l.heat or 0, f)) > 0.5)
				end
				for _, p in pieces do
					local t = (f - cut) / fps
					local x = t * fps / p.life
					local flying = t >= 0 and x < 1
					p.part.Transparency = if flying then 0 else 1
					if flying then
						local k = 2.4 * 0.69314718
						local e = math.exp(-k * t)
						local q = spot + p.offset + p.dir * p.speed * (1 - e) / k - Vector3.yAxis * 46 * (t / k - (1 - e) / k ^ 2)
						local shrink = 1 - math.clamp((x - 0.55) / 0.45, 0, 1)
						p.part.Size = p.size * math.max(shrink, 0.02)
						p.part.CFrame = self.origin * CFrame.new(q.X, math.max(q.Y, 0.1), q.Z) * CFrame.fromAxisAngle(p.axis, p.spin * t) * lean
						heat(p.part, t < 2 / fps and (l.flash or 0.9) > 0)
					end
				end
			end)
			table.insert(self.resets, function()
				whole.Transparency = 1
				for _, p in pieces do
					p.part.Transparency = 1
				end
			end)
		end
	end
end

function KitPlayer._light(self: any, l: Layer)
	local holder = make("Attachment", self.anchor, { Name = "Light", CFrame = CFrame.new(vec(l.at)) })
	local light: PointLight = make("PointLight", holder, { Color = hex(l.color), Range = math.min(l.range or 44, 120), Brightness = 0, Shadows = l.shadows == true and self.quality >= 0.8 })
	table.insert(self.live, function(f: number)
		light.Brightness = at(l.keys, f) * 1.6
	end)
	table.insert(self.resets, function()
		light.Brightness = 0
	end)
end

function KitPlayer._dim(self: any, l: Layer)
	self.dim = l.keys
end

function KitPlayer._impact(self: any, l: Layer)
	self.impact = l
end

-- Screen: a colour correction for the dark beat and the impact frames, and drawn lines on top.
function KitPlayer._screen(self: any)
	local player = Players.LocalPlayer
	self.grade = make("ColorCorrectionEffect", Lighting, { Name = self.kit.name .. "Grade", Enabled = false })
	if self.impact and player then
		local gui = make("ScreenGui", player:FindFirstChildOfClass("PlayerGui"), { Name = self.kit.name .. "Lines", IgnoreGuiInset = true, DisplayOrder = -1, Enabled = false, ResetOnSpawn = false })
		self.lines = make("ImageLabel", gui, { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1.8, 1.8), Image = self:_texture(self.impact.tex) })
		self.gui = gui
	end
	if self.impact then
		-- In daylight an impact frame would turn the whole screen white. A black sheet behind the effect and one on the floor keep it a silhouette.
		for i = 1, 2 do
			local sheet = part(self.root, "Blackout")
			sheet.Material, sheet.Color = Enum.Material.Neon, Color3.new()
			sheet.Size = if i == 1 then Vector3.new(2000, 2000, 0.2) else Vector3.new(400, 0.05, 400)
			self.sheets[i] = sheet
		end
	end
end

function KitPlayer._grade(self: any, f: number, shown: number)
	local grade: ColorCorrectionEffect = self.grade
	local dim = if self.dim then at(self.dim, f) else 0
	local style = 0
	if self.impact and self.options.flashes ~= false then
		for i, frame in self.impact.f do
			if math.floor(f) == frame then
				style = self.impact.style[i]
			end
		end
	end
	-- Hit-stop and slow motion must not stretch a flash: three frames on screen, then the picture comes back.
	if style == 0 then
		self.flashed = nil
	else
		self.flashed = self.flashed or shown
		if shown - self.flashed >= 3 then
			style = 0
		end
	end
	if style ~= self.style then
		self.style = style
		for i, body in self.options.bodies or {} do
			local h = self.masks[i]
			if not h then
				h = make("Highlight", self.anchor, { OutlineTransparency = 1, FillTransparency = 1, Enabled = false })
				self.masks[i] = h
			end
			h.Adornee, h.Enabled = body, style > 0
			h.FillTransparency = if style > 0 then 0 else 1
			h.FillColor = if i == 1 then Color3.new(1, 1, 1) else Color3.new()
		end
	end
	local black = style > 0
	if black then
		black = if self.options.blackout ~= nil then self.options.blackout else Lighting.ClockTime > 6 and Lighting.ClockTime < 18
	end
	for i, sheet in self.sheets do
		sheet.Transparency = if black then 0 else 1
		if black then
			local view, centre = workspace.CurrentCamera.CFrame, (self.origin * CFrame.new(vec(self.impact.at))).Position
			sheet.CFrame = if i == 1 then view * CFrame.new(0, 0, -(math.abs((centre - view.Position):Dot(view.LookVector)) + 60)) else self.origin * CFrame.new(0, 0.03, 0)
		end
	end
	grade.Enabled = dim > 0 or style > 0
	grade.Brightness = if style > 0 then -0.12 else -0.10 * dim
	grade.Contrast = if style > 0 then 3 else 0.12 * dim
	grade.Saturation = if style > 0 then -1 else -0.15 * dim
	grade.TintColor = if style == 1 then hex(self.impact.pale) elseif style > 1 then hex(self.impact.hue) else Color3.new(1, 1, 1)
	if self.gui then
		self.gui.Enabled = style == 1 or style == 2
		if self.gui.Enabled then
			local camera = workspace.CurrentCamera
			local point = camera:WorldToViewportPoint((self.origin * CFrame.new(vec(self.impact.at))).Position)
			self.lines.Position = UDim2.fromOffset(point.X, point.Y)
			self.lines.ImageColor3 = if style == 1 then Color3.new(1, 1, 1) else Color3.new()
			self.lines.Rotation = if math.floor(f) % 2 == 0 then 0 else 180
		end
	end
end

-- Camera path, in the space of the origin. Position and target move together, field of view with them.
function KitPlayer._film(self: any, f: number)
	local keys = self.kit.camera
	local a, b = keys[1], keys[1]
	for _, k in keys do
		b = k
		if f < k[1] then
			break
		end
		a = k
	end
	local x = if b[1] > a[1] then math.clamp((f - a[1]) / (b[1] - a[1]), 0, 1) else 0
	x = x * x * (3 - 2 * x)
	local function mix(i: number): number
		return a[i] + (b[i] - a[i]) * x
	end
	local camera = workspace.CurrentCamera
	local from, to = self.origin * Vector3.new(mix(2), mix(3), mix(4)), self.origin * Vector3.new(mix(5), mix(6), mix(7))
	camera.CFrame = CFrame.lookAt(from, to)
	camera.FieldOfView = mix(8)
end

-- Playback ----------------------------------------------------------------

function KitPlayer.Play(self: any, origin: CFrame, options: PlayOptions?)
	assert(not self.destroyed, "this kit player was destroyed")
	self:Cancel()
	self.options = options or {}
	self.origin = origin
	self.anchor.CFrame = origin
	for _, p in self.places do
		p[1].CFrame = origin * p[2]
	end
	self.root.Parent = self.home
	if not self.grade then
		self:_screen()
	end
	if next(self.missing) then
		local names = {}
		for key in self.missing do
			table.insert(names, key)
		end
		table.sort(names)
		warn(self.kit.name .. " is playing without: " .. table.concat(names, ", "))
	end
	local started, cue, token = os.clock(), 1, {}
	self.token = token
	if self.options.cinematic and self.kit.camera then
		local camera = workspace.CurrentCamera
		self.before = { camera, camera.CameraType, camera.FieldOfView, camera.CFrame }
		camera.CameraType = Enum.CameraType.Scriptable
	end
	self.bound = self.kit.name .. "VFX" .. tostring(token)
	local pace, hold = 1, -1
	RunService:BindToRenderStep(self.bound, Enum.RenderPriority.Camera.Value + 1, function()
		local speed = self.options.speed or 1
		local shown = (os.clock() - started) * self.kit.fps * speed
		local f, rate = warp(self.kit.stops, shown)
		if rate ~= pace then
			pace = rate
			for _, e in self.held do
				e.TimeScale = rate -- sparks marked `free` in the spec keep flying
			end
			if rate == 0 and hold ~= f then
				hold = f
				for _, s in self.kit.stops do
					if s[1] == f and self.options.onStop then
						self.options.onStop(s[2] / self.kit.fps / speed)
					end
				end
				if self.token ~= token then
					return
				end
			end
		end
		while self.token == token and cue <= #self.cues and f >= self.cues[cue][1] do
			cue += 1
			self.cues[cue - 1][2]()
		end
		if self.token ~= token then
			return -- a callback cancelled or restarted the kit
		end
		for _, update in self.live do
			update(f)
		end
		self:_grade(f, shown)
		if self.before then
			self:_film(f)
		end
		if self.options.flashes ~= false then
			-- Hits add trauma that drains at a steady rate. Its square keeps small hits quiet and lets the last one win.
			local trauma = 0
			for _, s in self.kit.shake do
				if f >= s[1] then
					trauma += math.max(0, s[2] * 0.8 - (f - s[1]) / 26)
				end
			end
			if trauma > 0.01 then
				local power = math.min(trauma, 1) ^ 2
				local camera = workspace.CurrentCamera
				camera.CFrame *= CFrame.new(math.noise(shown * 0.42, 1) * power * 2, math.noise(shown * 0.47, 2) * power * 2, 0) * CFrame.Angles(0, 0, math.noise(shown * 0.4, 3) * power * 0.05)
			end
		end
		if f >= self.kit.length then
			self:_stop(true)
		end
	end)
end

function KitPlayer._stop(self: any, finished: boolean)
	if not self.token then
		return
	end
	self.token = nil
	RunService:UnbindFromRenderStep(self.bound)
	for _, reset in self.resets do
		reset()
	end
	for _, e in self.held do
		e.TimeScale = 1
	end
	for _, h in self.masks do
		h.Enabled = false
	end
	for _, sheet in self.sheets do
		sheet.Transparency = 1
	end
	self.style = 0
	if self.grade then
		self.grade.Enabled = false
	end
	if self.gui then
		self.gui.Enabled = false
	end
	self.root.Parent = nil
	if self.before then
		local camera, kind, view, spot = table.unpack(self.before)
		camera.CameraType, camera.FieldOfView, camera.CFrame = kind, view, spot
		self.before = nil
	end
	if self.options.onEnd then
		self.options.onEnd(finished)
	end
end

function KitPlayer.Cancel(self: any)
	self:_stop(false)
end

function KitPlayer.Destroy(self: any)
	if self.destroyed then
		return
	end
	self:Cancel()
	self.destroyed = true
	self.root:Destroy()
	if self.grade then
		self.grade:Destroy()
	end
	if self.gui then
		self.gui:Destroy()
	end
end

return KitPlayer
