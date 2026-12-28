import re

_SECRET_KEYS = re.compile(r"(key|token|secret|password|authorization)", re.IGNORECASE)

def redact_mapping(values: dict) -> dict:
    return {name: "[REDACTED]" if _SECRET_KEYS.search(name) else value for name, value in values.items()}
