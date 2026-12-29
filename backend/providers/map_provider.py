from __future__ import annotations

from typing import Any

from backend.core.config import settings
from backend.providers.amap.client import AmapClient
from backend.providers.osm.client import OpenStreetMapClient, OsmError


class MapProvider:
    """Stable map interface with an OpenStreetMap-first implementation and AMap fallback."""

    def __init__(self):
        self.osm = OpenStreetMapClient()
        self.amap = AmapClient()

    def _use_osm(self) -> bool:
        return settings.map_provider in {"osm", "auto"}

    def _fallback(self) -> bool:
        return settings.map_provider in {"amap", "auto"}

    async def _call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        if self._use_osm():
            try:
                implementation = getattr(self.osm, method)
                return await implementation(*args, **kwargs)
            except AttributeError as exc:
                if not self._fallback():
                    raise OsmError(f"OSM provider does not implement {method}") from exc
            except OsmError:
                if not self._fallback():
                    raise
        return await getattr(self.amap, method)(*args, **kwargs)

    async def geocode(self, address: str, city: str | None = None): return await self._call("geocode", address, city)
    async def reverse_geocode(self, location: str, extensions: str = "all"): return await self._call("reverse_geocode", location, extensions)
    async def search_around(self, location: str, keywords: str = "restaurant", radius: int = 3000, **kwargs: Any): return await self._call("search_around", location, keywords, radius, **kwargs)
    async def place_detail(self, place_id: str): return await self._call("place_detail", place_id)
    async def walking_route(self, origin: str, destination: str): return await self._call("walking_route", origin, destination)
    async def driving_route(self, origin: str, destination: str, strategy: int = 0): return await self._call("driving_route", origin, destination, strategy)
    async def bicycling_route(self, origin: str, destination: str): return await self._call("bicycling_route", origin, destination)
    async def transit_route(self, origin: str, destination: str, city: str, cityd: str | None = None): return await self._call("transit_route", origin, destination, city, cityd)
    async def weather(self, city: str, extensions: str = "base"): return await self._call("weather", city, extensions)
    async def traffic(self, rectangle: str, extensions: str = "all"): return await self._call("traffic", rectangle, extensions)
    async def coordinate_convert(self, locations: str, coordsys: str): return await self._call("coordinate_convert", locations, coordsys)
