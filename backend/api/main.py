from __future__ import annotations
import json
import time
import uuid
from functools import lru_cache
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from backend.core.config import settings
from backend.core.models import AgentRequest, AgentResult, ChatEndpoint, ChatRequest, ChatResult, ChatTurn, Coordinates, RouteRequest, RouteSummary, RuntimeConfigRequest
from backend.providers.amap.client import AmapError
from backend.providers.map_provider import MapProvider
from backend.providers.osm.client import OsmError
from backend.mcp.client import AmapMcpClient, McpError
from backend.agents.planner.planner import create_plan_with_llm
from backend.agents.executor.executor import execute_plan
from backend.agents.evaluator.evaluator import rank_places, validate_places
from backend.agents.reporter.reporter import build_report, enrich_report_with_llm
from backend.providers.llm.registry import get_llm_provider
from backend.providers.llm.base import ChatMessage
from backend.providers.llm.providers import OpenAICompatibleProvider, OpenAIResponsesProvider
from backend.core.route_parser import summarize_route
from backend.memory.store import SQLiteMemoryStore
from backend.core.http_pool import HttpClientPool
from backend.integrations.catalog import INTEGRATION_CATALOG

@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    memory_store.cache_clear()
    await HttpClientPool.close_all()

app = FastAPI(title=settings.app_name, version="0.1.0", description="AI Map Agent API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list or ["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def amap_client() -> MapProvider: return MapProvider()

route_summary = summarize_route

@lru_cache(maxsize=1)
def memory_store() -> SQLiteMemoryStore:
    return SQLiteMemoryStore(settings.memory_db_path)

@app.get("/health")
async def health() -> dict:
    llm_status = {"provider": "disabled", "configured": False, "disabled": True} if settings.disable_models else await get_llm_provider().health()
    return {"status": "ok", "service": settings.app_name, "map_provider": settings.map_provider, "osm_configured": True, "amap_web_configured": bool(settings.amap_web_key), "amap_mcp_configured": bool(settings.amap_mcp_key or settings.amap_web_key), "llm": llm_status}


@app.get("/api/v1/integrations")
async def integrations() -> dict:
    return {"items": INTEGRATION_CATALOG}

@app.get("/api/v1/config")
async def config() -> dict:
    return {
        "amap_web_configured": bool(settings.amap_web_key),
        "amap_mcp_configured": bool(settings.amap_mcp_key or settings.amap_web_key),
        "map_provider": settings.map_provider,
        "llm_provider": settings.llm_provider,
        "llm_protocol": settings.llm_protocol,
        "llm_model": settings.llm_model,
        "llm_responses_endpoint_configured": bool(settings.llm_responses_url),
    }

@app.post("/api/v1/config")
async def update_config(request: RuntimeConfigRequest) -> dict:
    """Apply provider settings from a trusted user's client for this backend process."""
    for field in ("amap_web_key", "amap_mcp_key", "llm_api_key", "llm_base_url", "llm_responses_url"):
        value = getattr(request, field)
        setattr(settings, field, value.strip() if isinstance(value, str) and value.strip() else None)
        # Values supplied by the trusted client are explicit runtime settings.
        # Mark model and endpoint fields so the Responses registry accepts them.
        if field in {"llm_model", "llm_responses_url"}:
            settings.model_fields_set.add(field)
    for field in ("llm_provider", "llm_protocol", "llm_model", "map_provider"):
        value = getattr(request, field)
        if value is not None and value.strip():
            setattr(settings, field, value.strip())
            if field == "llm_model":
                settings.model_fields_set.add(field)
    return await config()

CHAT_PRESETS = {
    "general": "你是 smooth map agent 的通用助手。用简洁、自然的中文回答问题。",
    "map_navigator": "你是 smooth map agent 的地图导航助手。涉及地点、路线或导航时，建议用户使用地图功能。不要编造实时地点数据。",
    "research": "你是一个研究助手。只依据对话中提供的内容回答，明确区分事实、推测和未知信息。",
    "code_assistant": "你是代码助手。解释代码时给出可运行、可验证的方案，不要声称已经执行了代码。",
}


def _chat_provider(endpoint: ChatEndpoint | None):
    if endpoint is None:
        return get_llm_provider()
    if endpoint.protocol in {"responses", "response"}:
        return OpenAIResponsesProvider(
            endpoint.provider,
            endpoint.model,
            endpoint.api_key,
            endpoint.responses_url or endpoint.base_url,
        )
    return OpenAICompatibleProvider(
        endpoint.provider,
        endpoint.model,
        endpoint.api_key,
        endpoint.base_url or "https://api.openai.com/v1",
    )


def _chat_messages(request: ChatRequest) -> list[ChatMessage]:
    system = request.system_prompt.strip() if request.system_prompt else CHAT_PRESETS.get(request.agent, CHAT_PRESETS["general"])
    messages = [ChatMessage(role="system", content=system)]
    messages.extend(ChatMessage(role=item.role, content=item.content) for item in request.messages[-36:])
    messages.append(ChatMessage(role="user", content=request.query))
    return messages


@app.get("/api/v1/chat/presets")
async def chat_presets() -> dict:
    return {"items": [{"id": key, "name": key.replace("_", " "), "system_prompt": value} for key, value in CHAT_PRESETS.items()]}


@app.post("/api/v1/chat", response_model=ChatResult)
async def chat(request: ChatRequest) -> ChatResult:
    """LibreChat-compatible chat facade with custom endpoints and agent presets."""
    if request.user_id:
        memory_store().add(request.user_id, request.query)
    conversation_id = request.conversation_id or str(uuid.uuid4())
    fallback = "我是 smooth map agent，可以回答一般问题，也可以帮你搜索地点、规划路线和开始导航。"
    if settings.disable_models:
        return ChatResult(message=fallback, provider="rule", conversation_id=conversation_id)
    try:
        provider = _chat_provider(request.endpoint)
        health = await provider.health()
        if not health.get("configured"):
            return ChatResult(message=fallback, provider="rule", conversation_id=conversation_id)
        response = await provider.chat(_chat_messages(request))
        message = response.text.strip() or fallback
        return ChatResult(
            message=message,
            provider=response.provider if response.text.strip() else "rule",
            model=response.model,
            conversation_id=conversation_id,
            tool_calls=response.tool_calls,
        )
    except Exception:
        return ChatResult(message=fallback, provider="rule", conversation_id=conversation_id)


@app.post("/api/v1/chat/stream")
async def chat_stream(request: ChatRequest):
    """Expose an SSE-compatible response for LibreChat-style clients."""
    result = await chat(request)

    async def events():
        yield f"data: {result.model_dump_json()}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/api/v1/chat/conversations/{user_id}")
