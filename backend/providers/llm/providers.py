from __future__ import annotations
from typing import Any
import json
import httpx
from backend.providers.llm.base import ChatMessage, LlmProvider, LlmResponse, ToolDefinition

class LlmProviderError(RuntimeError):
    pass

class OpenAICompatibleProvider(LlmProvider):
    def __init__(self, provider_name: str, model: str, api_key: str | None, base_url: str):
        self.provider_name, self.model, self.api_key, self.base_url = provider_name, model, api_key, base_url.rstrip("/")

    async def chat(self, messages: list[ChatMessage], tools: list[ToolDefinition] | None = None) -> LlmResponse:
        if not self.api_key and not self.base_url.startswith("http://localhost") and not self.base_url.startswith("http://127.0.0.1"):
            raise LlmProviderError(f"{self.provider_name} API key 未配置")
        payload: dict[str, Any] = {"model": self.model, "messages": [m.model_dump() for m in messages]}
        if tools:
            payload["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}} for t in tools]
        headers = {"Content-Type": "application/json"}
        if self.api_key: headers["Authorization"] = f"Bearer {self.api_key}"
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(self.base_url + "/chat/completions", headers=headers, json=payload)
        if response.status_code >= 400:
            raise LlmProviderError(f"{self.provider_name} HTTP {response.status_code}")
        data = response.json()
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        return LlmResponse(text=message.get("content") or "", tool_calls=message.get("tool_calls") or [], raw=data, provider=self.provider_name, model=self.model)

    async def health(self) -> dict[str, Any]:
        return {"provider": self.provider_name, "model": self.model, "configured": bool(self.api_key or self.base_url.startswith(("http://localhost", "http://127.0.0.1")))}


class OpenAIResponsesProvider(LlmProvider):
    """OpenAI Responses-compatible adapter with an explicit endpoint.

    The endpoint is never inferred from a provider name. This allows a user to
    confirm a third-party Responses endpoint before any credential is entered.
    """
    def __init__(self, provider_name: str, model: str | None, api_key: str | None, endpoint: str | None):
        self.provider_name = provider_name
        self.model = model
        self.api_key = api_key
        self.endpoint = endpoint.rstrip("/") if endpoint else None

    async def chat(self, messages: list[ChatMessage], tools: list[ToolDefinition] | None = None) -> LlmResponse:
        if not self.endpoint or not self.model:
            raise LlmProviderError("Responses endpoint and model must be explicitly configured")
        if not self.api_key:
            raise LlmProviderError("Responses API key is not configured")
        input_items = [{"role": message.role, "content": [{"type": "input_text", "text": message.content}]} for message in messages]
        payload: dict[str, Any] = {"model": self.model, "input": input_items}
        if tools:
            payload["tools"] = [{"type": "function", "name": item.name, "description": item.description, "parameters": item.parameters} for item in tools]
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(self.endpoint, headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}, json=payload)
        if response.status_code >= 400:
            raise LlmProviderError(f"{self.provider_name} Responses HTTP {response.status_code}")
        data = response.json()
        text_parts: list[str] = []
        tool_calls: list[dict[str, Any]] = []
        if isinstance(data.get("output_text"), str):
            text_parts.append(data["output_text"])
        for item in data.get("output", []) or []:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "message":
                for content in item.get("content", []) or []:
                    if isinstance(content, dict) and content.get("type") in {"output_text", "text"} and isinstance(content.get("text"), str):
                        text_parts.append(content["text"])
            elif item.get("type") == "function_call":
                arguments = item.get("arguments", {})
                if isinstance(arguments, dict):
                    arguments = json.dumps(arguments, ensure_ascii=False)
                if isinstance(arguments, str):
                    tool_calls.append({"id": item.get("call_id") or item.get("id"), "type": "function", "function": {"name": item.get("name"), "arguments": arguments}})
        return LlmResponse(text="\n".join(part for part in text_parts if part), tool_calls=tool_calls, raw=data, provider=self.provider_name, model=self.model)


    async def health(self) -> dict[str, Any]:
        return {"provider": self.provider_name, "protocol": "responses", "model": self.model, "endpoint_configured": bool(self.endpoint), "configured": bool(self.endpoint and self.model and self.api_key)}
class AnthropicProvider(LlmProvider):
    def __init__(self, model: str, api_key: str | None): self.provider_name, self.model, self.api_key = "anthropic", model, api_key
    async def chat(self, messages: list[ChatMessage], tools: list[ToolDefinition] | None = None) -> LlmResponse:
        if not self.api_key: raise LlmProviderError("Claude API key 未配置")
        system = "\n".join(m.content for m in messages if m.role == "system")
        payload: dict[str, Any] = {"model": self.model, "max_tokens": 2048, "messages": [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]}
        if system: payload["system"] = system
        if tools: payload["tools"] = [{"name": t.name, "description": t.description, "input_schema": t.parameters} for t in tools]
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json=payload)
        if response.status_code >= 400: raise LlmProviderError(f"anthropic HTTP {response.status_code}")
        data = response.json(); text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
        return LlmResponse(text=text, raw=data, provider=self.provider_name, model=self.model)
    async def health(self) -> dict[str, Any]: return {"provider": self.provider_name, "model": self.model, "configured": bool(self.api_key)}

class GeminiProvider(LlmProvider):
    def __init__(self, model: str, api_key: str | None): self.provider_name, self.model, self.api_key = "gemini", model, api_key
    async def chat(self, messages: list[ChatMessage], tools: list[ToolDefinition] | None = None) -> LlmResponse:
        if not self.api_key: raise LlmProviderError("Gemini API key 未配置")
        contents = [{"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]} for m in messages if m.role != "system"]
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent", params={"key": self.api_key}, json={"contents": contents})
        if response.status_code >= 400: raise LlmProviderError(f"gemini HTTP {response.status_code}")
        data = response.json(); text = "".join(part.get("text", "") for part in ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts", []))
        return LlmResponse(text=text, raw=data, provider=self.provider_name, model=self.model)
    async def health(self) -> dict[str, Any]: return {"provider": self.provider_name, "model": self.model, "configured": bool(self.api_key)}


