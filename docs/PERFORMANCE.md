# Performance notes

The refactor targets the expensive parts of the request path rather than making an unmeasured multiplier claim.

- AMap HTTP connections are reused by `backend.core.http_pool.HttpClientPool`.
- Route parsing is a pure bounded pass over the first upstream route.
- MCP tool discovery is cached per client instance.
- Web map rendering uses MapLibre and only receives normalized markers and route geometry.

Run the same benchmark before and after a change. Network latency and provider quotas are excluded from the parser benchmark.

The latest run on the current Windows development machine processed a 250-point route 1,000 times in 0.751 seconds, or about 1,332 parses per second. This is a local parser baseline. It varies with background load and says nothing about end-to-end network latency.
