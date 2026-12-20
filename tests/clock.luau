local start = require("../skills/roblox-game-dev/scripts/ActionClock")
local cues = {}
for i, at in ipairs({0, 1, 1, 2, 3}) do
    table.insert(cues, {name = tostring(i), at = at})
end
local a = start(10, cues)
local b = start(10, cues)
cues[1].at = 20
assert(a.advance(10)[1].name == "1")
assert(#a.advance(10) == 0)
local batch = a.advance(12)
assert(#batch == 3 and batch[1].name == "2" and batch[3].name == "4")
assert(not pcall(a.advance, 11))
assert(not pcall(a.advance, 0 / 0))
assert(not pcall(start, 10, cues))
assert(not pcall(start, math.huge, {}))
assert(not a.finished())
a.cancel()
assert(a.finished() and #a.advance(15) == 0)
assert(#b.advance(15) == 5 and b.finished())
assert(start(0, {}).finished())

-- Fractional cues are due exactly at their scheduled timestamp, even after a long session.
for _, origin in ipairs({0, 10, 100, 1e6}) do
    local clock = start(origin, {{name = "a", at = 0.1}, {name = "b", at = 0.1}})
    assert(#clock.advance(origin + 0.099) == 0)
    assert(#clock.advance(origin + 0.1) == 2, "missed fractional deadline")
    assert(#clock.advance(origin + 0.1) == 0)
end
