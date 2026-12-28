-- Runs Krakatau.luau against a small stand-in for the Roblox API. Checks timing, bounds and clean-up, not looks.
-- The runner defines SOURCE (the module) and ENUMS (enum items copied from the official reference).
local now, step, live = 0, nil, {}
local v3 = {}
v3.__index = function(a, k)
	if k == "Magnitude" then return math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) end
	if k == "Unit" then local m = a.Magnitude return Vector3.new(a.X / m, a.Y / m, a.Z / m) end
	return v3[k]
end
v3.__add = function(a, b) return Vector3.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
v3.__sub = function(a, b) return Vector3.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
v3.__mul = function(a, b) if type(a) == "number" then a, b = b, a end return Vector3.new(a.X * b, a.Y * b, a.Z * b) end
v3.__div = function(a, b) return a * (1 / b) end
function v3.Cross(a, b) return Vector3.new(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end
Vector3 = { new = function(x, y, z)
	x, y, z = x or 0, y or 0, z or 0
	assert(x == x and y == y and z == z and math.abs(x + y + z) < 1e5, "bad vector")
	return setmetatable({ X = x, Y = y, Z = z }, v3)
end }
Vector3.xAxis, Vector3.yAxis = Vector3.new(1, 0, 0), Vector3.new(0, 1, 0)
Vector2 = { new = function(x, y) return { X = x, Y = y } end }
-- Translation only. `turned` counts rotations so the test can see that tiles tilt and come home.
local cf = {}
cf.__index = cf
local function cframe(p, turned) return setmetatable({ Position = p, turned = turned or 0 }, cf) end
cf.__index = function(a, k) if k == "Rotation" then return cframe(Vector3.new(), a.turned) end return cf[k] end
cf.__mul = function(a, b) return cframe(a.Position + b.Position, a.turned + b.turned) end
function cf.VectorToWorldSpace(_, v) return v end
function cf.Lerp(a, b, t) return cframe(a.Position + (b.Position - a.Position) * t, a.turned + (b.turned - a.turned) * t) end
CFrame = { new = function(x, y, z) return cframe(if type(x) == "table" then x else Vector3.new(x, y, z)) end,
	Angles = function(x, y, z) return cframe(Vector3.new(), math.abs(x) + math.abs(y) + math.abs(z)) end, fromAxisAngle = function(_, a) return cframe(Vector3.new(), math.abs(a)) end }
Color3 = { new = function(r, g, b) return { r or 0, g or 0, b or 0 } end, fromRGB = function(r, g, b) return { r / 255, g / 255, b / 255 } end }
local function timed(points)
	assert(points[1].Time == 0 and points[#points].Time == 1, "a sequence must span 0 to 1")
	for i = 2, #points do assert(points[i].Time >= points[i - 1].Time, "keypoints out of order") end
	assert(#points <= 20, "too many keypoints")
	return { Keypoints = points }
end
NumberSequenceKeypoint = { new = function(t, v) return { Time = t, Value = v } end }
ColorSequenceKeypoint = { new = function(t, v) return { Time = t, Value = v } end }
NumberSequence = { new = timed }
ColorSequence = { new = function(a, b) return if a[1] and type(a[1]) == "table" then timed(a) else { Keypoints = { a, b or a } } end }
NumberRange = { new = function(a, b) assert((b or a) >= a, "reversed range") return { Min = a, Max = b or a } end }
Random = { new = function(seed) local s = seed
	local function n() s = (s * 16807) % 2147483647 return s / 2147483647 end
	return { NextNumber = function(_, a, b) return a + (b - a) * n() end, NextInteger = function(_, a, b) return a + math.floor(n() * (b - a + 1)) end } end }
Enum = setmetatable({}, { __index = function(_, group)
	assert(ENUMS[group], "unknown enum " .. group)
	return setmetatable({}, { __index = function(_, item) assert(ENUMS[group][item], `unknown item {group}.{item}`) return group .. "." .. item end })
end })
local EMITTER = {}
for name in string.gmatch(EMITTER_PROPS, "%w+") do EMITTER[name] = true end
local emitted = {}
Instance = { new = function(class)
	local data, methods = { ClassName = class, children = {} }, {}
	local object
	function methods.Destroy() data.gone = true live[object] = nil for _, c in data.children do c:Destroy() end end
	function methods.Emit(_, n)
		assert(not data.gone, "emit after destroy")
		assert(n >= 1 and n == math.floor(n), "emit count")
		table.insert(emitted, { name = data.Name, count = n, frame = now * 30 })
	end
	object = setmetatable({}, { __index = function(_, k) return if methods[k] then methods[k] else data[k] end, __newindex = function(_, k, v)
		assert(not data.gone, "write after destroy: " .. k)
		if class == "ParticleEmitter" and k ~= "Name" and k ~= "Parent" then assert(EMITTER[k], "unknown ParticleEmitter property " .. k) end
		if k == "Parent" and v and v.children then table.insert(v.children, object) end
		data[k] = v
	end })
	live[object] = true
	return object
end }
workspace = { children = {} }
game = { GetService = function() return { RenderStepped = { Connect = function(_, fn) step = fn return { Disconnect = function() step = nil end } end } } end }
local real = os
os = { clock = function() return now end }
local module = SOURCE()

local function count(t) local n = 0 for _ in t do n += 1 end return n end
local function run(dt, options)
	now, emitted = 100, {}
	local start, beats, peak, moved = now, {}, 0, 0
	options.onHit = function(b) table.insert(beats, { b, (now - start) * 30 }) end
	local handle = module.play(CFrame.new(0, 5, 0), options)
	assert(step, "no update connected")
	local homes, light = {}, nil
	for o in live do
		if o.ClassName == "PointLight" then light = o end
		if o.ClassName == "Part" and not o.Name then homes[o] = o.CFrame end
	end
	while step and now - start < 10 do
		now += dt
		local fn = step
		fn()
		if step then
			local f = (now - start) * 30
			if f > 20.5 and f < 23.9 then assert(light.Brightness == 0, "light must be off in the dark beat") end
			peak = math.max(peak, light.Brightness)
			for o, home in homes do
				moved = math.max(moved, (o.CFrame.Position - home.Position).Magnitude)
				if f > 88.5 then assert((o.CFrame.Position - home.Position).Magnitude < 1e-6 and math.abs(o.CFrame.turned - home.turned) < 1e-6, "tile did not come home") end
			end
		end
	end
	return handle, beats, peak, moved, now - start
end

local summary = {}
for _, fps in { 144, 60, 30, 7 } do
	local handle, beats, peak, moved, seconds = run(1 / fps, {})
	assert(#emitted == 13, `expected 13 emissions, got {#emitted} at {fps} fps`)
	assert(#beats == 2 and beats[1][1] == 1 and beats[2][1] == 2, "beats once and in order")
	assert(beats[1][2] >= 24 and beats[1][2] < 24 + 30 / fps + 0.01, "hit is at most one update late")
	assert(count(live) == 0 and step == nil, "everything is cleaned up")
	handle:Cancel()
	table.insert(summary, string.format("%3d fps: hit at frame %.1f, light peak %.1f, tiles moved up to %.1f studs, finished in %.2f s, 0 instances left", fps, beats[1][2], peak, moved, seconds))
end
local total = 0
run(1 / 60, { quality = 1 }) for _, e in emitted do total += e.count end
local low = 0
run(1 / 60, { quality = 0.25 }) for _, e in emitted do low += e.count end
assert(low < total * 0.35, "quality reduces particles")
-- Imported tiles arrive in metres. They must be fitted to the crater, and the originals must stay untouched.
local source, made = {}, {}
for i = 1, 12 do
	local at = Vector3.new(math.cos(i), 0, math.sin(i)) * (0.25 * i)
	table.insert(source, { Position = at, Size = Vector3.new(1, 0.3, 1), CFrame = CFrame.new(at), IsA = function() return true end, Clone = function()
		local part = Instance.new("MeshPart") table.insert(made, part) return part
	end })
end
now = 0
local tiled = module.play(CFrame.new(0, 5, 0), { tiles = { GetChildren = function() return source end } })
local reach = 0
for _, part in made do
	local p = part.CFrame.Position
	reach = math.max(reach, Vector3.new(p.X, 0, p.Z).Magnitude)
	assert(math.abs(part.Size.X - 9 * 0.94 / 3) < 1e-6, "tile size follows the fit")
end
assert(#made == 12 and math.abs(reach - 9 * 0.94) < 1e-6, "tiles fill the crater")
assert(source[12].Size.X == 1 and math.abs(source[12].Position.Magnitude - 3) < 1e-9, "originals untouched")
tiled:Cancel()
assert(count(live) == 0, "cloned tiles are destroyed")
-- Cancel half way, then twice, then from inside the hit callback.
now = 0
local h = module.play(CFrame.new(0, 0, 0))
now = 1 step() h:Cancel() h:Cancel()
assert(step == nil and count(live) == 0, "cancel cleans up")
local inner
now = 0
inner = module.play(CFrame.new(0, 0, 0), { onHit = function() inner:Cancel() end })
now = 2 step()
assert(step == nil and count(live) == 0, "cancel from a callback")
table.insert(summary, `particles: {total} at full quality, {low} at quality 0.25`)
return table.concat(summary, "\n")
