# AI Map Agent architecture

## Goal

Keep one deployable backend and two thin clients while making provider choice, map rendering, agent tools, and memory replaceable at explicit seams. The current product loop remains available without model credentials by using the rule planner and deterministic report.

## Runtime modules

```text
Android DroidAgent / Web UI
        |
        v
FastAPI HTTP interface
        |
        v
Task orchestrator
  planner -> tool registry -> executor -> evaluator -> reporter
                  |                 |
                  |                 +--> AMap Web adapter
                  +--------------------> AMap MCP adapter
        |
        +--> long-term memory adapter (SQLite by default, in-memory for tests)
        +--> LLM adapter (OpenAI-compatible, Responses, Anthropic, Gemini)
```

The task orchestrator owns ordering, timeout policy, and trace output. Provider modules only translate requests and responses. MapLibre is the client rendering and turn-by-turn navigation seam. AMap remains the default geocoding, POI, and route provider.

## Interfaces and invariants

- `Plan` is the only planner output consumed by execution. Its radius is between 100 m and 50 km, and route modes are an explicit four-value set.
- `normalize_poi` returns stable fields and keeps upstream data in `raw`. Unknown rating and price values remain unknown.
- `route_summary` preserves the first upstream route and removes only adjacent duplicate geometry points. A route with no geometry is valid and reports `upstream_did_not_return_geometry`.
- MCP tool schemas are validated before a call. A missing required field fails locally and cannot reach a remote server.
- Runtime configuration never returns secret values. It accepts user-supplied settings only for the current process.
- Memory writes use a caller-provided `user_id`, parameterized SQLite statements, and a bounded query length.

## Performance plan

1. Reuse HTTP connections through the shared client pool in the API lifespan.
2. Cache MCP tool discovery per client instance and avoid repeated schema inspection.
3. Parse and rank POIs in one pass, with bounded result size.
4. Keep map rendering in the GPU-backed MapLibre client and only send normalized markers and route geometry.
5. Run the benchmark script before and after changes. A 100x claim is accepted only when the same workload and environment show that ratio.

## Security review

- Pydantic validates all public request models on the server. The UI validation is convenience only.
- CORS defaults to an explicit local allowlist. Production deployments should set `CORS_ORIGINS` to exact origins.
- API keys are read from environment or process memory and are never included in health or config responses.
- HTTP error bodies are converted into stable error messages without upstream payload leakage.
- SQLite uses placeholders for every user-controlled value.

## Upstream integration decisions

The upstream repositories listed in `references/UPSTREAM_SOURCES.md` are research inputs and remain outside production builds. We adopted their useful seams instead of copying their full applications.

- `Tripya/travel_agent` informed typed workflow state and planner fallback behavior.
- `york1996/DroidAgent` informed the Android tool registry, MCP discovery, and long-term memory seam.
- `sugarforever/amap-mcp-server` informed the AMap tool vocabulary and transport configuration.
- `dkedar7/map-mcp` informed the live-map command seam for viewport, rendered features, and navigation actions.
- `maplibre/maplibre-navigation-android` is used as the optional Android navigation dependency and reference for custom route backends.
- `AMap-Web/amap-map-agent-skills` informed the map-specific prompt and migration guidance kept in `docs/AMAP_AGENT_SKILLS.md`.