async def chat_conversations(user_id: str, limit: int = 50) -> dict:
    events = memory_store().list(user_id, min(max(limit, 1), 100))
    return {"user_id": user_id, "items": [{"query": item.query, "created_at": item.created_at.isoformat()} for item in events]}


@app.post("/api/v1/agent/execute", response_model=AgentResult)
async def execute_agent(request: AgentRequest) -> AgentResult:
    if request.location_timestamp_ms is not None and time.time() * 1000 - request.location_timestamp_ms > 120_000:
        return build_report([], [], ["location: timestamp expired"], ready=False, error="当前位置已过期，请重新定位")
    if request.user_id:
        memory_store().add(request.user_id, request.query)
    plan, planner_trace = await create_plan_with_llm(request.query, request.radius_meters)
    client = amap_client()
    query_latitude, query_longitude = request.latitude, request.longitude
    if request.coordinate_system == "wgs84" and query_latitude is not None and query_longitude is not None:
        try:
            converted = await client.coordinate_convert(f"{query_longitude:.6f},{query_latitude:.6f}", "gps")
            converted_location = str(converted.get("locations") or "").split(";", 1)[0]
            query_longitude, query_latitude = map(float, converted_location.split(",", 1))
        except (AmapError, OsmError, ValueError) as exc:
            return build_report([], [], ["coordinate: WGS-84 -> GCJ-02 conversion failed"], ready=False, error=f"无法将 WGS-84 坐标转换为高德坐标: {exc}")
    mcp_client = AmapMcpClient() if settings.map_provider in {"amap", "auto"} else None
    execution = await execute_plan(plan, query_latitude, query_longitude, client, mcp_client)
    execution.trace.insert(0, planner_trace)
    if execution.error:
        return build_report([], [], execution.trace, ready=False, error=execution.error)
    places, warnings = validate_places(execution.pois, plan.radius_meters)
    places = rank_places(places, plan.constraints)[:25]
    route = None
    if plan.needs_route and places and query_latitude is not None and query_longitude is not None and places[0].get("longitude") is not None and places[0].get("latitude") is not None:
        try:
            origin = f"{query_longitude:.6f},{query_latitude:.6f}"
            destination = f"{places[0]['longitude']:.6f},{places[0]['latitude']:.6f}"
            if plan.route_mode == "walking": payload = await amap_client().walking_route(origin, destination)
            elif plan.route_mode == "bicycling": payload = await amap_client().bicycling_route(origin, destination)
            elif plan.route_mode == "transit": payload = await amap_client().transit_route(origin, destination, request.city or "")
            else: payload = await amap_client().driving_route(origin, destination)
            route = route_summary(plan.route_mode, payload)
            execution.trace.append(f"map: {plan.route_mode} route received")
        except (AmapError, OsmError) as exc:
            warnings.append(f"路线查询失败，未虚构预计时间: {exc}")
    report = build_report(places, warnings, execution.trace, route=route)
    return await enrich_report_with_llm(report, request.query)

