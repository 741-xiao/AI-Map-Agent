from __future__ import annotations

INTEGRATION_CATALOG = [
    {"id": "maplibre-native", "category": "map", "status": "active", "runtime": "android", "repo": "https://github.com/maplibre/maplibre-native"},
    {"id": "maplibre-navigation-android", "category": "navigation", "status": "active", "runtime": "android", "repo": "https://github.com/maplibre/maplibre-navigation-android"},
    {"id": "openfreemap", "category": "tiles", "status": "active", "runtime": "service", "repo": "https://github.com/hyperknot/openfreemap"},
    {"id": "valhalla", "category": "routing", "status": "active", "runtime": "service", "repo": "https://github.com/valhalla/valhalla"},
    {"id": "osrm", "category": "routing", "status": "active", "runtime": "service", "repo": "https://github.com/Project-OSRM/osrm-backend"},
    {"id": "overpass", "category": "places", "status": "active", "runtime": "service", "repo": "https://github.com/drolbr/Overpass-API"},
    {"id": "pelias", "category": "geocoding", "status": "reference", "runtime": "service", "repo": "https://github.com/pelias/api"},
    {"id": "or-tools", "category": "optimization", "status": "reference", "runtime": "backend", "repo": "https://github.com/google/or-tools"},
    {"id": "openai-agents-python", "category": "agents", "status": "adapter", "runtime": "backend", "repo": "https://github.com/openai/openai-agents-python"},
    {"id": "modelcontextprotocol-python-sdk", "category": "mcp", "status": "adapter", "runtime": "backend", "repo": "https://github.com/modelcontextprotocol/python-sdk"},
    {"id": "compose-samples-jetchat", "category": "ui", "status": "pattern", "runtime": "android", "repo": "https://github.com/android/compose-samples/tree/main/Jetchat"},
    {"id": "organicmaps", "category": "offline-map", "status": "reference", "runtime": "separate-app", "repo": "https://github.com/organicmaps/organicmaps"},
    {"id": "comaps", "category": "offline-map", "status": "reference", "runtime": "separate-app", "repo": "https://github.com/comaps/comaps"},
]
