# Open map stack

The default backend map provider is now `osm`. The provider keeps the existing API response contract while replacing the data path with open map adapters.

| Capability | Default adapter | Fallback / role |
| --- | --- | --- |
| Map rendering | MapLibre GL JS and MapLibre Native | AMap Android rendering remains available when an Android key is present |
| Geocoding | Nominatim | AMap in `MAP_PROVIDER=auto` |
| Nearby places | Overpass API | AMap in `MAP_PROVIDER=auto` |
| Driving route | OSRM | AMap in `MAP_PROVIDER=auto` |
| Walking, cycling, transit | Valhalla | AMap in `MAP_PROVIDER=auto` |
| Alternative routing engine | GraphHopper endpoint can be configured | Keep as an operator-selected adapter |

The public OSM services are suitable for development and low-volume tests. Nominatim requires an identifying User-Agent and rate limits public usage. Overpass and public routing demos also have capacity limits. Production deployments should run these engines from regional extracts or use a managed provider, with attribution to OpenStreetMap under ODbL.

Set `MAP_PROVIDER=amap` to keep the previous path. Set `MAP_PROVIDER=auto` to try OSM first and fall back to AMap when an OSM adapter fails.

Official references

- [OpenStreetMap copyright and ODbL](https://www.openstreetmap.org/copyright)
- [MapLibre GL JS](https://maplibre.org/projects/gl-js/)
- [OSRM](https://github.com/Project-OSRM/osrm-backend)
- [Valhalla](https://github.com/valhalla/valhalla)
- [Nominatim](https://github.com/osm-search/Nominatim)
- [Overpass API](https://github.com/drolbr/Overpass-API)
- [GraphHopper](https://github.com/graphhopper/graphhopper)
