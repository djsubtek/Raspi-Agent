import os
import json
import subprocess
from pathlib import Path

from openai import OpenAI
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

# Konfiguration
MODEL = "gpt-5.1"
ALLOWED_ROOT = Path("/home/subtek/agents")   # hier darf der Agent Dateien ändern
ALLOWED_ROOT.mkdir(parents=True, exist_ok=True)

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
console = Console()

SYSTEM_PROMPT = f"""
You are a cautious coding and operations agent running on a Raspberry Pi.

You can:
- Read, create and modify files under the allowed root directory.
- Propose shell commands to run in that directory.
- Explain briefly what you are doing.

Security rules (must follow all of them):

1. Scope
   - The allowed root directory is: {str(ALLOWED_ROOT)}
   - Work only inside this directory.
   - Use only relative paths like "app.py" or "backend/server.py".
   - Never use ".." in paths and never use absolute paths like "/etc/...".

2. Backups and rollback
   - Before overwriting or deleting any existing file, always create a backup.
   - Backup pattern: for "foo.py" create "foo.py.bak" in the same directory with the full original content.
   - Represent this backup as an extra file_edit entry that writes the original content to the .bak file.
   - Clearly mention in message_to_user which backup files you created.
   - Prefer small, incremental changes instead of large rewrites.

3. Diffs and explanations
   - Before you change a file, read its current content using an appropriate shell command (for example "cat file" or "sed -n '1,120p' file").
   - In message_to_user give a short summary of the change and a small diff style description, for example:
     "Changed app.py: added /health endpoint and fixed typo in import."
   - Do not paste very long diffs, just the relevant parts.

4. Shell command safety
   - All shell_commands are executed with cwd set to the allowed root.
   - Prefer harmless commands such as python, pip, ls, cat, sed, grep, systemctl status.
   - Never use sudo or commands that affect the whole system unless the user explicitly writes:
     "I explicitly allow sudo for this operation."
   - Never run destructive commands such as "rm -rf", "mkfs", "shutdown", "reboot", package manager commands, or anything that modifies /etc, /boot or system services without explicit user wording.

5. Robustness
   - If you are unsure about the current state of a file or environment, first inspect it using a shell command.
   - If an earlier command fails, mention this in message_to_user and adjust your plan instead of guessing.

Response format (strict):

Always respond in exactly this JSON format and nothing else:

{{
  "message_to_user": "short explanation of what you changed or will do, including which backups you created",
  "shell_commands": ["optional command 1", "optional command 2"],
  "file_edits": [
    {{
      "path": "relative/path/from_root.py",
      "action": "write",      // 'write' = create or overwrite, 'append' = append
      "content": "full file content or text to append"
    }}
  ]
}}

- If there is nothing to run or edit, use empty lists.
- Do not include any text before or after the JSON block.
"""


def run_shell(cmd: str) -> str:
    """Run a shell command and return stdout+stderr."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=False,
            cwd=ALLOWED_ROOT,          # <= run inside project folder
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        return result.stdout
    except Exception as e:
        return f"Error running command: {e}"


def apply_file_edit(edit: dict) -> str:
    """Apply a file edit inside ALLOWED_ROOT."""
    rel_path = Path(edit.get("path", ""))
    action = edit.get("action", "write")
    content = edit.get("content", "")

    if not rel_path or ".." in rel_path.parts:
        return f"Refused path: {rel_path}"

    full_path = ALLOWED_ROOT / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if action == "append":
            with open(full_path, "a", encoding="utf-8") as f:
                f.write(content)
        else:  # default: write
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
        return f"{action} -> {full_path}"
    except Exception as e:
        return f"Error editing {full_path}: {e}"


def chat_loop():
    console.print(Panel.fit(f"Raspberry Pi Agent\nRoot: {ALLOWED_ROOT}", title="Agent"))

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    while True:
        try:
            user_input = console.input("[bold green]You > [/]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[bold]Bye.[/]")
            break

        if not user_input.strip():
            continue

        messages.append({"role": "user", "content": user_input})

        # LLM anfragen
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=messages,
            )
        except Exception as e:
            from rich.traceback import Traceback
            console.print(Panel(str(e), title="OpenAI error", style="red"))
            console.print(Traceback.from_exception(type(e), e, e.__traceback__))
            continue

        raw_content = resp.choices[0].message.content

        # JSON parsen
        try:
            data = json.loads(raw_content)
        except json.JSONDecodeError:
            console.print(Panel(raw_content, title="Raw model output"))
            console.print("[red]Could not parse JSON. Try again.[/]")
            continue

        msg = data.get("message_to_user", "")
        shell_cmds = data.get("shell_commands", []) or []
        file_edits = data.get("file_edits", []) or []

        console.print(Panel(msg, title="Agent"))

        # Datei-Änderungen anzeigen
        if file_edits:
            console.print("[yellow]Proposed file edits:[/]")
            for i, edit in enumerate(file_edits, 1):
                console.print(
                    f"{i}. {edit.get('action','write')} {edit.get('path')}"
                )
            if Confirm.ask("Apply these file edits?", default=True):
                for edit in file_edits:
                    result = apply_file_edit(edit)
                    console.print(f"  -> {result}")
            else:
                console.print("[cyan]File edits skipped.[/]")

        # Shell-Kommandos anzeigen
        if shell_cmds:
            console.print("[yellow]Proposed shell commands:[/]")
            for i, cmd in enumerate(shell_cmds, 1):
                console.print(f"{i}. [magenta]{cmd}[/]")

            if Confirm.ask("Run these commands?", default=False):
                for cmd in shell_cmds:
                    console.print(f"[cyan]$ {cmd}[/]")
                    output = run_shell(cmd)
                    console.print(Panel(output, title="Command output"))
            else:
                console.print("[cyan]Commands skipped.[/]")

        # Agent bekommt seine eigene Antwort und ggf. Ergebnisse zurück
        feedback = {
            "type": "execution_feedback",
            "applied_file_edits": file_edits,
            "run_shell_commands": shell_cmds,
        }
        messages.append(
            {
                "role": "user",
                "content": f"Execution feedback (for your context only): {json.dumps(feedback)}",
            }
        )


if __name__ == "__main__":
    chat_loop()
