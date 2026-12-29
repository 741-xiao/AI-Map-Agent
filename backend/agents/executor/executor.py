from __future__ import annotations
import json
from typing import Any
from backend.agents.planner.planner import Plan
from backend.mcp.client import AmapMcpClient, McpError
from backend.providers.amap.client import AmapClient, AmapError, normalize_poi
from backend.providers.osm.client import OsmError

class ExecutionError(RuntimeError): pass

class ExecutionResult:
    def __init__(self, pois: list[dict[str, Any]], trace: list[str], error: str | None = None): self.pois, self.trace, self.error = pois, trace, error

def _mcp_payload_objects(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if any(key in value for key in ("pois", "places")): found.append(value)
        for child in value.values(): found.extend(_mcp_payload_objects(child))
    elif isinstance(value, list):
        for child in value: found.extend(_mcp_payload_objects(child))
    elif isinstance(value, str):
        try: found.extend(_mcp_payload_objects(json.loads(value)))
        except (TypeError, ValueError): pass
    return found

def _mcp_search_arguments(tool: dict[str, Any], plan: Plan, latitude: float, longitude: float) -> dict[str, Any] | None:
    schema = tool.get("inputSchema") or tool.get("input_schema") or {}
    properties = schema.get("properties") or {}
    args: dict[str, Any] = {}
    location = f"{longitude:.6f},{latitude:.6f}"
    for name in properties:
        lowered = name.lower()
        if lowered in {"location", "center", "center_location"} or "location" in lowered: args[name] = location
        elif lowered in {"keywords", "keyword", "query", "search"}: args[name] = plan.keyword
        elif "radius" in lowered: args[name] = plan.radius_meters
    required = schema.get("required") or []
    if any(name not in args for name in required): return None
    return args

async def _try_mcp_nearby(plan: Plan, latitude: float, longitude: float, mcp: AmapMcpClient) -> tuple[list[dict[str, Any]] | None, str]:
    try:
        listed = await mcp.list_tools()
        payload = listed[-1] if isinstance(listed, list) and listed else listed
        tools = ((payload.get("result") or {}).get("tools") or []) if isinstance(payload, dict) else []
        candidates = [tool for tool in tools if isinstance(tool, dict) and any(word in f"{tool.get('name','')} {tool.get('description','')}".lower() for word in ("around", "nearby", "周边"))]
        for tool in candidates:
            args = _mcp_search_arguments(tool, plan, latitude, longitude)
            if args is None: continue
            result = await mcp.call_tool(str(tool["name"]), args)
            objects = _mcp_payload_objects(result)
            for item in objects:
                raw_pois = item.get("pois") or item.get("places") or []
                if isinstance(raw_pois, list): return [normalize_poi(poi) for poi in raw_pois if isinstance(poi, dict)], f"mcp: called {tool['name']}"
        return None, "mcp: no compatible nearby search tool schema"
    except (McpError, Exception) as exc:
        return None, f"mcp: unavailable ({type(exc).__name__})"

async def execute_plan(plan: Plan, latitude: float | None, longitude: float | None, amap: AmapClient, mcp: AmapMcpClient | None = None) -> ExecutionResult:
    trace = [f"executor: intent={plan.intent}, keyword={plan.keyword}, radius={plan.radius_meters}m"]
    if latitude is None or longitude is None:
        return ExecutionResult([], trace, "需要用户授权当前位置后才能查询附近地点")
    if mcp is not None:
        pois, mcp_trace = await _try_mcp_nearby(plan, latitude, longitude, mcp)
        trace.append(mcp_trace)
        if pois is not None:
            trace.append(f"mcp: received {len(pois)} POIs")
            return ExecutionResult(pois, trace)
    location = f"{longitude:.6f},{latitude:.6f}"
    try:
        payload = await amap.search_around(location, keywords=plan.keyword, radius=plan.radius_meters)
    except (AmapError, OsmError) as exc:
        return ExecutionResult([], trace + ["amap: search_around failed"], str(exc))
    pois = [normalize_poi(item) for item in payload.get("pois", [])]
    trace.append(f"amap: received {len(pois)} POIs")
    return ExecutionResult(pois, trace)
