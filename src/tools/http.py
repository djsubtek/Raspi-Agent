from urllib.parse import urlparse

import requests


def http_get(url: str, allowed_domains: set[str] | None = None, timeout: int = 15) -> str:
    allowed_domains = allowed_domains or set()
    parsed = urlparse(url)

    if allowed_domains and parsed.netloc not in allowed_domains:
        return f"Refused domain: {parsed.netloc}"
    if not allowed_domains:
        return "Refused domain: allowlist empty"

    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text
