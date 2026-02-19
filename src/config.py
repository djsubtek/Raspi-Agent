import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class AgentConfig:
    allowed_root: Path
    ollama_url: str
    local_model: str
    openai_model: str
    max_steps: int
    max_tool_calls: int


DEFAULTS = {
    "ALLOWED_ROOT": "/tmp/raspi-agent-workspace",
    "OLLAMA_URL": "http://127.0.0.1:11434/api/chat",
    "LOCAL_MODEL": "llama3.1",
    "OPENAI_MODEL": "gpt-5.1",
    "MAX_STEPS": "12",
    "MAX_TOOL_CALLS": "8",
}


def _parse_simple_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}

    try:
        import yaml  # type: ignore

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            return {}
        return {str(k): v for k, v in data.items()}
    except Exception:
        data: dict[str, Any] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or ":" not in stripped:
                continue
            key, value = stripped.split(":", 1)
            data[key.strip()] = value.strip().strip("\"'")
        return data


def _load_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        values[k.strip()] = v.strip().strip("\"'")
    return values


def load_config() -> AgentConfig:
    root = Path(__file__).resolve().parent.parent
    yaml_values = _parse_simple_yaml(root / "config" / "config.yaml")
    env_values = _load_env_file(root / ".env")

    def _get(name: str) -> str:
        if os.environ.get(name):
            return os.environ[name]
        if name in env_values:
            return env_values[name]
        if name in yaml_values and yaml_values[name] is not None:
            return str(yaml_values[name])
        return DEFAULTS[name]

    cfg = AgentConfig(
        allowed_root=Path(_get("ALLOWED_ROOT")).expanduser(),
        ollama_url=_get("OLLAMA_URL"),
        local_model=_get("LOCAL_MODEL"),
        openai_model=_get("OPENAI_MODEL"),
        max_steps=int(_get("MAX_STEPS")),
        max_tool_calls=int(_get("MAX_TOOL_CALLS")),
    )
    cfg.allowed_root.mkdir(parents=True, exist_ok=True)
    return cfg
