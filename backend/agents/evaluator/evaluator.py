from __future__ import annotations
from typing import Any

def rank_places(pois: list[dict[str, Any]], constraints: list[str]) -> list[dict[str, Any]]:
    def score(place: dict[str, Any]) -> float:
        distance = place.get("distance_meters")
        rating = place.get("rating")
        price = place.get("price")
        value = 0.0
        if distance is not None: value += max(0.0, 50.0 - min(float(distance) / 100.0, 50.0))
        if "rating_high" in constraints and rating is not None: value += float(rating) * 8.0
        if "price_low" in constraints and price is not None: value += max(0.0, 40.0 - float(price))
        if rating is None and "rating_high" in constraints: value -= 5.0
        if price is None and "price_low" in constraints: value -= 2.0
        return value
    return sorted(pois, key=score, reverse=True)

def validate_places(pois: list[dict[str, Any]], radius_meters: int) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    verified = []
    for place in pois:
        distance = place.get("distance_meters")
        if distance is not None and distance > radius_meters: continue
        if place.get("rating") is None: place["rating_known"] = False
        if place.get("price") is None: place["price_known"] = False
        verified.append(place)
    if any(not item.get("rating_known") for item in verified): warnings.append("部分地点没有高德评分字段，未进行虚构补全")
    if any(not item.get("price_known") for item in verified): warnings.append("部分地点没有高德价格字段，价格标记为未知")
    return verified, warnings
