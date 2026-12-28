from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
import httpx
from backend.core.config import settings
from backend.core.http_pool import HttpClientPool

class AmapError(RuntimeError):
    pass

@dataclass
class AmapClient:
    api_key: str | None = None
    base_url: str = "https://restapi.amap.com"
    timeout: float = settings.amap_timeout_seconds
    http_client: httpx.AsyncClient | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.api_key is None:
            self.api_key = settings.amap_web_key

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise AmapError("AMAP_WEB_KEY 未配置，无法调用高德 Web 服务")
        query = {key: value for key, value in params.items() if value is not None}
        query["key"] = self.api_key
        try:
            client = self.http_client or HttpClientPool.get(self.base_url, self.timeout)
            response = await client.get(path, params=query)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AmapError(f"高德服务请求失败: {type(exc).__name__}") from exc
        if str(payload.get("status")) != "1":
            info = payload.get("info") or payload.get("infocode") or "unknown"
            raise AmapError(f"高德服务返回错误: {info}")
        return payload

    async def geocode(self, address: str, city: str | None = None) -> dict[str, Any]:
        return await self._get("/v3/geocode/geo", {"address": address, "city": city})

    async def reverse_geocode(self, location: str, extensions: str = "all") -> dict[str, Any]:
        return await self._get("/v3/geocode/regeo", {"location": location, "extensions": extensions})

    async def search_around(self, location: str, keywords: str = "饭店", radius: int = 3000, types: str | None = None, page_size: int = 25) -> dict[str, Any]:
        return await self._get("/v3/place/around", {"location": location, "keywords": keywords, "radius": radius, "types": types, "offset": min(page_size, 25), "page": 1, "extensions": "all"})

    async def search_text(self, keywords: str, city: str | None = None, types: str | None = None, page_size: int = 25) -> dict[str, Any]:
        return await self._get("/v3/place/text", {"keywords": keywords, "city": city, "types": types, "offset": min(page_size, 25), "page": 1, "extensions": "all"})

    async def place_detail(self, place_id: str) -> dict[str, Any]:
        return await self._get("/v3/place/detail", {"id": place_id, "extensions": "all"})

    async def walking_route(self, origin: str, destination: str) -> dict[str, Any]:
        return await self._get("/v3/direction/walking", {"origin": origin, "destination": destination})

    async def driving_route(self, origin: str, destination: str, strategy: int = 0) -> dict[str, Any]:
        return await self._get("/v3/direction/driving", {"origin": origin, "destination": destination, "strategy": strategy, "extensions": "all"})

    async def bicycling_route(self, origin: str, destination: str) -> dict[str, Any]:
        return await self._get("/v4/direction/bicycling", {"origin": origin, "destination": destination})

    async def transit_route(self, origin: str, destination: str, city: str, cityd: str | None = None) -> dict[str, Any]:
        return await self._get("/v3/direction/transit/integrated", {"origin": origin, "destination": destination, "city": city, "cityd": cityd or city, "strategy": 0, "nightflag": 0})

    async def weather(self, city: str, extensions: str = "base") -> dict[str, Any]:
        return await self._get("/v3/weather/weatherInfo", {"city": city, "extensions": extensions})

    async def traffic(self, rectangle: str, extensions: str = "all") -> dict[str, Any]:
        return await self._get("/v3/traffic/status/rectangle", {"rectangle": rectangle, "extensions": extensions})

    async def coordinate_convert(self, locations: str, coordsys: str) -> dict[str, Any]:
        return await self._get("/v3/assistant/coordinate/convert", {"locations": locations, "coordsys": coordsys})

def parse_location(value: Any) -> tuple[float | None, float | None]:
    if not isinstance(value, str) or "," not in value:
        return None, None
    try:
        longitude, latitude = value.split(",", 1)
        return float(longitude), float(latitude)
    except ValueError:
        return None, None

def normalize_poi(poi: dict[str, Any]) -> dict[str, Any]:
    lon, lat = parse_location(poi.get("location"))
    business = poi.get("business") or {}
    address = poi.get("address")
    if isinstance(address, list):
        address = ", ".join(str(item) for item in address if item not in (None, "")) or None
    elif address is not None and not isinstance(address, str):
        address = str(address)
    rating = business.get("rating")
    price = business.get("cost")
    try: rating = float(rating) if rating not in (None, "") else None
    except (TypeError, ValueError): rating = None
    try: price = float(price) if price not in (None, "") else None
    except (TypeError, ValueError): price = None
    distance = poi.get("distance")
    try: distance = int(float(distance)) if distance not in (None, "") else None
    except (TypeError, ValueError): distance = None
    return {
        "id": str(poi.get("id") or poi.get("name") or "unknown"),
        "name": str(poi.get("name") or "未命名地点"),
        "category": str(poi.get("type") or "POI"),
        "address": address,
        "longitude": lon,
        "latitude": lat,
        "distance_meters": distance,
        "rating": rating,
        "price": price,
        "rating_known": rating is not None,
        "price_known": price is not None,
        "raw": poi,
    }
