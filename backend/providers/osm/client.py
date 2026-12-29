from __future__ import annotations

import json
import math
import re
from typing import Any

import httpx

from backend.core.config import settings
from backend.core.http_pool import HttpClientPool


class OsmError(RuntimeError):
    pass


def _escape_overpass(value: str) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff .-]", "", value)[:80]


def _decode_polyline(encoded: str, precision: int = 6) -> list[tuple[float, float]]:
    factor = 10**precision
    index = latitude = longitude = 0
    points: list[tuple[float, float]] = []
    while index < len(encoded):
        values: list[int] = []
        for _ in range(2):
            result = shift = 0
            while index < len(encoded):
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            values.append(delta)
        latitude += values[0]
        longitude += values[1]
        points.append((longitude / factor, latitude / factor))
    return points


def _line(points: list[tuple[float, float]]) -> str:
    return ";".join(f"{lon:.6f},{lat:.6f}" for lon, lat in points)


def _distance_meters(a_lon: float, a_lat: float, b_lon: float, b_lat: float) -> int:
    radius = 6_371_000
    lat1, lat2 = math.radians(a_lat), math.radians(b_lat)
    dlat = lat2 - lat1
    dlon = math.radians(b_lon - a_lon)
    haversine = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return round(radius * 2 * math.atan2(math.sqrt(haversine), math.sqrt(1 - haversine)))


def normalize_osm_poi(element: dict[str, Any], origin: tuple[float, float] | None = None) -> dict[str, Any]:
    tags = element.get("tags") or {}
    center = element.get("center") or {}
    longitude = element.get("lon", center.get("lon"))
    latitude = element.get("lat", center.get("lat"))
    try:
        longitude, latitude = float(longitude), float(latitude)
    except (TypeError, ValueError):
        longitude = latitude = None
    address = tags.get("addr:full") or " ".join(
        part for part in (tags.get("addr:street"), tags.get("addr:housenumber"), tags.get("addr:city")) if part
    ) or None
    distance = None
    if origin and longitude is not None and latitude is not None:
        distance = _distance_meters(origin[0], origin[1], longitude, latitude)
    return {
        "id": f"{element.get('type', 'node')}/{element.get('id')}" if element.get("id") is not None else str(tags.get("name") or "osm-unknown"),
        "name": str(tags.get("name") or tags.get("amenity") or "OSM place"),
        "category": str(tags.get("amenity") or tags.get("shop") or tags.get("tourism") or "POI"),
        "address": address,
        "longitude": longitude,
        "latitude": latitude,
        "distance_meters": distance,
        "rating": None,
        "price": None,
        "rating_known": False,
        "price_known": False,
        "raw": element,
    }


def normalize_nominatim_poi(item: dict[str, Any], origin: tuple[float, float] | None = None) -> dict[str, Any]:
    tags = {"name": item.get("name") or item.get("display_name", "").split(",", 1)[0], "amenity": item.get("type") or item.get("category") or "place"}
    element = {"id": item.get("place_id"), "lon": item.get("lon"), "lat": item.get("lat"), "tags": tags}
    result = normalize_osm_poi(element, origin)
    result["address"] = item.get("display_name") or result["address"]
    result["raw"] = item
    return result


