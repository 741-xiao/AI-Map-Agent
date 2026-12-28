from __future__ import annotations
import json
from typing import Literal
from pydantic import BaseModel, Field, StrictBool, StrictInt, StrictStr, ValidationError
from backend.providers.llm.base import ChatMessage, ToolDefinition
from backend.providers.llm.registry import get_llm_provider
from backend.core.config import settings

class Plan(BaseModel):
    intent: str
    keyword: str = "饭店"
    radius_meters: int = Field(default=3000, ge=100, le=50000)
    constraints: list[str] = []
    needs_route: bool = True
    route_mode: Literal["driving", "walking", "bicycling", "transit"] = "driving"

class LlmPlanArguments(BaseModel):
    keyword: StrictStr = Field(min_length=1, max_length=100)
    radius_meters: StrictInt = Field(ge=100, le=50000)
    constraints: list[StrictStr] = Field(max_length=10)
    route_mode: Literal["driving", "walking", "bicycling", "transit"]
    needs_route: StrictBool

def create_plan(query: str, radius_meters: int = 3000) -> Plan:
    q = query.lower()
    keyword = "饭店" if any(token in q for token in ("饭店", "餐厅", "吃饭", "美食", "restaurant")) else "地点"
    if "咖啡" in q: keyword = "咖啡馆"
    if "酒店" in q: keyword = "酒店"
    radius = radius_meters
    for text in ("500米", "1公里", "2公里", "3公里", "5公里", "10公里"):
        if text in query:
            value = float(text.replace("公里", "").replace("米", ""))
            radius = int(value * (1000 if "公里" in text else 1))
            break
    constraints = []
    if any(word in q for word in ("便宜", "价格低", "实惠")): constraints.append("price_low")
    if any(word in q for word in ("评价", "评分", "口碑", "好评")): constraints.append("rating_high")
    if any(word in q for word in ("近", "附近", "距离")): constraints.append("distance_near")
    mode = "walking" if "步行" in q else "bicycling" if "骑行" in q else "transit" if "公交" in q else "driving"
    return Plan(intent="nearby_poi_search", keyword=keyword, radius_meters=radius, constraints=constraints, needs_route=any(word in q for word in ("路线", "怎么去", "导航", "前往", "到达")) or keyword == "饭店", route_mode=mode)

def parse_plan_function_call(tool_call: dict, fallback: Plan) -> tuple[Plan | None, str]:
    function = tool_call.get("function") if isinstance(tool_call, dict) else None
    if not isinstance(function, dict) or function.get("name") != "plan_map_task":
        return None, "planner: rejected unknown function name"
    arguments = function.get("arguments")
    if not isinstance(arguments, dict):
        return None, "planner: rejected non-object function arguments"
    try:
        validated = LlmPlanArguments.model_validate(arguments)
    except ValidationError:
        return None, "planner: rejected invalid function arguments"
    return fallback.model_copy(update=validated.model_dump()), "planner: validated function call"

async def create_plan_with_llm(query: str, radius_meters: int = 3000) -> tuple[Plan, str]:
    fallback = create_plan(query, radius_meters)
    if settings.disable_models:
        return fallback, "planner: rule fallback (models disabled)"
    provider = get_llm_provider()
    try:
        health = await provider.health()
        if not health.get("configured"):
            return fallback, "planner: rule fallback (LLM provider unavailable)"
        tool = ToolDefinition(
            name="plan_map_task",
            description="Extract a map task plan from the user's request. Never invent location data.",
            parameters={
                "type": "object",
                "properties": {
                    "keyword": {"type": "string"},
                    "radius_meters": {"type": "integer", "minimum": 100, "maximum": 50000},
                    "constraints": {"type": "array", "items": {"type": "string"}},
                    "route_mode": {"type": "string", "enum": ["driving", "walking", "bicycling", "transit"]},
                    "needs_route": {"type": "boolean"},
                },
                "required": ["keyword", "radius_meters", "constraints", "route_mode", "needs_route"],
            },
        )
        response = await provider.chat([
            ChatMessage(role="system", content="You are the planning layer for a map agent. Extract constraints only. Do not fabricate places, coordinates, ratings, prices, or routes."),
            ChatMessage(role="user", content=query),
        ], [tool])
        if not response.tool_calls:
            return fallback, "planner: rule fallback (no function call returned)"
        plan, trace = parse_plan_function_call(response.tool_calls[0], fallback)
        return (plan or fallback), (f"{trace} via {provider.provider_name}" if plan else trace)
    except Exception as exc:
        return fallback, f"planner: rule fallback after LLM error ({type(exc).__name__})"
