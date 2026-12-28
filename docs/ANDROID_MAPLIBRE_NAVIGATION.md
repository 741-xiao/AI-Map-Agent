# Android MapLibre navigation

Android now has two map paths. A configured AMap key keeps the existing AMap map and navigation screen. Without an AMap Android key, the app uses MapLibre Native with the public demo style and draws the normalized route geometry.

The MapLibre path owns a `MapLibreNavigationController`. It converts the backend route points into a polyline-encoded `DirectionsRoute`, starts `AndroidMapLibreNavigation`, receives `ProgressChangeListener` updates, enables off-route detection, and stops the session with the Compose lifecycle. The controller reports distance remaining, duration remaining, fraction traveled, and startup errors through its state.

The route backend remains AMap Web/MCP. MapLibre consumes the route contract and handles rendering, location tracking, snapping, progress, and off-route detection. This keeps provider credentials out of the navigation engine.

The complete local checks are:

```powershell
cd apps/android
.\gradlew.bat test assembleDebug assembleRelease --no-daemon -PaiMapBuildDir=C:/AIMapAgentBuild
```

