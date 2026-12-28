from __future__ import annotations

from typing import Any

from backend.core.models import Coordinates, RouteSummary


def _first_route(payload: dict[str, Any]) -> tuple[dict[str, Any], list[Any]]:
    route = payload.get("route") or payload.get("data") or payload
    if not isinstance(route, dict):
        return {}, []
    paths = route.get("paths") or route.get("path") or route.get("transits") or []
    return route, paths if isinstance(paths, list) else []


def extract_polyline(payload: dict[str, Any]) -> list[Coordinates]:
    """Extract the first upstream route while preserving geometry order."""
    route, paths = _first_route(payload)
    encoded: list[str] = []
    if paths and isinstance(paths[0], dict) and "segments" not in paths[0]:
        selected = paths[0]
        if isinstance(selected.get("polyline"), str):
            encoded.append(selected["polyline"])
        for step in selected.get("steps") or []:
            if isinstance(step, dict) and isinstance(step.get("polyline"), str):
                encoded.append(step["polyline"])
    else:
        selected = paths[0] if paths and isinstance(paths[0], dict) else {}
        for segment in selected.get("segments") or []:
            if not isinstance(segment, dict):
                continue
            walking = segment.get("walking") or {}
            steps = walking.get("steps") or segment.get("steps") or []
            for step in steps:
                if isinstance(step, dict) and isinstance(step.get("polyline"), str):
                    encoded.append(step["polyline"])
            buslines = segment.get("buslines") or []
            if buslines and isinstance(buslines[0], dict) and isinstance(buslines[0].get("polyline"), str):
                encoded.append(buslines[0]["polyline"])

    points: list[Coordinates] = []
    for line in encoded:
        for pair in line.split(";"):
            try:
                longitude_text, latitude_text = pair.split(",", 1)
                point = Coordinates(longitude=float(longitude_text), latitude=float(latitude_text))
            except (ValueError, TypeError):
                continue
            if not points or (points[-1].longitude, points[-1].latitude) != (point.longitude, point.latitude):
                points.append(point)
    return points


def _as_int(value: Any) -> int | None:
    try:
        return int(float(value)) if value is not None else None
    except (TypeError, ValueError):
        return None


def summarize_route(mode: str, payload: dict[str, Any]) -> RouteSummary:
    route, paths = _first_route(payload)
    first = paths[0] if paths and isinstance(paths[0], dict) else {}
    polyline = extract_polyline(payload)
    return RouteSummary(
        mode=mode,
        distance_meters=_as_int(first.get("distance") or route.get("distance")),
        duration_seconds=_as_int(first.get("duration") or route.get("duration")),
        polyline=polyline,
        geometry_available=bool(polyline),
        geometry_status="available" if polyline else "upstream_did_not_return_geometry",
        raw=payload,
    )
