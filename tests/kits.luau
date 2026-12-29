-- Runs KitPlayer against a stand-in for the Roblox API with working vector and matrix maths.
-- vfx.test.mjs puts PLAYER, KITS, ENUMS and PROPS in front of this file. It checks timing, geometry and clean-up, not looks.
local now, bound, live, warned = 0, {}, {}, nil

local function finite(...)
	for _, v in { ... } do
		assert(type(v) == "number" and v == v and math.abs(v) < 1e6, "bad number")
	end
end
local V = {}
V.__index = function(a, k)
	if k == "Magnitude" then return math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) end
	if k == "Unit" then assert(a.Magnitude > 1e-9, "unit of a zero vector") return a / a.Magnitude end
	return V[k]
end
Vector3 = { new = function(x, y, z)
	x, y, z = x or 0, y or 0, z or 0
	finite(x, y, z)
	return setmetatable({ X = x, Y = y, Z = z }, V)
end }
V.__add = function(a, b) return Vector3.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V.__sub = function(a, b) return Vector3.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V.__unm = function(a) return Vector3.new(-a.X, -a.Y, -a.Z) end
V.__mul = function(a, b)
	if type(a) == "number" then a, b = b, a end
	if type(b) == "number" then return Vector3.new(a.X * b, a.Y * b, a.Z * b) end
	return Vector3.new(a.X * b.X, a.Y * b.Y, a.Z * b.Z)
