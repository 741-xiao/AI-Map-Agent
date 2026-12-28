# Performance notes

The refactor targets the expensive parts of the request path rather than making an unmeasured multiplier claim.

- AMap HTTP connections are reused by `backend.core.http_pool.HttpClientPool`.
- Route parsing is a pure bounded pass over the first upstream route.
- MCP tool discovery is cached per client instance.
- Web map rendering uses MapLibre and only receives normalized markers and route geometry.

Run the same benchmark before and after a change. Network latency and provider quotas are excluded from the parser benchmark.

On the current Windows development machine, `python scripts/benchmark_route_parser.py` processed a 250-point route 1,000 times in 0.415 seconds, or about 2,409 parses per second. This is a baseline for future comparisons, not a claim about end-to-end network latency.
