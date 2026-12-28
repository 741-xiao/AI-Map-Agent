from __future__ import annotations

import httpx


class HttpClientPool:
    """Process-local connection pool for outbound provider requests."""

    _clients: dict[tuple[str, float], httpx.AsyncClient] = {}

    @classmethod
    def get(cls, base_url: str, timeout: float) -> httpx.AsyncClient:
        key = (base_url.rstrip("/"), timeout)
        client = cls._clients.get(key)
        if client is None or client.is_closed:
            client = httpx.AsyncClient(base_url=key[0], timeout=timeout)
            cls._clients[key] = client
        return client

    @classmethod
    async def close_all(cls) -> None:
        clients = list(cls._clients.values())
        cls._clients.clear()
        for client in clients:
            await client.aclose()
