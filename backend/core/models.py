from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field

class Coordinates(BaseModel):
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)

class AgentRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    radius_meters: int = Field(default=3000, ge=100, le=50000)
    city: str | None = Field(default=None, max_length=100)
    coordinate_system: Literal["gcj02", "wgs84"] = "gcj02"
    location_timestamp_ms: int | None = Field(default=None, ge=0)
    user_id: str | None = Field(default=None, min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")

class RouteRequest(BaseModel):
    origin: Coordinates
    destination: Coordinates
    mode: str = Field(default="driving", pattern="^(walking|driving|bicycling|transit)$")
    city: str | None = Field(default=None, max_length=100)
    cityd: str | None = Field(default=None, max_length=100)
    coordinate_system: Literal["gcj02", "wgs84"] = "gcj02"
    location_timestamp_ms: int | None = Field(default=None, ge=0)

class ChatTurn(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=20000)


class ChatEndpoint(BaseModel):
    """A per-request LibreChat-compatible custom endpoint."""
    name: str = Field(default="custom", max_length=80)
    provider: str = Field(default="openai", max_length=50)
    protocol: Literal["chat_completions", "responses", "response"] = "chat_completions"
    model: str = Field(min_length=1, max_length=200)
    api_key: str | None = None
    base_url: str | None = Field(default=None, max_length=500)
    responses_url: str | None = Field(default=None, max_length=500)


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    user_id: str | None = Field(default=None, min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")
    messages: list[ChatTurn] = Field(default_factory=list, max_length=40)
    conversation_id: str | None = Field(default=None, max_length=128)
    agent: str = Field(default="general", max_length=80)
    system_prompt: str | None = Field(default=None, max_length=12000)
    endpoint: ChatEndpoint | None = None
    tools: list[str] = Field(default_factory=list, max_length=20)


class ChatResult(BaseModel):
    ready: bool = True
    message: str
    provider: str = "rule"
    model: str | None = None
    conversation_id: str | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class RuntimeConfigRequest(BaseModel):
    """Per-user provider settings sent by the trusted Android client."""
    amap_web_key: str | None = None
    amap_mcp_key: str | None = None
    llm_provider: str | None = Field(default=None, max_length=50)
    llm_protocol: str | None = Field(default=None, max_length=50)
    llm_model: str | None = Field(default=None, max_length=200)
    llm_api_key: str | None = None
    llm_base_url: str | None = Field(default=None, max_length=500)
    llm_responses_url: str | None = Field(default=None, max_length=500)
    map_provider: str | None = Field(default=None, pattern=r"^(osm|amap|auto)$")

class PlaceCard(BaseModel):
    id: str
    name: str
    category: str = "POI"
    address: str | None = None
    longitude: float | None = None
    latitude: float | None = None
    distance_meters: int | None = None
    rating: float | None = None
    price: float | None = None
    rating_known: bool = False
    price_known: bool = False
    raw: dict[str, Any] = Field(default_factory=dict)

class RouteSummary(BaseModel):
    mode: str
    distance_meters: int | None = None
    duration_seconds: int | None = None
    polyline: list[Coordinates] = Field(default_factory=list)
    geometry_available: bool = False
    geometry_status: str = "upstream_did_not_return_geometry"
    raw: dict[str, Any] = Field(default_factory=dict)

class AgentResult(BaseModel):
    ready: bool = True
    summary: str
    markers: list[PlaceCard] = Field(default_factory=list)
    route: RouteSummary | None = None
    warnings: list[str] = Field(default_factory=list)
    trace: list[str] = Field(default_factory=list)
