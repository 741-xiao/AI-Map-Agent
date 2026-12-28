from backend.providers.amap.client import AmapClient, normalize_poi

async def nearby_places(longitude: float, latitude: float, keywords: str = "饭店", radius: int = 3000, client: AmapClient | None = None) -> list[dict]:
    client = client or AmapClient()
    payload = await client.search_around(f"{longitude:.6f},{latitude:.6f}", keywords, radius)
    return [normalize_poi(item) for item in payload.get("pois", [])]
