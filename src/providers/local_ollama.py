import requests


class LocalOllamaProvider:
    def __init__(self, url: str, model: str, timeout: int = 45):
        self.url = url
        self.model = model
        self.timeout = timeout

    def call(self, messages: list[dict]) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        response = requests.post(self.url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return (data.get("message") or {}).get("content", "")
