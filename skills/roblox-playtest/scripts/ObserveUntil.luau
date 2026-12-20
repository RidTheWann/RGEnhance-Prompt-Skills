--!strict
-- Test utility. The caller supplies a monotonic clock and a bounded scheduler step.
export type Options = {
    now: () -> number,
    read: () -> (boolean, string),
    step: (number) -> (),
    cancelled: (() -> boolean)?,
    timeout: number,
    maxSamples: number,
}

export type Observation = {
    status: "matched" | "timeout" | "limit" | "cancelled",
    samples: number,
    elapsed: number,
    last: string?,
}

local function observe(options: Options): Observation
    local timeout, limit = options.timeout, options.maxSamples
    assert(timeout >= 0 and timeout < math.huge, "Expected a finite nonnegative timeout")
    assert(limit >= 1 and limit < math.huge and limit % 1 == 0, "Expected a positive sample limit")

    local start = options.now()
    local deadline = start + timeout
    assert(start > -math.huge and deadline < math.huge, "Invalid clock or deadline")
    local current, samples = start, 0
    local last: string? = nil

    local function update()
        local value = options.now()
        assert(value >= current and value < math.huge, "Expected a monotonic finite clock")
        current = value
    end

    local function finish(status: "matched" | "timeout" | "limit" | "cancelled"): Observation
        return {status = status, samples = samples, elapsed = current - start, last = last}
    end

    local cancelled = options.cancelled
    while true do
        if cancelled and cancelled() then return finish("cancelled") end
        if current > deadline then return finish("timeout") end
        local matched, detail = options.read()
        assert(type(matched) == "boolean" and type(detail) == "string", "Invalid observation")
        samples += 1
        last = detail
        update()
        if cancelled and cancelled() then return finish("cancelled") end
        if matched and current <= deadline then return finish("matched") end
        if current >= deadline then return finish("timeout") end
        if samples >= limit then return finish("limit") end
        options.step(deadline - current)
        update()
    end
end

return observe
