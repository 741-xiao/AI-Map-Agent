from pydantic import BaseModel, Field
from backend.providers.amap.client import AmapClient

class LocationQuery(BaseModel):
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)

async def reverse_geocode(query: LocationQuery, client: AmapClient | None = None):
    client = client or AmapClient()
    return await client.reverse_geocode(f"{query.longitude:.6f},{query.latitude:.6f}")
