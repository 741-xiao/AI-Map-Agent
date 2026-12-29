import pytest
from backend.providers.llm.base import ChatMessage, ToolDefinition
from backend.providers.llm.providers import LlmProviderError, OpenAIResponsesProvider

class FakeResponse:
    def __init__(self, status_code, payload): self.status_code, self._payload = status_code, payload
    def json(self): return self._payload

class FakeClient:
    def __init__(self, response): self.response = response; self.payload = None
    async def __aenter__(self): return self
    async def __aexit__(self, *args): return False
    async def post(self, endpoint, headers, json): self.payload = (endpoint, headers, json); return self.response

@pytest.mark.asyncio
async def test_responses_text_and_function_call_are_normalized(monkeypatch):
    fake = FakeClient(FakeResponse(200, {"output": [
        {"type": "message", "content": [{"type": "output_text", "text": "计划已提取"}]},
        {"type": "function_call", "call_id": "call-1", "name": "plan_map_task", "arguments": {"keyword": "饭店"}},
    ]}))
    monkeypatch.setattr("backend.providers.llm.providers.httpx.AsyncClient", lambda **kwargs: fake)
    provider = OpenAIResponsesProvider("vanyo", "gpt-6.1-sol", "secret-not-used", "https://example.invalid/responses")
    result = await provider.chat([ChatMessage(role="user", content="找饭店")], [ToolDefinition(name="plan_map_task", description="plan", parameters={"type": "object"})])
    assert result.text == "计划已提取"
    assert result.tool_calls[0]["function"]["name"] == "plan_map_task"
    assert result.tool_calls[0]["function"]["arguments"] == '{"keyword": "饭店"}'
    assert fake.payload[0] == "https://example.invalid/responses"
    assert fake.payload[2]["tools"][0]["type"] == "function"

@pytest.mark.asyncio
async def test_responses_requires_explicit_endpoint_and_model():
    provider = OpenAIResponsesProvider("vanyo", None, "unused", None)
    health = await provider.health()
    assert health["configured"] is False
    with pytest.raises(LlmProviderError):
        await provider.chat([], None)

@pytest.mark.asyncio
async def test_responses_http_error_is_reported(monkeypatch):
    fake = FakeClient(FakeResponse(401, {"error": "unauthorized"}))
    monkeypatch.setattr("backend.providers.llm.providers.httpx.AsyncClient", lambda **kwargs: fake)
    provider = OpenAIResponsesProvider("vanyo", "gpt-6.1-sol", "secret-not-used", "https://example.invalid/responses")
    with pytest.raises(LlmProviderError):
        await provider.chat([ChatMessage(role="user", content="x")])

@pytest.mark.parametrize("protocol", ["responses", "response"])
async def test_responses_registry_does_not_treat_default_model_as_explicit(protocol):
    from backend.core.config import settings
    from backend.providers.llm.registry import get_llm_provider
    old = (settings.llm_protocol, settings.llm_responses_url, settings.llm_api_key, settings.__pydantic_fields_set__.copy())
    try:
        settings.llm_protocol = protocol
        settings.llm_responses_url = "https://example.invalid/responses"
        settings.llm_api_key = "test-only"
        object.__setattr__(settings, "__pydantic_fields_set__", {"llm_protocol", "llm_responses_url", "llm_api_key"})
        provider = get_llm_provider()
        assert provider.model is None
        assert (await provider.health())["configured"] is False
    finally:
        settings.llm_protocol, settings.llm_responses_url, settings.llm_api_key, fields = old
        object.__setattr__(settings, "__pydantic_fields_set__", fields)

