# AMap agent skills used by this project

The official AMap skills repository provides map-focused guidance for geocoding, routing, POI search, and Google Maps migration. This project keeps the same separation of concerns in its planner prompt and provider modules.

The agent must use verified fields from the AMap response. It must describe missing ratings, prices, addresses, and route geometry as unknown. It must not fabricate a route, a travel time, or a booking action.

For a new map tool, add its schema to MCP discovery first, then add a typed adapter or an explicit rule to `backend/agents/executor/executor.py`. Do not add an undocumented provider fallback.

The source repository is recorded in `references/UPSTREAM_SOURCES.md` and is fetched by `scripts/fetch-upstream.ps1`.
