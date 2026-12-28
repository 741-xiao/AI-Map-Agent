# Development Plan

## Phase 1 completed

- Initialized Kotlin + Jetpack Compose Android app with applicationId `com.geoagent.ai`.
- Added Gradle Wrapper, SDK configuration, Compose map interaction surface, location permission flow, Agent request client, marker rendering, and navigation handoff.
- Captured a real debug signing report.
- Initialized React + TypeScript + Vite web client.
- Initialized FastAPI backend and a testable Planner → Executor → Evaluator → Reporter loop.
- Implemented documented AMap Web Service methods and official AMap MCP Streamable HTTP client.
- Added provider adapters for OpenAI, DeepSeek, Claude, Gemini, Qwen, Ollama, and custom OpenAI-compatible endpoints.

## Phase 2 next

- Add an AMap Android SDK dependency after the Android Key and SDK authorization are available. The current Compose surface is interactive and does not claim to be the AMap renderer.
- Add real release signing after the owner creates the password-protected keystore.
- Configure `AMAP_WEB_KEY` and run the first real nearby-restaurant scenario on an authorized device.
- Add contract tests with recorded, clearly marked provider fixtures and an integration test run against the real AMap service when a key is available.

## Phase 3

- Persist history and favorites in a database chosen for deployment needs.
- Add voice input/output, multi-destination optimization, along-route search, H3/OR-Tools modules, and an external MCP server after the core loop is accepted.
