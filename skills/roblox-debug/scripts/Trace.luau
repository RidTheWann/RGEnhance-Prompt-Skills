--!strict
-- Debug utility. A bounded ring of stage records that one or more operations share.
-- Supply a monotonic clock in seconds, such as os.clock.
export type Entry = { seq: number, op: string, stage: string, at: number, detail: string? }
export type Trace = {
    record: (op: string, stage: string, detail: string?) -> number,
    entries: (op: string?) -> {Entry},
    dropped: () -> number,
    clear: () -> (),
}

local DETAIL_LIMIT = 200

-- Keep whole characters when the detail is valid UTF-8, otherwise cut by bytes.
local function shorten(detail: string): string
    if utf8.len(detail) then
        local cut = utf8.offset(detail, DETAIL_LIMIT + 1)
        return if cut then string.sub(detail, 1, cut - 1) else detail
    end
    return string.sub(detail, 1, DETAIL_LIMIT)
end

local function copy(entry: Entry): Entry
    return {seq = entry.seq, op = entry.op, stage = entry.stage, at = entry.at, detail = entry.detail}
end

local function new(capacity: number, now: () -> number): Trace
    assert(type(capacity) == "number" and capacity >= 1 and capacity < math.huge and capacity % 1 == 0,
        "Expected a positive integer capacity")
    assert(type(now) == "function", "Expected a clock function")
    local ring: {Entry} = {}
    local nextSlot, count, sequence, lost, last = 1, 0, 0, 0, -math.huge

    local function record(op: string, stage: string, detail: string?): number
        assert(type(op) == "string" and #op > 0, "Expected an operation name")
        assert(type(stage) == "string" and #stage > 0, "Expected a stage name")
        assert(detail == nil or type(detail) == "string", "Expected a text detail")
        local at = now()
        assert(type(at) == "number" and at > -math.huge and at < math.huge and at >= last,
            "Expected a monotonic finite clock")
        last = at
        sequence += 1
        ring[nextSlot] = {seq = sequence, op = op, stage = stage, at = at, detail = if detail then shorten(detail) else nil}
        nextSlot = nextSlot % capacity + 1
        if count < capacity then
            count += 1
        else
            lost += 1
        end
        return sequence
    end

    local function entries(op: string?): {Entry}
        assert(op == nil or type(op) == "string", "Expected an operation name")
        local list: {Entry} = {}
        local first = if count < capacity then 1 else nextSlot
        for i = 0, count - 1 do
            local entry = ring[(first - 1 + i) % capacity + 1]
            if op == nil or entry.op == op then
                table.insert(list, copy(entry))
            end
        end
        return list
    end

    local function clear()
        table.clear(ring)
        nextSlot, count, lost = 1, 0, 0
    end

    return {
        record = record,
        entries = entries,
        dropped = function(): number
            return lost
        end,
        clear = clear,
    }
end

return {new = new}
