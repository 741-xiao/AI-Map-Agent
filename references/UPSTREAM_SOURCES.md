# Upstream sources

The repositories are downloaded locally under `references/upstream/` for review. They are ignored by the product Git index and are not compiled or bundled. Each entry records the shallow clone commit used for the current integration.

| Source | Repository | Commit | License / use |
| --- | --- | --- | --- |
| travel_agent | [Tripya/travel_agent](https://github.com/Tripya/travel_agent) | `cd77c548c2dd137e7694282d951a7984c4fe96b6` | Reference for typed travel workflow and fallback planning |
| DroidAgent | [york1996/DroidAgent](https://github.com/york1996/DroidAgent) | `a5d732ad387f4e4eef9c476f8696e5b41dc85f9e` | Reference for Android agent loop, tools, MCP, and memory |
| amap-mcp-server | [sugarforever/amap-mcp-server](https://github.com/sugarforever/amap-mcp-server) | `98733c8889e9554c6ad4c923d7fa68918d8088e5` | MCP server reference. Retain upstream license in the clone |
| map-mcp | [dkedar7/map-mcp](https://github.com/dkedar7/map-mcp) | `c6c24f7218e841ac5bc8f5d53d5bd6abd8b4c0c9` | Live MapLibre map command reference |
| MapLibre Navigation | [maplibre/maplibre-navigation-android](https://github.com/maplibre/maplibre-navigation-android) | `c6cd3c4edef63b6f1ad58c933747069be499ec8c` | MIT navigation SDK reference and optional dependency |
| AMap Agent Skills | [AMap-Web/amap-map-agent-skills](https://github.com/AMap-Web/amap-map-agent-skills) | `cd14d34ff00340db8958623555b6da2ff070fdb2` | MIT map-specific agent skill reference |
| OSRM | [Project-OSRM/osrm-backend](https://github.com/Project-OSRM/osrm-backend) | refreshed with `scripts/fetch-upstream.ps1` | BSD routing engine for OSM road data |
| Valhalla | [valhalla/valhalla](https://github.com/valhalla/valhalla) | refreshed with `scripts/fetch-upstream.ps1` | MIT multi-modal OSM routing engine |
| Nominatim | [osm-search/Nominatim](https://github.com/osm-search/Nominatim) | refreshed with `scripts/fetch-upstream.ps1` | OSM geocoding and reverse geocoding |
| Overpass API | [drolbr/Overpass-API](https://github.com/drolbr/Overpass-API) | refreshed with `scripts/fetch-upstream.ps1` | OSM feature and amenity queries |
| GraphHopper | [graphhopper/graphhopper](https://github.com/graphhopper/graphhopper) | refreshed with `scripts/fetch-upstream.ps1` | Apache-2.0 OSM routing engine reference |
| MapLibre Native | [maplibre/maplibre-native](https://github.com/maplibre/maplibre-native) | shallow clone under `references/upstream/maplibre_native` | Android map renderer already consumed through Maven |
| MapLibre Compose | [maplibre/maplibre-compose](https://github.com/maplibre/maplibre-compose) | shallow clone under `references/upstream/maplibre_compose` | Compose patterns reviewed, native MapView remains the stable APK path |
| Organic Maps | [organicmaps/organicmaps](https://github.com/organicmaps/organicmaps) | shallow reference clone | Separate offline-map application, not bundled into this APK |
| CoMaps | [comaps/comaps](https://github.com/comaps/comaps) | shallow reference clone | Separate offline-map application, not bundled into this APK |
| OpenFreeMap | [hyperknot/openfreemap](https://github.com/hyperknot/openfreemap) | shallow reference clone | Bright vector style is used by Android and Web MapLibre |
| Pelias | [pelias/api](https://github.com/pelias/api) | shallow reference clone | Geocoding service reference for a future self-hosted deployment |
| OR-Tools | [google/or-tools](https://github.com/google/or-tools) | shallow reference clone | Optimization reference, kept out of the APK binary |
| OpenAI Agents | [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | shallow reference clone | Agent preset and tool boundary reference for the FastAPI adapter |
| MCP Python SDK | [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) | shallow reference clone | MCP boundary reference, existing map MCP stays optional |
| Jetchat | [android/compose-samples/tree/main/Jetchat](https://github.com/android/compose-samples/tree/main/Jetchat) | shallow reference clone | Compose conversation and navigation patterns |
| World Monitor | [koala73/worldmonitor](https://github.com/koala73/worldmonitor) | shallow reference clone | AGPL-3.0 global intelligence dashboard. APK uses the official hosted dashboard in the ABYSS-Ω workspace |

Refresh the local clones with `scripts/fetch-upstream.ps1`. Review license and source changes before copying code into a product module.

