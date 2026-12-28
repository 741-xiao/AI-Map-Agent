from __future__ import annotations
from typing import Any
import json
import httpx
from backend.core.config import settings

class McpError(RuntimeError):
    pass

class AmapMcpClient:
    """MCP Streamable HTTP client for the official AMap server.

    Endpoint and protocol are taken from AMap's official quick-start documentation.
    """
    def __init__(self, url: str | None = None, key: str | None = None, timeout: float | None = None):
        self.url = url or settings.amap_mcp_url
        self.key = key or settings.amap_mcp_key or settings.amap_web_key
        self.timeout = timeout or settings.amap_timeout_seconds
        self._request_id = 0
        self._tools: dict[str, dict[str, Any]] = {}

    def _next_id(self) -> int:
        self._request_id += 1
        return self._request_id

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any] | list[dict[str, Any]]:
        if not self.key:
            raise McpError("AMAP_MCP_KEY 或 AMAP_WEB_KEY 未配置")
        request_url = self.url + ("&" if "?" in self.url else "?") + "key=" + self.key
        headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(request_url, headers=headers, json=payload)
        if response.status_code >= 400:
            raise McpError(f"MCP HTTP {response.status_code}")
        content_type = response.headers.get("content-type", "")
        if "text/event-stream" in content_type:
            events: list[dict[str, Any]] = []
            for line in response.text.splitlines():
                if line.startswith("data:"):
                    data = line[5:].strip()
                    if data and data != "[DONE]":
                        events.append(json.loads(data))
            return events
        if not response.content:
            return {}
        return response.json()

    async def initialize(self) -> dict[str, Any] | list[dict[str, Any]]:
        result = await self._post({"jsonrpc": "2.0", "id": self._next_id(), "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "AI-Map-Agent", "version": "0.1.0"}}})
        await self._post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        return result

    async def list_tools(self) -> dict[str, Any] | list[dict[str, Any]]:
        await self.initialize()
        result = await self._post({"jsonrpc": "2.0", "id": self._next_id(), "method": "tools/list", "params": {}})
        payload = result[-1] if isinstance(result, list) and result else result
        if isinstance(payload, dict):
            tool_items = ((payload.get("result") or {}).get("tools") or [])
            self._tools = {item.get("name"): item for item in tool_items if isinstance(item, dict) and item.get("name")}
        return result

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any] | list[dict[str, Any]]:
        if not name or not isinstance(arguments, dict):
            raise McpError("工具名称和参数必须有效")
        if name not in self._tools:
            await self.list_tools()
        tool = self._tools.get(name)
        if tool:
            schema = tool.get("inputSchema") or tool.get("input_schema") or {}
            required = schema.get("required") or []
            missing = [field for field in required if field not in arguments]
            if missing:
                raise McpError(f"工具 {name} 缺少必填参数: {', '.join(missing)}")
            properties = schema.get("properties") or {}
            for field, value in arguments.items():
                expected = (properties.get(field) or {}).get("type")
                if expected == "string" and not isinstance(value, str):
                    raise McpError(f"工具参数 {field} 必须是字符串")
                if expected == "number" and not isinstance(value, (int, float)):
                    raise McpError(f"工具参数 {field} 必须是数字")
        return await self._post({"jsonrpc": "2.0", "id": self._next_id(), "method": "tools/call", "params": {"name": name, "arguments": arguments}})

    async def health(self) -> dict[str, Any]:
        result = await self.list_tools()
        return {"ok": True, "tools": result}


