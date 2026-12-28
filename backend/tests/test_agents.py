import pytest
from backend.agents.planner.planner import create_plan
from backend.agents.evaluator.evaluator import rank_places, validate_places

def test_planner_extracts_restaurant_radius_and_constraints():
    plan = create_plan("帮我查找附近3公里以内的饭店，优先推荐价格便宜、评价较好、距离较近的饭店，并规划前往路线。")
    assert plan.keyword == "饭店"
    assert plan.radius_meters == 3000
    assert {"price_low", "rating_high", "distance_near"} <= set(plan.constraints)
    assert plan.needs_route is True

def test_evaluator_preserves_unknown_fields_and_ranks_known_data():
    places = [
        {"id": "a", "name": "近但未知", "distance_meters": 200, "rating": None, "price": None},
        {"id": "b", "name": "评分清晰", "distance_meters": 900, "rating": 4.8, "price": 35},
    ]
    checked, warnings = validate_places(places, 3000)
    ranked = rank_places(checked, ["rating_high", "price_low", "distance_near"])
    assert ranked[0]["id"] == "b"
    assert any("未知" in warning for warning in warnings)

def test_reporter_uses_actual_route_mode_in_summary():
    from backend.agents.reporter.reporter import build_report
    from backend.core.models import RouteSummary
    places = [{"id": "p", "name": "店", "longitude": 116.4, "latitude": 39.9, "rating": None, "price": None}]
    for mode in ("driving", "walking", "bicycling", "transit"):
        result = build_report(places, [], [], RouteSummary(mode=mode, distance_meters=1000, duration_seconds=600))
        assert mode in result.summary

def test_planner_rejects_text_json_and_invalid_function_arguments():
    from backend.agents.planner.planner import create_plan, parse_plan_function_call
    fallback = create_plan("附近饭店")
    plan, trace = parse_plan_function_call({"function": {"name": "wrong_name", "arguments": {}}}, fallback)
    assert plan is None and "unknown function" in trace
    plan, trace = parse_plan_function_call({"function": {"name": "plan_map_task", "arguments": "text that is not an object"}}, fallback)
    assert plan is None and "non-object" in trace
    plan, trace = parse_plan_function_call({"function": {"name": "plan_map_task", "arguments": {"keyword": "饭店", "radius_meters": "3000", "constraints": [], "route_mode": "driving", "needs_route": True}}}, fallback)
    assert plan is None and "invalid" in trace

def test_mcp_payload_ignores_suggestions_as_poi_results_and_validates_schema():
    from backend.agents.executor.executor import _mcp_payload_objects, _mcp_search_arguments
    from backend.agents.planner.planner import create_plan
    assert _mcp_payload_objects({"suggestion": [{"name": "提示"}]}) == []
    plan = create_plan("附近饭店")
    tool = {"name": "nearby", "inputSchema": {"properties": {"location": {"type": "string"}, "radius": {"type": "number"}, "keywords": {"type": "string"}}, "required": ["location", "radius", "keywords"]}}
    args = _mcp_search_arguments(tool, plan, 39.9, 116.4)
    assert args["location"] == "116.400000,39.900000"
    assert args["radius"] == 3000

@pytest.mark.asyncio
async def test_models_disabled_planner_does_not_create_provider(monkeypatch):
    from backend.core.config import settings
    from backend.agents.planner.planner import create_plan_with_llm
    old = settings.disable_models
    settings.disable_models = True
    monkeypatch.setattr("backend.agents.planner.planner.get_llm_provider", lambda: (_ for _ in ()).throw(AssertionError("provider must not be created")))
    try:
        plan, trace = await create_plan_with_llm("附近饭店", 3000)
        assert plan.keyword == "饭店"
        assert "models disabled" in trace
    finally:
        settings.disable_models = old

def test_normalize_poi_coerces_array_address_to_text():
    from backend.providers.amap.client import normalize_poi
    result = normalize_poi({"id": "p", "name": "place", "location": "116.4,39.9", "address": ["road", "building"]})
    assert result["address"] == "road, building"
