# Test Report

Updated 2026-12-28.

## Backend

Command: `backend/.venv/Scripts/python.exe -m pytest backend/tests -q`

Result: `3 passed in 0.90s`

Coverage includes planner extraction, evaluator ranking with unknown fields, API health, and the no-key failure path.

## Web

Command: `npm run build` in `apps/web`

Result: Vite production build succeeded. Output was written to `apps/web/dist`.

## Android

Command: `apps/android/gradlew.bat signingReport`

Result: successful. Debug SHA1 is recorded in `AMAP_SETUP.md`; release is not signed.

Command: `apps/android/gradlew.bat assembleDebug`

Result: `BUILD SUCCESSFUL`. The APK is at `apps/android/app/build/outputs/apk/debug/app-debug.apk`.

Warnings were limited to Android SDK XML version compatibility, experimental path checking, deprecated Compose Send icon, deprecated single-location API, and a native library that could not be stripped. There were no compilation errors.

## Not yet executed

Real AMap Web Service, official MCP connection, and AMap Android SDK rendering require owner-provided keys and authorization. These are intentionally not marked as passing tests.

Command: `apps/android/gradlew.bat assembleRelease`

Result: build succeeded. The output is intentionally unsigned and `apksigner verify` reports `DOES NOT VERIFY` with a missing manifest signature. This is expected until the owner creates the release keystore.

## AMap Android SDK integration

Command: `apps/android/gradlew.bat assembleDebug`

Result: succeeded after switching to the official combined `navi-3dmap-location-search` artifact. The earlier independent dependencies produced duplicate classes and were removed. The build includes AMap native libraries and the application privacy initialization compiles successfully.

Runtime AMap tile rendering and navigation require a real Android Key. That key has not been injected into this build yet.

## Release certificate

The owner supplied the `keytool` certificate fingerprints for the existing PKCS12 Keystore. The project has not received or stored the password. Final `signingReport`, signed APK verification, and the release artifact remain pending the local hidden-input build script.

## Android Key inspection

The current packaged Debug Manifest contains `com.amap.api.v2.apikey` with an empty value. No raw Android Key is present in the current APK. A one-time external injection script is prepared but was intentionally not executed in this step.

## D-drive offline isolation validation

The isolated command ran only under the D-drive root with `GRADLE_USER_HOME`, `TEMP`, and `TMP` redirected there, `--offline`, `--no-daemon`, and a clearly fake placeholder Key. Gradle returned native exit code `1` and `BUILD FAILED` while resolving the Android Gradle Plugin classpath. The failure was not reported as a successful build. No isolated APK was produced. The failure is caused by Gradle binary cache index migration, not by credentials or source compilation.

Representative artifacts such as `lint-model-31.9.2.jar`, `tracker-31.9.2.jar`, `shared-31.9.2.jar`, `databinding-compiler-common-8.9.2.jar`, and Netty jars exist in both the original local cache and the D-drive copied cache. Gradle still reported them unavailable offline, so the isolated cache is not currently sufficient for a guaranteed build.

## Vertical slice targeted verification

- Backend `pytest backend/tests -q` result `4 passed`.
- Android `gradlew.bat assembleDebug --no-daemon` result `BUILD SUCCESSFUL` after location, coordinate-system, marker selection, detail, route-polyline, and AMap MapView code changes.
- No real AMap call or device runtime test was performed in this pass. The Android Key and a test device remain required for runtime validation.

## Route selection tests

- Backend tests now cover adjacent duplicate removal, non-adjacent route revisits, first-path selection, first-busline-per-segment selection, and missing transit geometry. Result `6 passed`.
- Android `assembleDebug --no-daemon` passed after wiring selected POI route requests, explicit no-Key map state, and normalized location handling.
- Real route calls, live AMap rendering and device navigation remain unverified without the user-provided runtime Key and an attached device.

## Android coordinate unit test status

`GeoCoordinateTest` is currently **not passing** in the local Gradle test runner because the test worker reports `ClassNotFoundException: com.geoagent.ai.GeoCoordinateTest` during initialization. This is recorded as a failed test, not a successful validation. The test reference was tightened to a known Beijing GCJ-02 result with a negative check against the unconverted WGS-84 value. No further Gradle/classpath investigation was performed in this pass.

## P1 targeted tests

- Backend tests result `10 passed`.
- Coverage includes strict Function Calling rejection, MCP suggestion filtering and argument schema mapping, four route mode report labels, path/transport geometry selection, timestamp expiry and WGS-84/GCJ-02 handling.
- Android Debug compile passed after persisted Base URL, route mode, location freshness, selected-POI route request and map fallback changes.
- Real LLM Function Calling, MCP tool execution, AMap responses and device runtime remain unverified without configured service credentials and a device.

## Latest targeted verification

- Backend tests result `10 passed`.
- Backend `compileall` passed.
- Android Debug compile result `BUILD SUCCESSFUL` after backend URL settings, strict orchestration, route modes and navigation entry changes.
- Android coordinate unit test remains recorded as failed due `ClassNotFoundException` during the local test runner initialization. It was not re-run after the user-directed stop. This is not treated as validation.
- Real model, MCP, AMap service and device tests remain blocked by missing runtime configuration and hardware.

## Responses provider tests

- Full backend test suite result `14 passed`.
- Backend compileall passed.
- Responses provider tests use local mocked HTTP responses only. They do not verify the VanYo endpoint, protocol path, authentication, model availability, or real Function Calling support.

## Model-disabled mode

`DISABLE_MODELS=1` was tested through local ASGI mocks. Health reports disabled status without creating a provider, and Planner uses explicit rule fallback without calling a provider. No external request was made.

## Final targeted build

Android `assembleDebug --no-daemon` passed after the latest navigation mode, camera lifecycle, stale-route, voice input and model-disabled changes.

No real Key, external service, device, GPS, tile, navigation or voice acceptance was performed.
