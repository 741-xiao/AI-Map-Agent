from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel, Field

class ChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant|tool)$")
    content: str

class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)

class LlmResponse(BaseModel):
    text: str = ""
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)
    provider: str
    model: str

class LlmProvider(ABC):
    provider_name: str
    model: str
    @abstractmethod
    async def chat(self, messages: list[ChatMessage], tools: list[ToolDefinition] | None = None) -> LlmResponse: ...
    @abstractmethod
    async def health(self) -> dict[str, Any]: ...
