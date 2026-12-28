# Architecture

## Runtime topology

- `apps/android` is a Kotlin + Jetpack Compose client. It requests location permission, displays an interactive map surface, sends Agent requests, renders returned markers and route summaries, and hands confirmed navigation to the device system.
- `apps/web` is a React + TypeScript + Vite client. Browser geolocation is explicit, and search results are rendered as synchronized cards and map markers.
- `backend/api` exposes the FastAPI HTTP contract.
- `backend/agents` contains one execution loop. Planner extracts intent and constraints, Executor calls providers, Evaluator validates and ranks returned data, and Reporter produces a typed result.
- `backend/providers/amap` is the single Web Service integration. It uses documented REST endpoints and keeps the key server-side.
- `backend/mcp` implements the official AMap Streamable HTTP MCP handshake, tool discovery, and tool calls.
- `backend/providers/llm` provides protocol-specific adapters for OpenAI-compatible APIs, Anthropic, and Gemini. The Agent loop does not require an LLM for deterministic map-tool execution.

## Data flow

1. A client obtains an authorized location.
2. `POST /api/v1/agent/execute` parses the request into a plan.
3. The executor invokes AMap POI search and route APIs.
4. The evaluator preserves unknown provider fields as unknown and ranks only returned data.
5. The reporter returns `markers`, `route`, `warnings`, `trace`, and a natural-language summary.
6. The client updates its map and allows the user to select a marker before navigation.

## Security boundaries

API keys stay in backend environment variables. Android and browser clients never receive the Web Service key. Location is sent only after explicit client permission. Navigation is device-controlled and does not require a continuously connected model.
