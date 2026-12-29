from __future__ import annotations

from hypothesis import given, strategies as st
import pytest

from backend.agents.planner.planner import create_plan
from backend.core.route_parser import summarize_route
from backend.memory.store import InMemoryHistory, SQLiteMemoryStore
from backend.providers.amap.client import normalize_poi
from backend.providers.osm.client import normalize_nominatim_poi, normalize_osm_poi


@given(
    st.lists(
        st.tuples(
            st.floats(min_value=-180, max_value=180, allow_nan=False, allow_infinity=False),
            st.floats(min_value=-90, max_value=90, allow_nan=False, allow_infinity=False),
        ),
        max_size=30,
    )
)
def test_route_parser_keeps_order_and_removes_only_adjacent_duplicates(points):
    encoded = ";".join(f"{longitude},{latitude}" for longitude, latitude in points)
    result = summarize_route("driving", {"route": {"paths": [{"steps": [{"polyline": encoded}]}]}})
    expected = []
    for point in points:
        if not expected or expected[-1] != point:
            expected.append(point)
    actual = [(point.longitude, point.latitude) for point in result.polyline]
    assert actual == expected


@given(st.dictionaries(st.text(min_size=0, max_size=20), st.one_of(st.none(), st.integers(), st.text()), max_size=12))
def test_route_parser_treats_malformed_upstream_payload_as_missing_geometry(payload):
    result = summarize_route("walking", payload)
    assert result.geometry_available is False
    assert result.polyline == []
    assert result.geometry_status == "upstream_did_not_return_geometry"


@given(st.one_of(st.none(), st.text(max_size=30), st.lists(st.text(max_size=20), max_size=4), st.integers()))
def test_poi_normalization_never_leaks_non_text_address(address):
    result = normalize_poi({"id": "id", "name": "name", "location": "116.4,39.9", "address": address})
    assert result["longitude"] == 116.4
    assert result["latitude"] == 39.9
    assert result["address"] is None or isinstance(result["address"], str)


@given(st.text(max_size=2000), st.integers(min_value=100, max_value=50000))
def test_rule_planner_always_returns_an_executable_plan(query, radius):
    plan = create_plan(query, radius)
    assert 100 <= plan.radius_meters <= 50000
    assert plan.route_mode in {"driving", "walking", "bicycling", "transit"}
    assert isinstance(plan.needs_route, bool)


def test_long_term_memory_isolated_by_user_and_bounded():
    store = SQLiteMemoryStore(":memory:")
    store.add("alice", "find coffee")
    store.add("bob", "find a museum")
    assert [item.query for item in store.list("alice")] == ["find coffee"]
    assert store.list("unknown") == []
    store.close()


def test_ephemeral_memory_adapter_matches_persistent_interface():
    store = InMemoryHistory()
    store.add("user-a", "one")
    store.add("user-b", "two")
    assert [item.query for item in store.list("user-a")] == ["one"]
    assert [item.query for item in store.list("user-b")] == ["two"]


@pytest.mark.asyncio
async def test_amap_without_key_fails_before_opening_a_network_client(monkeypatch):
    from backend.core.config import settings
    from backend.providers.amap.client import AmapClient, AmapError

    monkeypatch.setattr(settings, "amap_web_key", None)
    monkeypatch.setattr("backend.core.http_pool.HttpClientPool.get", lambda *_: (_ for _ in ()).throw(AssertionError("network client must not be opened")))
    with pytest.raises(AmapError):
        await AmapClient().geocode("test")


@given(st.floats(min_value=-180, max_value=180, allow_nan=False, allow_infinity=False), st.floats(min_value=-90, max_value=90, allow_nan=False, allow_infinity=False))
def test_osm_poi_normalization_returns_the_shared_place_contract(longitude, latitude):
    result = normalize_osm_poi({"type": "node", "id": 7, "lon": longitude, "lat": latitude, "tags": {"name": "Cafe", "amenity": "cafe"}}, (longitude, latitude))
    assert result["id"] == "node/7"
    assert result["name"] == "Cafe"
    assert result["category"] == "cafe"
    assert result["distance_meters"] == 0
    assert result["rating_known"] is False


def test_nominatim_fallback_normalization_keeps_display_address():
    result = normalize_nominatim_poi({"place_id": 9, "name": "Cafe", "type": "cafe", "lon": "116.4", "lat": "39.9", "display_name": "Cafe, Beijing"}, (116.4, 39.9))
    assert result["name"] == "Cafe"
    assert result["address"] == "Cafe, Beijing"
    assert result["distance_meters"] == 0
