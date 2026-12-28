from backend.providers.amap.client import AmapClient

async def traffic_status(rectangle: str, client: AmapClient | None = None):
    return await (client or AmapClient()).traffic(rectangle)
