from backend.providers.amap.client import AmapClient

async def current_weather(city: str, client: AmapClient | None = None):
    return await (client or AmapClient()).weather(city)