@app.get("/api/v1/memory/{user_id}")
async def list_memory(user_id: str, limit: int = 20) -> dict:
    events = memory_store().list(user_id, limit)
    return {"user_id": user_id, "items": [{"query": item.query, "created_at": item.created_at.isoformat()} for item in events]}

@app.post("/api/v1/route", response_model=RouteSummary)
async def route(request: RouteRequest) -> RouteSummary:
    if request.location_timestamp_ms is not None and time.time() * 1000 - request.location_timestamp_ms > 120_000:
        raise HTTPException(status_code=422, detail="当前位置已过期，请重新定位")
    client = amap_client()
    origin_point, destination_point = request.origin, request.destination
    if request.coordinate_system == "wgs84":
        try:
            converted = await client.coordinate_convert(f"{request.origin.longitude:.6f},{request.origin.latitude:.6f}|{request.destination.longitude:.6f},{request.destination.latitude:.6f}", "gps")
            locations = str(converted.get("locations") or "").split(";")
            origin_lon, origin_lat = map(float, locations[0].split(",", 1))
            dest_lon, dest_lat = map(float, locations[1].split(",", 1))
            origin_point = Coordinates(longitude=origin_lon, latitude=origin_lat)
            destination_point = Coordinates(longitude=dest_lon, latitude=dest_lat)
        except (AmapError, OsmError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=f"无法将 WGS-84 路线坐标转换为高德坐标: {exc}") from exc
    origin = f"{origin_point.longitude:.6f},{origin_point.latitude:.6f}"; destination = f"{destination_point.longitude:.6f},{destination_point.latitude:.6f}"
    try:
        if request.mode == "walking": payload = await client.walking_route(origin, destination)
        elif request.mode == "bicycling": payload = await client.bicycling_route(origin, destination)
        elif request.mode == "transit": payload = await client.transit_route(origin, destination, request.city or "", request.cityd)
        else: payload = await client.driving_route(origin, destination)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc
    return route_summary(request.mode, payload)

@app.get("/api/v1/amap/geocode")
async def geocode(address: str, city: str | None = None):
    try: return await amap_client().geocode(address, city)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/regeocode")
async def regeocode(longitude: float, latitude: float):
    try: return await amap_client().reverse_geocode(f"{longitude:.6f},{latitude:.6f}")
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/places/around")
async def places_around(longitude: float, latitude: float, keywords: str = "饭店", radius: int = 3000):
    try: return await amap_client().search_around(f"{longitude:.6f},{latitude:.6f}", keywords, radius)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/places/detail")
@app.get("/api/v1/amap/places/detail")
async def place_detail(id: str):
    try: return await amap_client().place_detail(id)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/weather")
async def weather(city: str, extensions: str = "base"):
    try: return await amap_client().weather(city, extensions)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/traffic")
async def traffic(rectangle: str):
    try: return await amap_client().traffic(rectangle)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/coordinate/convert")
async def coordinate_convert(locations: str, coordsys: str):
    try: return await amap_client().coordinate_convert(locations, coordsys)
    except (AmapError, OsmError) as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/mcp/status")
async def mcp_status():
    try: return await AmapMcpClient().health()
    except (McpError, Exception) as exc: return {"ok": False, "error": str(exc)}
