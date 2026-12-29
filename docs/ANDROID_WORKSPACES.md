# Android workspaces

The APK now exposes a small workspace shell so map navigation, agent chat, route progress, and configuration have clear entry points.

| Workspace | Runtime behavior | Main implementation |
| --- | --- | --- |
| 地图 | MapLibre Native with OpenFreeMap style, OSM-backed routes, live location | `MainActivity.kt`, `MapLibreNavigationController.kt` |
| 聊天 | LibreChat-compatible Endpoint settings, agent presets, multi-turn context | `/api/v1/chat`, `ui/components/WorkspaceTabBar.kt` |
| 路线 | Selected POI route planning and MapLibre progress start | `/api/v1/route` |
| 设置 | Backend URL, provider, protocol, model, custom Base URL, Responses URL, system prompt | `MainActivity.kt` |
| ABYSS-Ω | World Monitor global intelligence dashboard hosted inside a WebView | `WorldMonitorScreen.kt`, `AbyssSplash.kt` |

The project catalog is available from `GET /api/v1/integrations`. Large native applications such as Organic Maps and CoMaps remain separately buildable references. Their C++/Qt application stacks are not APK libraries and are not copied into the product binary.
