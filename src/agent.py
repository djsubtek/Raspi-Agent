import json

from src.config import load_config
from src.providers.local_ollama import LocalOllamaProvider
from src.providers.openai_remote import OpenAIRemoteProvider
from src.providers.router import ProviderRouter
from src.tools.files import apply_file_edit
from src.tools.shell import run_shell

try:
    from rich.console import Console
    from rich.panel import Panel

    RICH_AVAILABLE = True
except Exception:
    RICH_AVAILABLE = False

    class Panel:  # type: ignore
        def __init__(self, text: str, title: str | None = None, style: str | None = None):
            self.text = f"[{title}] {text}" if title else text

    class Console:  # type: ignore
        def print(self, message):
            if hasattr(message, "text"):
                print(message.text)
            else:
                print(message)

        def input(self, prompt: str) -> str:
            return input(prompt)


SYSTEM_PROMPT_TEMPLATE = """
You are a cautious coding and operations agent running on a Raspberry Pi.

You can:
- Read, create and modify files under the allowed root directory.
- Propose shell commands to run in that directory.
- Explain briefly what you are doing.

Security rules (must follow all of them):

1. Scope
   - The allowed root directory is: {allowed_root}
   - Work only inside this directory.
   - Use only relative paths like "app.py" or "backend/server.py".
   - Never use ".." in paths and never use absolute paths like "/etc/...".

2. Backups and rollback
   - Before overwriting or deleting any existing file, always create a backup.
   - Backup pattern: for "foo.py" create "foo.py.bak" in the same directory with the full original content.
   - Represent this backup as an extra file_edit entry that writes the original content to the .bak file.
   - Clearly mention in message_to_user which backup files you created.
   - Prefer small, incremental changes instead of large rewrites.

Response format (strict):

Always respond in exactly this JSON format and nothing else:

{{
  "message_to_user": "short explanation",
  "shell_commands": ["optional command 1"],
  "file_edits": [
    {{
      "path": "relative/path/from_root.py",
      "action": "write",
      "content": "full file content"
    }}
  ]
}}

- If there is nothing to run or edit, use empty lists.
"""


def _ask_yes_no(prompt: str, default: bool) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    value = input(f"{prompt} {suffix} ").strip().lower()
    if not value:
        return default
    return value in {"y", "yes"}


def chat_loop() -> None:
    config = load_config()
    console = Console()

    local_provider = LocalOllamaProvider(config.ollama_url, config.local_model)
    remote_provider = OpenAIRemoteProvider(config.openai_model)
    router = ProviderRouter(local_provider, remote_provider)

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(allowed_root=str(config.allowed_root))
    console.print(Panel(f"Raspberry Pi Agent\nRoot: {config.allowed_root}", title="Agent"))

    messages = [{"role": "system", "content": system_prompt}]
    tool_errors = 0

    for step in range(1, config.max_steps + 1):
        try:
            user_input = console.input("You > ")
        except (EOFError, KeyboardInterrupt):
            console.print("\nBye.")
            break

        if not user_input.strip():
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            raw_content, source = router.call(
                messages,
                context={
                    "user_text": user_input,
                    "tool_errors": tool_errors,
                    "step": step,
                    "max_steps": config.max_steps,
                },
            )
        except Exception as exc:
            console.print(Panel(str(exc), title="Provider error", style="red"))
            continue

        try:
            data = json.loads(raw_content)
        except json.JSONDecodeError:
            console.print(Panel(raw_content, title=f"Raw model output ({source})"))
            console.print("Could not parse JSON.")
            continue

        msg = data.get("message_to_user", "")
        shell_cmds = data.get("shell_commands", []) or []
        file_edits = data.get("file_edits", []) or []
        console.print(Panel(f"[{source}] {msg}", title="Agent"))

        if file_edits:
            console.print("Proposed file edits:")
            for idx, edit in enumerate(file_edits, 1):
                console.print(f"{idx}. {edit.get('action', 'write')} {edit.get('path')}")
            if _ask_yes_no("Apply these file edits?", True):
                for edit in file_edits:
                    result = apply_file_edit(edit, config.allowed_root)
                    if result.startswith("Error") or result.startswith("Refused"):
                        tool_errors += 1
                    console.print(f"  -> {result}")

        if shell_cmds:
            console.print("Proposed shell commands:")
            for idx, cmd in enumerate(shell_cmds, 1):
                console.print(f"{idx}. {cmd}")
            if _ask_yes_no("Run these commands?", False):
                for cmd in shell_cmds[: config.max_tool_calls]:
                    output = run_shell(cmd, config.allowed_root)
                    if output.startswith("Refused") or output.startswith("Error"):
                        tool_errors += 1
                    console.print(Panel(output, title="Command output"))

        feedback = {
            "type": "execution_feedback",
            "applied_file_edits": file_edits,
            "run_shell_commands": shell_cmds,
            "source": source,
            "tool_errors": tool_errors,
        }
        messages.append(
            {
                "role": "user",
                "content": f"Execution feedback (context only): {json.dumps(feedback)}",
            }
        )


def main() -> None:
    chat_loop()


if __name__ == "__main__":
    main()
