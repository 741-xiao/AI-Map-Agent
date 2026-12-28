from dataclasses import dataclass
from typing import Any

@dataclass
class GoogleProviderStatus:
    configured: bool = False
    reason: str = "Google Maps provider is not enabled for this deployment"

async def health() -> dict[str, Any]:
    status = GoogleProviderStatus()
    return {"configured": status.configured, "reason": status.reason}
