# Raspi Agent

Local-first Agent CLI für Raspberry-Pi-nahe Workflows.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install openai requests pyyaml pytest rich
```

Optional kannst du statt `rich` auch ohne Rich laufen; die CLI hat einen Fallback.

## Konfiguration

Konfiguration über `config/config.yaml`, `.env` oder Environment-Variablen (Prio: ENV > .env > YAML):

- `ALLOWED_ROOT`
- `OLLAMA_URL`
- `LOCAL_MODEL`
- `OPENAI_MODEL`
- `MAX_STEPS`
- `MAX_TOOL_CALLS`

Beispiel liegt in `config/config.yaml`.

## Ollama

Stelle sicher, dass Ollama lokal läuft:

```bash
ollama serve
ollama pull llama3.1
```

Default-Endpunkt: `http://127.0.0.1:11434/api/chat`.

## Run

```bash
python -m src.cli
```

## Security

- Local-first Provider-Routing mit Escalation zu OpenAI nur bei Regeln (Uncertainty, Parse-Fehler, Tool-Fehler, Keywords).
- Shell-Tool mit Allowlist und Blocklist (`sudo` & destruktive Kommandos blockiert).
- Files-Tool blockt Path Traversal und erstellt `.bak`, bevor bestehende Dateien überschrieben werden.
- HTTP-Tool nutzt Domain-Allowlist (Default: deny-all).

## Tests

```bash
pytest -q
```
