from backend.providers.amap.client import AmapClient

async def plan_route(mode: str, origin: str, destination: str, client: AmapClient | None = None, city: str | None = None, cityd: str | None = None):
    client = client or AmapClient()
    if mode == "walking": return await client.walking_route(origin, destination)
    if mode == "bicycling": return await client.bicycling_route(origin, destination)
    if mode == "transit": return await client.transit_route(origin, destination, city or "", cityd)
    return await client.driving_route(origin, destination)
