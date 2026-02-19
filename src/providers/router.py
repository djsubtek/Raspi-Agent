import json


UNCERTAIN_MARKERS = (
    "uncertain",
    "not sure",
    "insufficient",
)

USER_ESCALATION_KEYWORDS = (
    "final",
    "production",
    "customer-ready",
)


class ProviderRouter:
    def __init__(self, local_provider, remote_provider):
        self.local_provider = local_provider
        self.remote_provider = remote_provider

    def call(self, messages: list[dict], context: dict | None = None) -> tuple[str, str]:
        context = context or {}
        user_text = (context.get("user_text") or "").lower()
        tool_errors = int(context.get("tool_errors", 0))
        step = int(context.get("step", 0))
        max_steps = max(int(context.get("max_steps", 1)), 1)

        if any(keyword in user_text for keyword in USER_ESCALATION_KEYWORDS):
            return self.remote_provider.call(messages), "remote"

        if tool_errors >= 2 or step > max_steps / 2:
            return self.remote_provider.call(messages), "remote"

        parse_errors = 0
        for _ in range(3):
            raw = self.local_provider.call(messages)
            lowered = raw.lower()
            if any(marker in lowered for marker in UNCERTAIN_MARKERS):
                return self.remote_provider.call(messages), "remote"
            try:
                json.loads(raw)
                return raw, "local"
            except json.JSONDecodeError:
                parse_errors += 1
                if parse_errors >= 3:
                    return self.remote_provider.call(messages), "remote"

        return self.remote_provider.call(messages), "remote"
