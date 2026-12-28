# Security

- Store `AMAP_WEB_KEY`, `AMAP_MCP_KEY`, and LLM keys only in `.env` or a deployment secret manager.
- Never put complete keys in logs, Android resources, browser bundles, or Git.
- Location requests require explicit client permission. The backend validates coordinate ranges.
- Pydantic models validate request lengths, coordinates, radius, and route modes.
- HTTP clients use timeouts and provider errors are mapped to safe messages without key material.
- External POI fields and review text are treated as untrusted data. No provider field is synthesized when absent.
- Navigation is delegated to the device after user confirmation. It does not depend on a permanently connected LLM.
- Release keystores and properties are ignored by Git. The release script prompts for passwords and does not commit them.
- Production deployment still needs authentication, rate limiting, audit logging, encrypted secret storage, and a privacy retention policy before exposing the API publicly.

## Android Key handling

`AMAP_ANDROID_KEY` is accepted only as a process environment value during a build. `scripts/build-amap-debug-once.ps1` can read a one-line Key from a restricted path outside the shared project, uses `--no-daemon`, and restores or clears the environment value in `finally`. The current APK was built with an empty Manifest value and contains no Android Key.

AMap Android requires the Key in packaged application metadata. Any future APK built with a real Key will contain that Key and should be distributed with the provider's intended restrictions. The workflow prevents source-control and log exposure, but it cannot provide secrecy against APK inspection.