end
V.__div = function(a, b) return a * (1 / b) end
function V.Cross(a, b) return Vector3.new(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end
function V.Dot(a, b) return a.X * b.X + a.Y * b.Y + a.Z * b.Z end
function V.Lerp(a, b, t) return a + (b - a) * t end
Vector3.zero, Vector3.xAxis, Vector3.yAxis, Vector3.zAxis = Vector3.new(), Vector3.new(1, 0, 0), Vector3.new(0, 1, 0), Vector3.new(0, 0, 1)
local P = {}
P.__index = P
Vector2 = { new = function(x, y) finite(x, y) return setmetatable({ X = x, Y = y }, P) end }
P.__add = function(a, b) return Vector2.new(a.X + b.X, a.Y + b.Y) end
P.__mul = function(a, b) return Vector2.new(a.X * b, a.Y * b) end
UDim2 = { fromScale = function(x, y) return { x, y } end, fromOffset = function(x, y) return { x, y } end }

local C = {}
C.__index = C
local function frame(p, x, y, z) return setmetatable({ Position = p, XVector = x, YVector = y, ZVector = z, LookVector = z * -1 }, C) end
local function turn(c, v) return c.XVector * v.X + c.YVector * v.Y + c.ZVector * v.Z end
C.__mul = function(a, b)
	if getmetatable(b) == V then return a.Position + turn(a, b) end
	return frame(a.Position + turn(a, b.Position), turn(a, b.XVector), turn(a, b.YVector), turn(a, b.ZVector))
end
CFrame = {}
function CFrame.new(x, y, z) return frame(if type(x) == "table" then x else Vector3.new(x, y, z), Vector3.xAxis, Vector3.yAxis, Vector3.zAxis) end
function CFrame.fromMatrix(p, x, y, z)
	z = z or x:Cross(y)
	for _, pair in { { x, y }, { y, z }, { x, z } } do assert(math.abs(pair[1]:Dot(pair[2])) < 1e-6, "axes are not perpendicular") end
	assert((x:Cross(y) - z).Magnitude < 1e-6 and math.abs(x.Magnitude - 1) < 1e-6, "not a right-handed rotation")
	return frame(p, x, y, z)
end
function CFrame.fromAxisAngle(axis, a)
	local k, c, s = axis.Unit, math.cos(a), math.sin(a)
	local function r(v) return v * c + k:Cross(v) * s + k * (k:Dot(v) * (1 - c)) end
	return frame(Vector3.zero, r(Vector3.xAxis), r(Vector3.yAxis), r(Vector3.zAxis))
end
function CFrame.lookAt(from, to)
	local z = (from - to).Unit
	local x = Vector3.yAxis:Cross(z).Unit
	return frame(from, x, z:Cross(x), z)
end
function CFrame.Angles(x, y, z) return CFrame.fromAxisAngle(Vector3.xAxis, x) * CFrame.fromAxisAngle(Vector3.yAxis, y) * CFrame.fromAxisAngle(Vector3.zAxis, z) end

local K = {}
K.__index = K
Color3 = { new = function(r, g, b) finite(r or 0, g or 0, b or 0) return setmetatable({ R = r or 0, G = g or 0, B = b or 0 }, K) end }
function Color3.fromRGB(r, g, b) return Color3.new(r / 255, g / 255, b / 255) end
function Color3.fromHex(h)
	assert(#h == 6, "bad colour " .. h)
	return Color3.fromRGB(tonumber(string.sub(h, 1, 2), 16), tonumber(string.sub(h, 3, 4), 16), tonumber(string.sub(h, 5, 6), 16))
end
function K.Lerp(a, b, t) return Color3.new(a.R + (b.R - a.R) * t, a.G + (b.G - a.G) * t, a.B + (b.B - a.B) * t) end
local function sequence(points)
	assert(#points >= 2 and #points <= 20, "a sequence takes 2 to 20 keypoints")
	assert(points[1].Time == 0 and points[#points].Time == 1, "a sequence must span 0 to 1")
	for i = 2, #points do assert(points[i].Time >= points[i - 1].Time, "keypoints out of order") end
	return { Keypoints = points }
end
NumberSequenceKeypoint = { new = function(t, v, e) finite(t, v, e or 0) assert(v >= -1e-9, "negative key") return { Time = t, Value = v, Envelope = e or 0 } end }
ColorSequenceKeypoint = { new = function(t, v) return { Time = t, Value = v } end }
NumberSequence = { new = function(a) if type(a) == "number" then assert(a >= -1e-9 and a <= 1 + 1e-9, "transparency out of range") return { Keypoints = { a, a } } end return sequence(a) end }
ColorSequence = { new = function(a) return if a.R then { Keypoints = { a, a } } else sequence(a) end }
NumberRange = { new = function(a, b) finite(a, b or a) assert((b or a) >= a, "reversed range") return { Min = a, Max = b or a } end }
Random = { new = function(seed) local s = seed * 7919 + 1
	local function n() s = (s * 16807) % 2147483647 return s / 2147483647 end
	return { NextNumber = function(_, a, b) return (a or 0) + ((b or 1) - (a or 0)) * n() end, NextInteger = function(_, a, b) return a + math.floor(n() * (b - a + 1)) end }
end }
Enum = setmetatable({}, { __index = function(_, group)
	assert(ENUMS[group], "unknown enum " .. group)
	return setmetatable({}, { __index = function(_, item)
		if group == "RenderPriority" then return { Value = 200 } end
		assert(ENUMS[group][item], `unknown item {group}.{item}`)
		return group .. "." .. item
	end })
end })

local emitted, peak = 0, 0
local function instance(class)
	local data, methods, object = { ClassName = class, children = {} }, {}, nil
	function methods.Destroy() data.gone = true live[object] = nil for _, c in data.children do c:Destroy() end end
	function methods.Emit(_, n) assert(not data.gone and n >= 1, "emit") emitted += n end
	function methods.Clear() assert(not data.gone, "clear after destroy") end
	function methods.Clone() local c = instance(class) c.Name, c.Size = data.Name, data.Size return c end
	function methods.FindFirstChildOfClass() return instance("PlayerGui") end
	function methods.FindFirstChild(_, name) for _, c in data.children do if c.Name == name then return c end end return nil end
	object = setmetatable({}, { __index = function(_, k)
		return if methods[k] then methods[k] else data[k]
	end, __newindex = function(_, k, v)
		assert(not data.gone, "write after destroy: " .. k)
		assert(PROPS[class] == nil or k == "Name" or k == "Parent" or PROPS[class][k], `unknown property {class}.{k}`)
		if k == "Parent" and v and v.children then table.insert(v.children, object) end
		data[k] = v
	end })
	live[object] = true
	return object
end
Instance = { new = instance }
workspace = { children = {}, CurrentCamera = { CFrame = CFrame.new(20, 5, 0), FieldOfView = 70, CameraType = "Custom", WorldToViewportPoint = function() return Vector3.new(640, 360, 10) end } }
local player = instance("Player")
local lighting = { children = {}, ClockTime = 0 }
game = { GetService = function(_, name)
	if name == "Players" then return { LocalPlayer = player } end
	if name == "Lighting" then return lighting end
	return { BindToRenderStep = function(_, id, _, fn) assert(not bound[id], "bound twice") bound[id] = fn end, UnbindFromRenderStep = function(_, id) assert(bound[id], "not bound") bound[id] = nil end }
end }
warn = function(text) warned = text end
os = { clock = function() return now end }

local function count(t) local n = 0 for _ in t do n += 1 end return n end
local function step() local fn = nil for _, f in bound do fn = f end if fn then fn() end return fn ~= nil end
local KitPlayer = PLAYER()
local report = {}

for name in KITS do
	local kit = KITS[name]
	local assets, meshes = {}, instance("Folder")
	for _, l in kit.layers do if l.tex then assets[l.tex] = "rbxassetid://1" end end
	for mesh, box in kit.meshes do local p = instance("MeshPart") p.Name, p.Size = mesh, Vector3.new(box.size[1], box.size[2], box.size[3]) p.Parent = meshes end
	local before = count(live)
	local fx = KitPlayer.new(kit, { assets = assets, meshes = if count(kit.meshes) > 0 then meshes else nil })
	local origin = CFrame.new(40, 12, -7) * CFrame.Angles(0, 0.8, 0)
	for _, fps in { 144, 60, 30, 9 } do
		local hits, ended, start = {}, nil, now
		emitted = 0
		fx:Play(origin, { onHit = function(i) table.insert(hits, { i, (now - start) * 30 }) end, onEnd = function(done) ended = done end })
		local shown = 0
		while step() and now - start < 14 do
			now += 1 / fps
			local f, on = (now - start) * 30, 0
			for o in live do
				if o.ClassName == "Beam" and o.Enabled then
					on += 1
					assert((o.CurveSize0 or 0) >= 0 and (o.CurveSize1 or 0) >= 0 and o.Width0 > 0, "beam shape")
				elseif o.ClassName == "MeshPart" and o.Transparency == 0 then
					on += 1
					assert(o.Size.X > 0 and o.Size.Y > 0 and o.Size.Z > 0, "solid size")
				end
			end
			shown = math.max(shown, on)
		end
		assert(ended == true, "the kit finishes")
		assert(#hits == #kit.beats.hits, "one call per hit")
		for i, h in hits do
			assert(h[1] == i, "hits in order")
			local due = kit.beats.hits[i]
			for _, s in kit.stops do
				local past, slow, rate = due - s[1], s[3] or 0, s[4] or 1
				if s[1] < kit.beats.hits[i] then due += s[2] + math.min(slow, (kit.beats.hits[i] - s[1]) / rate) * (1 - rate) end
			end
			assert(h[2] >= due - 1e-6 and h[2] <= due + 60 / fps + 1e-6, `hit {i} landed at {h[2]}, due at {due}`)
		end
		assert(count(bound) == 0 and fx.root.Parent == nil, "parked after the end")
		for o in live do
			assert(not ((o.ClassName == "Beam" or o.ClassName == "Trail" or o.ClassName == "SurfaceGui" or o.ClassName == "ColorCorrectionEffect") and o.Enabled), o.ClassName .. " left on")
			assert(not (o.ClassName == "PointLight" and o.Brightness ~= 0), "light left on")
		end
		if fps == 60 then
			local emitters = 0
			for o in live do if o.ClassName == "ParticleEmitter" then emitters += 1 end end
			assert(emitters <= 80, `{kit.name} needs {emitters} emitters`)
			table.insert(report, `{kit.name}: {emitters} emitters`)
		end
		if fps == 60 then table.insert(report, `{kit.name}: {emitted} particles, up to {shown} beams and solids at once, {count(live) - before} instances`) end
	end
	assert(warned == nil, "nothing is missing: " .. tostring(warned))
	-- A cancel from inside a hit, then a second play, then no flashes.
	fx:Play(origin, { onHit = function() fx:Cancel() end })
	now += 5
	step()
	assert(count(bound) == 0, "cancel from a callback")
	-- A cancel half way, with lights, beams and solids on screen.
	for _, stop in kit.beats.hits do
		fx:Play(origin, {})
		local begun, lit = now, false
		while (now - begun) * 30 < stop + 2 do now += 1 / 60 step() end
		for o in live do lit = lit or (o.ClassName == "PointLight" and o.Brightness > 0) end
		assert(lit, "a hit lights the floor")
		fx:Cancel()
		for o in live do
			assert(not (o.ClassName == "PointLight" and o.Brightness > 0), "light left on after a cancel")
			assert(not ((o.ClassName == "Beam" or o.ClassName == "Trail" or o.ClassName == "SurfaceGui") and o.Enabled), o.ClassName .. " left on after a cancel")
			assert(not (o.ClassName == "MeshPart" and o.Transparency == 0), "solid left visible after a cancel")
		end
	end
	local camera = workspace.CurrentCamera.CFrame
	fx:Play(origin, { flashes = false })
	for _ = 1, 400 do
		if not step() then break end
		now += 1 / 60
		assert(not (fx.gui and fx.gui.Enabled) and fx.grade.Contrast < 1, "no impact frame without flashes")
	end
	assert(workspace.CurrentCamera.CFrame == camera, "no shake without flashes")
	-- The kit camera starts and ends on its keys, then the player's own camera comes back, also after a cancel.
	local view = workspace.CurrentCamera
	for _, early in { false, true } do
		fx:Play(origin, { cinematic = true, flashes = false })
		step()
		local first = kit.camera[1]
		assert(view.CameraType == "CameraType.Scriptable" and view.FieldOfView == first[8], "the kit camera takes over")
		assert((view.CFrame.Position - origin * Vector3.new(first[2], first[3], first[4])).Magnitude < 1e-6, "on its first key")
		for _ = 1, if early then 60 else 900 do
			now += 1 / 60
			if not step() then break end
		end
		if early then fx:Cancel() end
		assert(view.CameraType == "Custom" and view.FieldOfView == 70 and view.CFrame == camera, "the camera is given back")
	end
	fx:Destroy()
	fx:Destroy()
	assert(count(live) == before or count(live) == before + 1, "destroy removes everything")
end

-- Geometry: the curve handles must land on the control points of the spec, and crystals must stand on their spot.
local bezier = KitPlayer.new({ name = "T", fps = 30, length = 60, seed = 3, beats = { hits = {} }, shake = {}, meshes = {}, layers = { { t = "beam", tex = "x", f = 0, life = 30, from = { 8, 1, -4 }, to = { 0, 9, -4 }, axis = { 0, 0, -4 }, c0 = { 1, 4 }, c1 = { 3, 2 }, w = { 1, 1 } } } }, { assets = { x = "id" } })
bezier:Play(CFrame.new(0, 0, 0), {})
now += 0.3
step()
local beam
for o in live do if o.ClassName == "Beam" and o.Enabled then beam = o end end
local p1 = beam.Attachment0.CFrame.Position + beam.Attachment0.CFrame.XVector * beam.CurveSize0
local p2 = beam.Attachment1.CFrame.Position - beam.Attachment1.CFrame.XVector * beam.CurveSize1
assert((p1 - Vector3.new(9, 5, -4)).Magnitude < 1e-6, "first control point")
assert((p2 - Vector3.new(3, 11, -4)).Magnitude < 1e-6, "second control point")
bezier:Destroy()
local shelf = instance("Folder")
local source = instance("MeshPart")
source.Name, source.Parent = "crystal_0", shelf
local stand = KitPlayer.new({ name = "S", fps = 30, length = 90, seed = 3, beats = { hits = {} }, shake = {}, meshes = { crystal_0 = { center = { 0, 0.5, 0 }, size = { 0.3, 1, 0.3 } } }, layers = { { t = "solid", tex = "x", mesh = { "crystal_0" }, items = { { f = 0, at = { 2, 0, -5 }, h = 6, w = 4, lean = 0 } } } } }, { assets = { x = "id" }, meshes = shelf })
stand:Play(CFrame.new(0, 10, 0), {})
now += 1
step()
local crystal
for o in live do if o.ClassName == "MeshPart" and o.Transparency == 0 then crystal = o end end
assert((crystal.CFrame.Position - Vector3.new(2, 13, -5)).Magnitude < 1e-6 and math.abs(crystal.Size.Y - 6) < 1e-6, "the crystal stands on its spot")
stand:Destroy()

-- Hit-stop: the picture stands still, creeps on at half speed, then runs again.
local hold = KitPlayer.new({ name = "H", fps = 30, length = 60, seed = 3, beats = { hits = {} }, stops = { { 10, 6, 8, 0.5 } }, shake = {}, meshes = {}, layers = { { t = "light", at = { 0, 0, 0 }, color = "ffffff", keys = { { 0, 0 }, { 60, 60 } } } } })
local zero = now
hold:Play(CFrame.new(0, 0, 0), {})
local lamp
for o in live do if o.ClassName == "PointLight" then lamp = o end end
for _, pair in { { 9, 9 }, { 12, 10 }, { 15.9, 10 }, { 20, 12 }, { 24, 14 }, { 30, 20 } } do
	now = zero + pair[1] / 30
	step()
	assert(math.abs(lamp.Brightness - pair[2] * 1.6) < 1e-6, `frame {pair[1]} shows {lamp.Brightness / 1.6}`)
end
hold:Destroy()
-- Debris leaves its spot, lands after the time gravity allows, and never sinks below the floor.
local rubble = instance("Folder")
local rock = instance("MeshPart")
rock.Name, rock.Parent = "rock_0", rubble
local throw = KitPlayer.new({ name = "D", fps = 30, length = 90, seed = 3, beats = { hits = {} }, shake = {}, meshes = { rock_0 = { center = { 0, 0, 0 }, size = { 1, 1, 1 } } }, layers = { { t = "debris", tex = "x", mesh = { "rock_0" }, waves = { { 5, 5 } }, at = { 0, 0.5, -5 }, shape = { "ring", 2 }, rise = { 1, 2 }, speed = { 20, 30 }, size = { 1, 1 }, life = { 80, 80 } } } }, { assets = { x = "id" }, meshes = rubble })
zero = now
throw:Play(CFrame.new(0, 0, 0), {})
local top, rest = 0, math.huge
for f = 1, 88 do
	now = zero + f / 30
	step()
	for o in live do
		if o.ClassName == "MeshPart" and o.Transparency == 0 then
			assert(f >= 5 and f <= 85, "a rock shows outside its life")
			local y = o.CFrame.Position.Y
			assert(y >= 0.1 - 1e-9, "a rock went below the floor")
			top = math.max(top, y)
			if f > 81 then rest = math.min(rest, y) end
		end
	end
end
assert(top > 2 and top < 9 and rest < 0.4, `rocks rise to {top} and rest at {rest}`)
throw:Destroy()

-- Lightning: nothing before the leader, a faint leader from the top, the whole channel at once on the strike, dark again after it.
local storm = KitPlayer.new({ name = "B", fps = 30, length = 60, seed = 3, beats = { hits = {} }, shake = {}, meshes = {}, layers = { { t = "bolt", tex = "x", f = 20, from = { 0, 30, 0 }, to = { 0, 0, 0 }, w = 1, leader = 8, branches = 3, strikes = { { 0, 1 }, { 4, 0.5 } } } } }, { assets = { x = "id" } })
zero = now
storm:Play(CFrame.new(0, 0, 0), {})
local seen = {}
local walked = 0
for _, f in { 5, 13, 20, 24, 45 } do
	while walked < f do
		walked += 1
		now = zero + (walked + 0.01) / 30
		step()
	end
	local on, low = 0, math.huge
	for o in live do
		if o.ClassName == "Beam" and o.Enabled then
			on += 1
			low = math.min(low, o.Attachment1.Position.Y)
		end
	end
	table.insert(seen, { on, low })
end
assert(seen[1][1] == 0 and seen[5][1] == 0, "a bolt is dark before and after")
assert(seen[2][1] > 0 and seen[2][2] > 12, `the leader starts at the top, its tip was at {seen[2][2]}`)
assert(seen[3][1] > seen[4][1] and seen[4][1] > 0 and math.abs(seen[3][2]) < 1e-6 and math.abs(seen[4][2]) < 1e-6, "the strike shows the whole channel, the second one without twigs")
storm:Destroy()
-- One stroke alone fades to a last faint frame, and its twigs must go out with it.
local once = KitPlayer.new({ name = "O", fps = 30, length = 60, seed = 3, beats = { hits = {} }, shake = {}, meshes = {}, layers = { { t = "bolt", tex = "x", f = 5, from = { 0, 30, 0 }, to = { 0, 0, 0 }, w = 1, branches = 3, strikes = { { 0, 1 } } } } }, { assets = { x = "id" } })
zero = now
once:Play(CFrame.new(0, 0, 0), {})
for f = 1, 30 do
	now = zero + (f + 0.01) / 30
	step()
end
for o in live do assert(not (o.ClassName == "Beam" and o.Enabled), "a twig stayed lit") end
once:Destroy()

-- Bodies turn into silhouettes on an impact frame only, and layers that are not free stand still in a hit-stop.
local mask = KitPlayer.new({ name = "M", fps = 30, length = 60, seed = 3, beats = { hits = {} }, stops = { { 20, 5 } }, shake = {}, meshes = {}, layers = {
	{ t = "impact", tex = "x", f = { 20 }, style = { 3 }, at = { 0, 0, 0 }, hue = "#ff0000", pale = "#ffffff" },
	{ t = "burst", tex = "x", f = 2, n = 2, life = 40, size = { { 0, 1 }, { 1, 1 } } }, { t = "burst", tex = "x", f = 2, n = 2, life = 40, size = { { 0, 1 }, { 1, 1 } }, free = true } } }, { assets = { x = "id" } })
local halted
lighting.ClockTime = 14
zero = now
mask:Play(CFrame.new(0, 0, 0), { bodies = { player }, onStop = function(s) halted = s end })
for _, pair in { { 10, false, 1 }, { 21, true, 0 }, { 30, false, 1 } } do
	now = zero + pair[1] / 30
	step()
	local masked, slow, fast, black = false, 9, 9, 0
	for o in live do
		if o.ClassName == "Highlight" then masked = masked or o.Enabled end
		if o.Name == "Blackout" and o.Transparency == 0 then
			black += 1
			local eye = workspace.CurrentCamera.CFrame
			assert(o.Size.Y < 1 or (o.CFrame.Position - eye.Position):Dot(eye.LookVector) > (Vector3.new(0, 0, 0) - eye.Position):Dot(eye.LookVector) + 40, "the black sheet stands behind the effect")
		end
		if o.ClassName == "ParticleEmitter" then slow, fast = math.min(slow, o.TimeScale or 1), math.max(if fast == 9 then 0 else fast, o.TimeScale or 1) end
	end
	assert(black == if pair[2] then 2 else 0, `frame {pair[1]}: {black} black sheets in daylight`)
	assert(masked == pair[2] and slow == pair[3] and fast == 1, `frame {pair[1]}: mask {masked}, held {slow}, free {fast}`)
end
assert(math.abs(halted - 5 / 30) < 1e-6, "the caller hears about the hit-stop")
mask:Destroy()

-- Missing uploads warn once with names and still play.
local _, any = next(KITS)
local bare, missing = KitPlayer.new(any), nil
for _, l in any.layers do missing = missing or l.tex end
bare:Play(CFrame.new(0, 0, 0), {})
assert(warned and string.find(warned, missing, 1, true), "missing uploads are named")
bare:Destroy()
print(table.concat(report, "\n"))
