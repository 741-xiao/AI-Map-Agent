# Progress

Updated 2026-12-28.

## Completed and verified

- Android project files created under `apps/android`.
- `apps/android/gradlew.bat signingReport` completed successfully.
- Debug applicationId: `com.geoagent.ai`.
- Debug SHA1: `8A:72:9E:A3:63:30:47:C8:CB:71:99:F0:DA:52:9B:7D:12:CD:CD:94`.
- Release signing: absent. Gradle reported `Config: null, Store: null, Alias: null`.
- `apps/android/gradlew.bat assembleDebug` completed successfully.
- Debug APK: `apps/android/app/build/outputs/apk/debug/app-debug.apk`.
- Web `npm run build` completed successfully with Vite.
- Backend `pytest backend/tests -q` passed with `3 passed`.
- Backend imports and FastAPI health endpoint were validated.

## Blockers

- `AMAP_WEB_KEY` and `AMAP_MCP_KEY` are not present in the local environment, so the real provider call and MCP connection test remain blocked. The API returns an explicit configuration error and never fabricates POI data.
- A password-protected release keystore has not been created. Run `scripts/create-release-keystore.ps1` locally with owner-selected passwords.
- AMap Android SDK authorization and key are not yet configured, so the Android UI currently uses an interactive Compose map surface and backend marker/routing contract. It does not claim to render AMap tiles.

## Actual commands

```text
apps/android/gradlew.bat signingReport
apps/android/gradlew.bat assembleDebug
apps/web/npm install
apps/web/npm run build
backend/.venv/Scripts/python.exe -m pytest backend/tests -q
```
- `apps/android/gradlew.bat assembleRelease` completed successfully and produced `apps/android/app/build/outputs/apk/release/app-release-unsigned.apk`. `apksigner verify` correctly reports it is unsigned because no release keystore exists.
- 已发现并复用正式签名原件 `D:\GeoAgent-Release-Signing\geoagent-release.jks`，未重新生成。
- 已接入官方 AMap Android 导航合包，解决了独立 location/search/navi 依赖的重复类冲突。
- 已添加应用级隐私合规初始化、Android Key Manifest 占位符、APSService、AmapRouteActivity，以及配置 Key 后的真实 AMap MapView 分支。
- 当前等待本机隐藏密码脚本输出发布证书指纹，发布签名构建需通过 `scripts/build-signed-release.ps1` 输入密码。

## Release signing update

- Existing release Keystore verified and reused. No new signing material was generated.
- Alias `geoagent`.
- Release SHA1 `04:3F:7E:AC:C5:25:0C:B9:10:85:FE:2A:6F:CE:95:6A:B5:9C:8D:B4`.
- Release SHA256 `44:45:0A:CD:50:EB:35:41:51:2D:5C:DB:C8:67:AF:FB:3D:4D:05:9C:64:FC:B4:2D:A0:0A:F5:E6:AA:6D:36:57`.
- A signed Release build still requires the owner to run `scripts/build-signed-release.ps1` and enter the Keystore and key passwords in hidden prompts.

## Android Key injection readiness

- Current Debug APK inspection found `android:value=""` for `com.amap.api.v2.apikey`, so the existing APK contains no GeoAgentAndroid Key.
- `build-amap-debug-once.ps1` is prepared for a restricted external Key file or process-only environment value.
- The script uses Gradle `--no-daemon` and clears the temporary environment value in `finally`.
- No Key was read, logged, committed, or used for a real provider call in this step.

## D-drive isolated offline build

- Isolated root: `D:\GeoAgent-Release-Signing\isolated-build-no-credentials-20261228-144220`.
- ACL inherited from the restricted signing directory. It grants full control only to the owner, `SYSTEM`, and `BUILTIN\Administrators`.
- Source copy contains only `apps/android` source, Gradle Wrapper and project build files. Source build outputs, `.gradle`, `.env`, local properties, keystore files, environments and caches were excluded.
- `GRADLE_USER_HOME`, `TEMP`, and `TMP` were assigned to subdirectories under the isolated root. The Gradle wrapper distribution and dependency cache were copied into that Gradle User Home.
- Offline command `gradlew.bat --no-daemon --offline assembleDebug --stacktrace` returned native exit code `1` with `BUILD FAILED` during classpath configuration. Missing-cache errors remained even though representative JAR files existed in the isolated cache, indicating the binary cache index migration is incomplete.
- No isolated APK was produced. No real Android Key, signing password, or private key was read or injected.
- The pre-existing shared-project Debug APK was verified with `apksigner` and its certificate SHA1 matches `8A:72:9E:A3:63:30:47:C8:CB:71:99:F0:DA:52:9B:7D:12:CD:CD:94`.

## Product vertical slice update

