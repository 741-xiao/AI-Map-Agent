# API Documentation

Base URL: `http://localhost:8000`

## Health

`GET /health` returns service status and whether AMap Web/MCP and the selected LLM provider are configured.

## Agent execution

`POST /api/v1/agent/execute`

```json
{
  "query": "帮我查找附近3公里以内的饭店，优先推荐价格便宜、评价较好、距离较近的饭店，并规划前往路线。",
  "latitude": 39.9042,
  "longitude": 116.4074,
  "radius_meters": 3000
}
```

The response includes `ready`, `summary`, `markers`, `route`, `warnings`, and `trace`. Rating, price, distance, and duration remain `null` or explicitly unknown when the upstream response omits them.

## Route

`POST /api/v1/route` accepts `origin`, `destination`, and `mode` (`walking`, `driving`, `bicycling`, `transit`). Transit also accepts `city` and `cityd`.

## AMap proxy endpoints

- `GET /api/v1/amap/geocode`
- `GET /api/v1/amap/regeocode`
- `GET /api/v1/amap/places/around`
- `GET /api/v1/amap/places/detail`
- `GET /api/v1/amap/weather`

## MCP

`GET /api/v1/mcp/status` performs an official AMap MCP Streamable HTTP tool discovery request when a key is configured.
- `GET /api/v1/amap/traffic`
- `GET /api/v1/amap/coordinate/convert`

## Android backend address

Android uses a persisted SharedPreferences value for the backend Base URL. The build default is `http://10.0.2.2:8000`, which works for an Android emulator reaching the host machine. A physical device requires a reachable LAN or deployed URL configured from the in-app backend settings dialog or through `AI_MAP_API_BASE_URL` at build time.

The Debug Android variant permits cleartext HTTP for local development. The Release variant keeps Android's default cleartext restriction. The isolated Debug build script accepts `-ApiBaseUrl <url>` so the client address can be selected explicitly without editing source.

`POST /api/v1/config` accepts the trusted client's AMap and LLM settings and applies them to the current backend process. The Android Settings screen sends these values after the user saves them. Use this endpoint only on a trusted backend network because it accepts provider credentials by design.
