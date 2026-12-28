from __future__ import annotations
import json
from backend.core.models import AgentResult, PlaceCard, RouteSummary
from backend.providers.llm.base import ChatMessage
from backend.providers.llm.registry import get_llm_provider
from backend.core.config import settings

def build_report(places: list[dict], warnings: list[str], trace: list[str], route: RouteSummary | None = None, ready: bool = True, error: str | None = None) -> AgentResult:
    cards = [PlaceCard.model_validate(place) for place in places]
    if error:
        summary = error
        ready = False
    elif not cards:
        summary = "高德没有返回符合条件的地点。"
    else:
        top = cards[0]
        rating = f"评分 {top.rating:.1f}" if top.rating_known and top.rating is not None else "评分未知"
        price = f"人均约 ¥{top.price:.0f}" if top.price_known and top.price is not None else "价格未知"
        summary = f"找到 {len(cards)} 家候选地点，当前按距离、已返回评分和价格字段排序，优先推荐 {top.name}，{rating}，{price}。"
        if route and route.duration_seconds is not None:
            summary += f" {route.mode} 路线预计 {round(route.duration_seconds / 60)} 分钟。"
    return AgentResult(ready=ready, summary=summary, markers=cards, route=route, warnings=warnings, trace=trace)

async def enrich_report_with_llm(result: AgentResult, query: str) -> AgentResult:
    if not result.ready or not result.markers:
        result.warnings.append("LLM 报告未执行：没有可验证的 POI 结果")
        return result
    if settings.disable_models:
        result.warnings.append("LLM 已禁用，当前报告使用规则排序回退")
        result.summary += "（模型已禁用，当前为规则排序回退）"
        result.trace.append("reporter: rule fallback (models disabled)")
        return result
    provider = get_llm_provider()
    try:
        health = await provider.health()
        if not health.get("configured"):
            result.warnings.append("LLM 不可用，当前报告使用规则排序回退，未生成模型结论")
            result.trace.append("reporter: rule fallback (LLM unavailable)")
            result.summary += "（当前为规则排序回退，未调用模型）"
            return result
        facts = {
            "query": query,
            "places": [card.model_dump(exclude={"raw"}) for card in result.markers[:10]],
            "route": result.route.model_dump(exclude={"raw"}) if result.route else None,
        }
        response = await provider.chat([
            ChatMessage(role="system", content="You are a reporting layer. Use only the supplied verified facts. Do not invent ratings, prices, queue times, addresses, travel times, or route claims. If a field is unknown, say it is unknown. Return a concise Chinese recommendation report."),
            ChatMessage(role="user", content=json.dumps(facts, ensure_ascii=False)),
        ])
        text = response.text.strip()
        if text:
            result.summary = text
            result.trace.append(f"reporter: LLM narrative via {response.provider}")
        else:
            result.warnings.append("LLM 返回空报告，保留规则排序结果")
    except Exception as exc:
        result.warnings.append(f"LLM 报告失败，保留规则排序结果: {type(exc).__name__}")
        result.trace.append("reporter: rule fallback after LLM error")
        result.summary += "（模型报告失败，当前为规则排序回退）"
    return result