- Android `MainActivity` now treats null, denied, stale (>120s), and failed system locations as invalid, instead of reporting success. When the AMap Android SDK Key is present, it uses `AMapLocationClient` and treats the result as GCJ-02. System fallback is marked WGS-84 and the backend request carries `coordinate_system=wgs84` for server-side conversion before AMap search/routing.
- Android AI requests now replace the current marker set, preserve selected marker state, render returned route polylines, request place detail on demand, and expose a route/navigation action with an explicit Key/runtime status.
- Android real `MapView` branch now receives marker click callbacks and route polylines. The no-Key branch only renders returned coordinates and does not claim real map tiles.
- Backend route polyline extraction now removes only adjacent duplicate points and preserves non-adjacent revisits, including loop/retrace geometry.
- Targeted backend tests passed with `4 passed`.
- Android source build passed with `assembleDebug` after the vertical-slice changes.

## Current validation boundary

The Android build was compile-tested. Real AMap tiles, AMap location, live POI search, detail, route, and navigation remain unverified because the Android/Web Keys are not configured in the project and no Android device is attached. No fake provider response is reported as a real service result.

## Route selection closure update

- Selecting a result now calls `POST /api/v1/route` with the selected POI and current normalized coordinate. The Android UI reports route success or failure and shows distance, duration, and whether continuous geometry was returned. It labels this as route planning, not live navigation.
- The Android no-Key map surface now explicitly disables geographic interaction and no longer fabricates coordinates, center positions, or index-based marker placement. Result cards remain selectable.
- System WGS-84 fallback coordinates are converted once before being stored and sent as GCJ-02. AMap SDK location results are treated as GCJ-02 without a second conversion.
- Transit/path geometry selection now uses the first returned alternative and first busline per segment, preserves order, removes only adjacent duplicate points, and reports missing geometry instead of connecting unrelated alternatives.

## P1 orchestration and device configuration update

- Android backend URL is now persisted in SharedPreferences and configurable from the settings dialog. The emulator default `http://10.0.2.2:8000` is explicitly documented as emulator-only. A build-time `AI_MAP_API_BASE_URL` environment value can set a different default without writing it to source.
- Android route mode selection now sends `driving`, `walking`, `bicycling`, or `transit` to the real route endpoint. Location timestamps are sent and rejected when expired on both client and backend.
- Planner now uses strict LLM Function Calling validation when a provider is configured. Unknown function names, text-only JSON, wrong types, invalid radius, invalid mode and invalid booleans fall back to rule planning with an explicit trace.
- Executor now discovers AMap MCP tools, validates the discovered schema, calls a compatible nearby-search tool when available, parses only POI/places payloads, and falls back to direct AMap Web Service with an explicit trace on MCP errors or incompatible output.
- Reporter now calls the configured LLM only after verified POIs and route data are available. Without a configured model it marks the response as a rule-ranking fallback and does not claim a model analysis.

## P1 completion status

- Real model Function Calling path is wired into Planner with strict function name, object argument, type, radius, route-mode and boolean validation. Text-only JSON is rejected. No configured model produces an explicit rule-fallback trace and summary marker.
- Official AMap MCP tool discovery and schema-driven nearby search execution are wired into Executor. MCP errors, incompatible tool schemas and suggestion-only payloads fall back to direct AMap Web Service with explicit traces. No MCP result is treated as a POI list unless a `pois` or `places` collection is present.
- Reporter now uses a configured LLM only after verified POI and route facts are available. Unconfigured or failed LLM reporting is marked as rule fallback and does not claim model analysis.
- Android now persists a configurable backend URL. Emulator default `10.0.2.2` is labeled as emulator-only, and a real device can use the settings dialog or `AI_MAP_API_BASE_URL` build default.
- Android route mode selector supports driving, walking, bicycling and transit requests. The route action is separate from the optional live navigation component.

## VanYo / OpenAI Responses preparation

- Added explicit `LLM_PROTOCOL=responses` support through `OpenAIResponsesProvider`.
- Responses requests require an explicit `LLM_RESPONSES_URL`, explicit model field, and API Key. The registry does not use the default `gpt-4o-mini` as an explicit Responses model and does not fall back to the default OpenAI endpoint.
- Responses message text and `function_call` output are normalized into the existing `LlmResponse` and strict Planner tool validation path.
- Chat Completions providers remain unchanged for existing configurations.
- Local mock tests cover text output, function calls, HTTP errors, missing endpoint/model, and default-model rejection. No VanYo endpoint was contacted.

## Model-disabled local mode

- Added `DISABLE_MODELS` process/config switch. When enabled, health, Planner and Reporter short-circuit before provider creation or model calls.
- Updated the protected handoff script with `-DisableModels`. In this mode it prompts only AMap keys and never prompts model keys, regardless of model settings elsewhere.
- Full backend tests result `16 passed`. Tests cover provider non-creation, local Responses mocks, strict tool validation and existing AMap/route behavior.

## Final product increment

- Added explicit model-disabled startup mode and local validation. When `DISABLE_MODELS=1`, model providers are not created and the handoff script prompts only AMap keys.
- Added Android voice input entry using the device speech recognition activity.
- Added persisted backend URL settings and explicit emulator-only default messaging.
- Added mode-correct navigation component entry for driving, walking and bicycling. Transit shows an explicit unsupported-live-navigation message instead of silently switching to driving.
- MapView camera focus now preserves user gestures and only recenters on first valid location or explicit re-location. Lifecycle events drive MapView pause/resume/destroy.
- Selection, mode changes and new searches clear stale route state.
