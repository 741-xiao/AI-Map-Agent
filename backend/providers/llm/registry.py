from backend.core.config import settings
from backend.providers.llm.base import LlmProvider
from backend.providers.llm.providers import AnthropicProvider, GeminiProvider, OpenAICompatibleProvider, OpenAIResponsesProvider

def get_llm_provider() -> LlmProvider:
    if settings.disable_models:
        raise RuntimeError("Model providers are disabled by DISABLE_MODELS")
    name = settings.llm_provider.lower()
    protocol = settings.llm_protocol.lower()
    if protocol in {"responses", "response"}:
        explicit_model = settings.llm_model if "llm_model" in settings.model_fields_set else None
        explicit_endpoint = settings.llm_responses_url if "llm_responses_url" in settings.model_fields_set else None
        return OpenAIResponsesProvider(name, explicit_model, settings.llm_api_key, explicit_endpoint)
    if protocol not in {"chat_completions", "chat-completions"}:
        raise RuntimeError(f"Unsupported LLM protocol: {settings.llm_protocol}")
    if name in {"claude", "anthropic"}: return AnthropicProvider(settings.llm_model, settings.anthropic_api_key)
    if name == "gemini": return GeminiProvider(settings.llm_model, settings.gemini_api_key)
    if name == "deepseek": return OpenAICompatibleProvider("deepseek", settings.llm_model, settings.deepseek_api_key, settings.llm_base_url or "https://api.deepseek.com/v1")
    if name == "qwen": return OpenAICompatibleProvider("qwen", settings.llm_model, settings.qwen_api_key, settings.llm_base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1")
    if name == "ollama": return OpenAICompatibleProvider("ollama", settings.llm_model, None, settings.llm_base_url or settings.ollama_base_url + "/v1")
    return OpenAICompatibleProvider(name, settings.llm_model, settings.llm_api_key, settings.llm_base_url or "https://api.openai.com/v1")