class OpenStreetMapClient:
    def __init__(self, timeout: float | None = None):
        self.timeout = timeout or settings.osm_timeout_seconds

    def _headers(self) -> dict[str, str]:
        return {"User-Agent": settings.osm_user_agent, "Accept": "application/json"}

    async def _get(self, base_url: str, path: str, params: dict[str, Any]) -> Any:
        try:
            client = HttpClientPool.get(base_url, self.timeout)
            response = await client.get(path, params=params, headers=self._headers())
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OsmError(f"OSM provider request failed: {type(exc).__name__}") from exc

    async def _post_overpass(self, query: str) -> dict[str, Any]:
        try:
            client = HttpClientPool.get(settings.osm_overpass_url, self.timeout)
            response = await client.post("", data={"data": query}, headers={**self._headers(), "Content-Type": "application/x-www-form-urlencoded"})
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OsmError(f"Overpass request failed: {type(exc).__name__}") from exc

    async def geocode(self, address: str, city: str | None = None) -> Any:
        query = f"{address}, {city}" if city else address
        return await self._get(settings.osm_nominatim_url, "/search", {"q": query, "format": "jsonv2", "limit": 10, "addressdetails": 1})

    async def reverse_geocode(self, location: str, extensions: str = "all") -> Any:
        longitude, latitude = location.split(",", 1)
        return await self._get(settings.osm_nominatim_url, "/reverse", {"lon": longitude, "lat": latitude, "format": "jsonv2", "zoom": 18, "addressdetails": 1})

    async def place_detail(self, place_id: str) -> Any:
        prefix = "N"
        if "/" in place_id:
            kind, value = place_id.split("/", 1)
            prefix = {"node": "N", "way": "W", "relation": "R"}.get(kind.lower(), "N")
            place_id = value
        return await self._get(settings.osm_nominatim_url, "/lookup", {"osm_ids": f"{prefix}{place_id}", "format": "jsonv2", "addressdetails": 1})

    async def search_around(self, location: str, keywords: str = "restaurant", radius: int = 3000, **_: Any) -> dict[str, Any]:
        longitude, latitude = map(float, location.split(",", 1))
        keyword = _escape_overpass(keywords)
        amenity = "restaurant|cafe|fast_food|pub|bar|food_court" if keyword in {"restaurant", "餐厅", "美食", "饭店"} else "restaurant|cafe|fast_food|pub|bar|food_court"
        query = f"""[out:json][timeout:20];(nwr[amenity~\"^{amenity}$\"](around:{min(radius, 50000)},{latitude},{longitude});nwr[name~\"{keyword}\",i](around:{min(radius, 50000)},{latitude},{longitude}););out center tags;"""
        try:
            payload = await self._post_overpass(query)
            pois = [normalize_osm_poi(item, (longitude, latitude)) for item in payload.get("elements", []) if isinstance(item, dict)]
        except OsmError:
            # Public Overpass nodes can reject cloud egress. Nominatim provides a
            # bounded low-volume fallback for interactive searches.
            delta_lat = min(radius, 50000) / 111_000
            delta_lon = min(radius, 50000) / max(111_000 * math.cos(math.radians(latitude)), 1)
            payload = await self._get(settings.osm_nominatim_url, "/search", {
                "q": keyword or "restaurant",
                "format": "jsonv2",
                "limit": 25,
                "addressdetails": 1,
                "viewbox": f"{longitude - delta_lon},{latitude + delta_lat},{longitude + delta_lon},{latitude - delta_lat}",
                "bounded": 1,
            })
            pois = [normalize_nominatim_poi(item, (longitude, latitude)) for item in payload if isinstance(item, dict)]
        return {"status": "1", "info": "OK", "pois": sorted(pois, key=lambda item: item.get("distance_meters") or 10**9)}

    async def _osrm_route(self, mode: str, origin: str, destination: str) -> dict[str, Any]:
        profile = {"driving": "driving", "walking": "foot", "bicycling": "bike"}.get(mode, "driving")
        path = f"/route/v1/{profile}/{origin};{destination}"
        payload = await self._get(settings.osm_osrm_url, path, {"overview": "full", "geometries": "geojson", "steps": "true"})
        route = (payload.get("routes") or [{}])[0]
        coordinates = [tuple(point) for point in (route.get("geometry") or {}).get("coordinates", [])]
        return {"route": {"paths": [{"distance": route.get("distance"), "duration": route.get("duration"), "steps": [{"polyline": _line(coordinates)}]}]}}

    async def _valhalla_route(self, mode: str, origin: str, destination: str) -> dict[str, Any]:
        origin_lon, origin_lat = map(float, origin.split(",", 1))
        destination_lon, destination_lat = map(float, destination.split(",", 1))
        costing = {"driving": "auto", "walking": "pedestrian", "bicycling": "bicycle", "transit": "multimodal"}.get(mode, "auto")
        request = {"locations": [{"lat": origin_lat, "lon": origin_lon}, {"lat": destination_lat, "lon": destination_lon}], "costing": costing, "units": "kilometers", "shape_format": "polyline6"}
        payload = await self._post_json(settings.osm_valhalla_url, "/route", request)
        trip = payload.get("trip") or {}
        shape = ((trip.get("legs") or [{}])[0]).get("shape", "")
        points = _decode_polyline(shape, 6) if shape else []
        summary = trip.get("summary") or {}
        return {"route": {"paths": [{"distance": float(summary.get("length", 0)) * 1000, "duration": summary.get("time", 0), "steps": [{"polyline": _line(points)}]}]}}

    async def _post_json(self, base_url: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            client = HttpClientPool.get(base_url, self.timeout)
            response = await client.post(path, json=payload, headers={**self._headers(), "Content-Type": "application/json"})
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OsmError(f"Routing provider request failed: {type(exc).__name__}") from exc

    async def driving_route(self, origin: str, destination: str, strategy: int = 0) -> dict[str, Any]:
        return await self._osrm_route("driving", origin, destination)

    async def walking_route(self, origin: str, destination: str) -> dict[str, Any]:
        return await self._valhalla_route("walking", origin, destination)

    async def bicycling_route(self, origin: str, destination: str) -> dict[str, Any]:
        return await self._valhalla_route("bicycling", origin, destination)

    async def transit_route(self, origin: str, destination: str, city: str, cityd: str | None = None) -> dict[str, Any]:
        return await self._valhalla_route("transit", origin, destination)

    async def coordinate_convert(self, locations: str, coordsys: str) -> dict[str, Any]:
        # OSM uses WGS-84. Keep the contract and return unchanged coordinates.
        return {"status": "1", "locations": locations}
