local Trace = require("../skills/roblox-debug/scripts/Trace")
local t = 0
local clock = function() return t end
local trace = Trace.new(3, clock)

-- The ring keeps the newest entries in order and counts what it overwrote.
assert(trace.record("load", "start") == 1)
t = 1
assert(trace.record("save", "start", "slot 1") == 2)
t = 2
assert(trace.record("load", "done") == 3)
t = 3
assert(trace.record("save", "done") == 4)
local all = trace.entries()
assert(#all == 3 and all[1].seq == 2 and all[2].seq == 3 and all[3].seq == 4)
assert(all[1].op == "save" and all[1].stage == "start" and all[1].at == 1 and all[1].detail == "slot 1")
assert(all[2].detail == nil)
assert(trace.dropped() == 1)

-- Filtering by operation, and returned entries are copies.
local loads = trace.entries("load")
assert(#loads == 1 and loads[1].seq == 3 and loads[1].stage == "done")
assert(#trace.entries("missing") == 0)
all[1].op = "changed"
assert(trace.entries()[1].op == "save")

-- Details are cut to 200 characters, by bytes only when the text is not valid UTF-8.
trace.record("load", "detail", string.rep("é", 250))
assert(trace.entries()[3].detail == string.rep("é", 200))
trace.record("load", "raw", string.rep("\255", 300))
assert(#trace.entries()[3].detail == 200)
assert(trace.dropped() == 3)

-- Clearing empties the ring and the drop count; sequence numbers keep counting.
trace.clear()
assert(#trace.entries() == 0 and trace.dropped() == 0)
for i = 1, 5 do
    assert(trace.record("burst", "step") == 6 + i)
end
local burst = trace.entries("burst")
assert(#burst == 3 and burst[1].seq == 9 and burst[3].seq == 11 and trace.dropped() == 2)

-- Invalid configuration, arguments and clocks fail loudly.
assert(not pcall(Trace.new, 0, clock))
assert(not pcall(Trace.new, 1.5, clock))
assert(not pcall(Trace.new, math.huge, clock))
assert(not pcall(Trace.new, 0 / 0, clock))
assert(not pcall(Trace.new, "3", clock))
assert(not pcall(Trace.new, 2, nil))
assert(not pcall(trace.record, "", "step"))
assert(not pcall(trace.record, "load", nil))
assert(not pcall(trace.record, "load", "step", 5))
assert(not pcall(trace.entries, 5))
t = 2
assert(not pcall(trace.record, "load", "late"))
local broken = Trace.new(2, function() return 0 / 0 end)
assert(not pcall(broken.record, "load", "step"))
assert(#broken.entries() == 0)
