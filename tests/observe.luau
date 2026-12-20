local observe = require("../skills/roblox-playtest/scripts/ObserveUntil")
local current, target, increment, stopped = 0, 2, 1, false
local options = {
    timeout = 2,
    maxSamples = 5,
    now = function() return current end,
    read = function() return current >= target, tostring(current) end,
    cancelled = function() return stopped end,
    step = function(remaining)
        assert(remaining > 0)
        current += increment
    end,
}
local result = observe(options)
assert(result.status == "matched" and result.samples == 3 and result.elapsed == 2)
assert(result.last == "2")
assert(observe(options).samples == 1)
current, target = 0, 3
result = observe(options)
assert(result.status == "timeout" and result.last == "2" and result.samples == 3)
current, increment = 0, 3
result = observe(options)
assert(result.status == "timeout" and result.last == "0" and result.samples == 1)
current, increment = 0, 0
result = observe(options)
assert(result.status == "limit" and result.samples == 5)
stopped = true
result = observe(options)
assert(result.status == "cancelled" and result.samples == 0 and result.last == nil)
stopped, increment = false, -1
assert(not pcall(observe, options))
options.timeout = 0
current = 2
assert(observe(options).status == "timeout")
current = 3
assert(observe(options).status == "matched")
options.timeout = 1
options.read = function() current += 2 return true, "late" end
assert(observe(options).status == "timeout")
options.read = function() error("read failure") end
assert(not pcall(observe, options))
options.read = function() return true, "ready" end
options.maxSamples = 0
assert(not pcall(observe, options))
options.maxSamples = 5
options.timeout = math.huge
assert(not pcall(observe, options))
options.timeout = 0 / 0
assert(not pcall(observe, options))

-- Deadline observations must also work across skipped updates in the actual action module.
local start = require("../skills/roblox-game-dev/scripts/ActionClock")
local clock = start(10, {{name = "a", at = 0.1}, {name = "b", at = 0.2}})
local stamp, count = 10, 0
local run = observe({
    timeout = 0.4,
    maxSamples = 2,
    now = function() return stamp end,
    read = function() return count == 2, tostring(count) end,
    step = function(remaining)
        stamp += remaining
        count += #clock.advance(stamp)
    end,
})
assert(run.status == "matched" and run.last == "2")
assert(#clock.advance(stamp) == 0)
