from __future__ import annotations
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.core.config import settings
from backend.core.models import AgentRequest, AgentResult, Coordinates, RouteRequest, RouteSummary, RuntimeConfigRequest
from backend.providers.amap.client import AmapClient, AmapError, parse_location
from backend.mcp.client import AmapMcpClient, McpError
from backend.agents.planner.planner import create_plan_with_llm
from backend.agents.executor.executor import execute_plan
from backend.agents.evaluator.evaluator import rank_places, validate_places
from backend.agents.reporter.reporter import build_report, enrich_report_with_llm
from backend.providers.llm.registry import get_llm_provider

app = FastAPI(title=settings.app_name, version="0.1.0", description="AI Map Agent API")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list or ["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def amap_client() -> AmapClient: return AmapClient()

def _extract_polyline(payload: dict) -> list[Coordinates]:
    route = payload.get("route") or payload.get("data") or payload
    encoded: list[str] = []
    paths = route.get("paths") or route.get("path") or []
    if isinstance(paths, list) and paths:
        selected_path = paths[0]
        if isinstance(selected_path, dict):
            if isinstance(selected_path.get("polyline"), str):
                encoded.append(selected_path["polyline"])
            for step in selected_path.get("steps") or []:
                if isinstance(step, dict) and isinstance(step.get("polyline"), str):
                    encoded.append(step["polyline"])
    else:
        transits = route.get("transits") or []
        selected_transit = transits[0] if isinstance(transits, list) and transits else {}
        for segment in selected_transit.get("segments") or []:
            if not isinstance(segment, dict):
                continue
            walking = segment.get("walking") or {}
            for step in walking.get("steps") or segment.get("steps") or []:
                if isinstance(step, dict) and isinstance(step.get("polyline"), str):
                    encoded.append(step["polyline"])
            buslines = segment.get("buslines") or []
            if isinstance(buslines, list) and buslines and isinstance(buslines[0], dict) and isinstance(buslines[0].get("polyline"), str):
                encoded.append(buslines[0]["polyline"])
    points: list[Coordinates] = []
    for line in encoded:
        for pair in str(line).split(";"):
            try:
                longitude, latitude = pair.split(",", 1)
                point = Coordinates(longitude=float(longitude), latitude=float(latitude))
            except (ValueError, TypeError):
                continue
            if not points or (points[-1].longitude, points[-1].latitude) != (point.longitude, point.latitude):
                points.append(point)
    return points

def route_summary(mode: str, payload: dict) -> RouteSummary:
    route = payload.get("route") or payload.get("data") or payload
    paths = route.get("paths") or route.get("path") or route.get("transits") or []
    first = paths[0] if isinstance(paths, list) and paths else {}
    def as_int(value):
        try: return int(float(value)) if value is not None else None
        except (TypeError, ValueError): return None
    polyline = _extract_polyline(payload)
    return RouteSummary(mode=mode, distance_meters=as_int(first.get("distance") or route.get("distance")), duration_seconds=as_int(first.get("duration") or route.get("duration")), polyline=polyline, geometry_available=bool(polyline), geometry_status="available" if polyline else "upstream_did_not_return_geometry", raw=payload)

@app.get("/health")
async def health() -> dict:
    llm_status = {"provider": "disabled", "configured": False, "disabled": True} if settings.disable_models else await get_llm_provider().health()
    return {"status": "ok", "service": settings.app_name, "amap_web_configured": bool(settings.amap_web_key), "amap_mcp_configured": bool(settings.amap_mcp_key or settings.amap_web_key), "llm": llm_status}

@app.get("/api/v1/config")
async def config() -> dict:
    return {
        "amap_web_configured": bool(settings.amap_web_key),
        "amap_mcp_configured": bool(settings.amap_mcp_key or settings.amap_web_key),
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
    for field in ("llm_provider", "llm_protocol", "llm_model"):
        value = getattr(request, field)
        if value is not None and value.strip():
            setattr(settings, field, value.strip())
    return await config()

@app.post("/api/v1/agent/execute", response_model=AgentResult)
async def execute_agent(request: AgentRequest) -> AgentResult:
    if request.location_timestamp_ms is not None and time.time() * 1000 - request.location_timestamp_ms > 120_000:
        return build_report([], [], ["location: timestamp expired"], ready=False, error="当前位置已过期，请重新定位")
    plan, planner_trace = await create_plan_with_llm(request.query, request.radius_meters)
    client = amap_client()
    query_latitude, query_longitude = request.latitude, request.longitude
    if request.coordinate_system == "wgs84" and query_latitude is not None and query_longitude is not None:
        try:
            converted = await client.coordinate_convert(f"{query_longitude:.6f},{query_latitude:.6f}", "gps")
            converted_location = str(converted.get("locations") or "").split(";", 1)[0]
            query_longitude, query_latitude = map(float, converted_location.split(",", 1))
        except (AmapError, ValueError) as exc:
            return build_report([], [], ["coordinate: WGS-84 -> GCJ-02 conversion failed"], ready=False, error=f"无法将 WGS-84 坐标转换为高德坐标: {exc}")
    execution = await execute_plan(plan, query_latitude, query_longitude, client, AmapMcpClient())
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
            execution.trace.append(f"amap: {plan.route_mode} route received")
        except AmapError as exc:
            warnings.append(f"路线查询失败，未虚构预计时间: {exc}")
    report = build_report(places, warnings, execution.trace, route=route)
    return await enrich_report_with_llm(report, request.query)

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
        except (AmapError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=f"无法将 WGS-84 路线坐标转换为高德坐标: {exc}") from exc
    origin = f"{origin_point.longitude:.6f},{origin_point.latitude:.6f}"; destination = f"{destination_point.longitude:.6f},{destination_point.latitude:.6f}"
    try:
        if request.mode == "walking": payload = await client.walking_route(origin, destination)
        elif request.mode == "bicycling": payload = await client.bicycling_route(origin, destination)
        elif request.mode == "transit": payload = await client.transit_route(origin, destination, request.city or "", request.cityd)
        else: payload = await client.driving_route(origin, destination)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc
    return route_summary(request.mode, payload)

@app.get("/api/v1/amap/geocode")
async def geocode(address: str, city: str | None = None):
    try: return await amap_client().geocode(address, city)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/regeocode")
async def regeocode(longitude: float, latitude: float):
    try: return await amap_client().reverse_geocode(f"{longitude:.6f},{latitude:.6f}")
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/places/around")
async def places_around(longitude: float, latitude: float, keywords: str = "饭店", radius: int = 3000):
    try: return await amap_client().search_around(f"{longitude:.6f},{latitude:.6f}", keywords, radius)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/places/detail")
async def place_detail(id: str):
    try: return await amap_client().place_detail(id)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/weather")
async def weather(city: str, extensions: str = "base"):
    try: return await amap_client().weather(city, extensions)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/traffic")
async def traffic(rectangle: str):
    try: return await amap_client().traffic(rectangle)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/amap/coordinate/convert")
async def coordinate_convert(locations: str, coordsys: str):
    try: return await amap_client().coordinate_convert(locations, coordsys)
    except AmapError as exc: raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/api/v1/mcp/status")
async def mcp_status():
    try: return await AmapMcpClient().health()
    except (McpError, Exception) as exc: return {"ok": False, "error": str(exc)}
