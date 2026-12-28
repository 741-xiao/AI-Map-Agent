from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore")
    app_name: str = "AI Map Agent"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    amap_web_key: str | None = Field(default=None, alias="AMAP_WEB_KEY")
    amap_mcp_key: str | None = Field(default=None, alias="AMAP_MCP_KEY")
    amap_mcp_url: str = "https://mcp.amap.com/mcp"
    amap_timeout_seconds: float = 12.0
    llm_provider: str = "openai"
    llm_protocol: str = "chat_completions"
    disable_models: bool = Field(default=False, alias="DISABLE_MODELS")
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_responses_url: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    deepseek_api_key: str | None = None
    qwen_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434"
    memory_db_path: str = "data/memory.db"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

settings = Settings()

