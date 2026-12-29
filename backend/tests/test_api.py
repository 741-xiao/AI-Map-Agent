import httpx
import pytest
from backend.api.main import app

@pytest.mark.asyncio
async def test_health_and_execute_without_secret(monkeypatch):
    from backend.core.config import settings
    monkeypatch.setattr(settings, "amap_web_key", None)
    monkeypatch.setattr(settings, "amap_mcp_key", None)
    monkeypatch.setattr(settings, "disable_models", True)
    monkeypatch.setattr(settings, "map_provider", "amap")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        response = await client.post("/api/v1/agent/execute", json={"query": "查找附近饭店", "latitude": 39.9, "longitude": 116.4})
        assert response.status_code == 200
        payload = response.json()
        assert payload["ready"] is False
        assert "AMAP_WEB_KEY" in payload["summary"]

def test_route_polyline_preserves_order_and_non_adjacent_revisits():
    from backend.api.main import route_summary
    payload = {"route": {"paths": [{"distance": "100", "duration": "60", "steps": [{"polyline": "1,1;2,2;2,2;1,1;3,3"}]}]}}
    result = route_summary("driving", payload)
    assert [(p.longitude, p.latitude) for p in result.polyline] == [(1.0, 1.0), (2.0, 2.0), (1.0, 1.0), (3.0, 3.0)]

def test_transit_geometry_preserves_segment_order_and_reports_missing_geometry():
    from backend.api.main import route_summary
    payload = {"route": {"transits": [{"segments": [{"walking": {"steps": [{"polyline": "1,1;2,2"}]}}, {"buslines": [{"polyline": "2,2;3,3"}]}]}]}}
    result = route_summary("transit", payload)
    assert [(p.longitude, p.latitude) for p in result.polyline] == [(1.0, 1.0), (2.0, 2.0), (3.0, 3.0)]
    assert result.geometry_available is True
    empty = route_summary("transit", {"route": {"transits": [{"segments": [{"buslines": []}]}]}})
    assert empty.geometry_available is False
    assert empty.geometry_status == "upstream_did_not_return_geometry"

def test_polyline_selects_only_first_path_and_first_busline_per_segment():
    from backend.api.main import route_summary
    multi_path = {"route": {"paths": [{"distance": "10", "duration": "5", "steps": [{"polyline": "1,1;2,2"}]}, {"distance": "99", "duration": "99", "steps": [{"polyline": "9,9;10,10"}]}]}}
    first = route_summary("driving", multi_path)
    assert [(p.longitude, p.latitude) for p in first.polyline] == [(1.0, 1.0), (2.0, 2.0)]
    multi_busline = {"route": {"transits": [{"segments": [{"buslines": [{"polyline": "1,1;2,2"}, {"polyline": "8,8;9,9"}]}]}, {"segments": [{"buslines": [{"polyline": "7,7;6,6"}]}]}]}}
    transit = route_summary("transit", multi_busline)
    assert [(p.longitude, p.latitude) for p in transit.polyline] == [(1.0, 1.0), (2.0, 2.0)]

@pytest.mark.asyncio
async def test_expired_location_is_rejected_before_provider_call():
    import time
    from httpx import ASGITransport, AsyncClient
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/agent/execute", json={"query": "饭店", "latitude": 39.9, "longitude": 116.4, "location_timestamp_ms": int(time.time() * 1000) - 121000})
    assert response.status_code == 200
    assert response.json()["ready"] is False
    assert "过期" in response.json()["summary"]

@pytest.mark.asyncio
async def test_models_disabled_health_never_creates_provider(monkeypatch):
    from backend.core.config import settings
    old = settings.disable_models
    settings.disable_models = True
    def fail_provider(): raise AssertionError("provider must not be created when models are disabled")
    monkeypatch.setattr("backend.api.main.get_llm_provider", fail_provider)
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["llm"]["disabled"] is True
    finally:
        settings.disable_models = old


@pytest.mark.asyncio
async def test_chat_endpoint_works_without_location(monkeypatch):
    from backend.core.config import settings
    monkeypatch.setattr(settings, "disable_models", True)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/chat", json={"query": "你是谁？"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["ready"] is True
    assert payload["provider"] == "rule"
    assert "smooth map agent" in payload["message"]


@pytest.mark.asyncio
async def test_librechat_presets_and_stream_contract(monkeypatch):
    from backend.core.config import settings
    monkeypatch.setattr(settings, "disable_models", True)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        presets = await client.get("/api/v1/chat/presets")
        stream = await client.post("/api/v1/chat/stream", json={
            "query": "解释一下这个项目",
            "agent": "code_assistant",
            "messages": [{"role": "user", "content": "你好"}],
            "endpoint": {"name": "local", "provider": "ollama", "protocol": "chat_completions", "model": "llama3", "base_url": "http://localhost:11434/v1"},
        })
    assert presets.status_code == 200
    assert {item["id"] for item in presets.json()["items"]} >= {"general", "map_navigator", "code_assistant"}
    assert stream.status_code == 200
    assert "[DONE]" in stream.text


@pytest.mark.asyncio
async def test_integration_catalog_exposes_runtime_boundaries():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/integrations")
    assert response.status_code == 200
    items = response.json()["items"]
    assert any(item["id"] == "maplibre-native" and item["status"] == "active" for item in items)
    assert any(item["id"] == "organicmaps" and item["runtime"] == "separate-app" for item in items)
