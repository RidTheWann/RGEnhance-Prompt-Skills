--!strict
-- Monotonic action timeline. Each advance consumes all newly crossed cues exactly once.
export type Cue = { name: string, at: number }
export type Clock = {
    advance: (number) -> {Cue},
    cancel: () -> (),
    finished: () -> boolean,
}

local function validTime(value: number): boolean
    return value >= 0 and value < math.huge
end

local function start(startTime: number, cues: {Cue}): Clock
    assert(validTime(startTime), "Invalid start time")
    local events: {Cue} = {}
    local previous = 0
    for i, cue in ipairs(cues) do
        assert(type(cue.name) == "string" and #cue.name > 0, "Missing cue name")
        assert(validTime(cue.at) and cue.at >= previous, "Invalid cue order or timestamp")
        events[i] = {name = cue.name, at = cue.at}
        previous = cue.at
    end
    local cursor = 1
    local last = startTime
    local function advance(now: number): {Cue}
        assert(validTime(now) and now >= last, "Time must advance monotonically")
        last = now
        local due: {Cue} = {}
        while cursor <= #events and startTime + events[cursor].at <= now do
            table.insert(due, events[cursor])
            cursor += 1
        end
        return due
    end
    return {
        advance = advance,
        cancel = function()
            cursor = #events + 1
        end,
        finished = function()
            return cursor > #events
        end,
    }
end

return start
