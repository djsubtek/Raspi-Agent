import subprocess
from pathlib import Path

SAFE_PREFIXES = (
    "python",
    "pip",
    "ls",
    "cat",
    "sed",
    "grep",
    "rg",
    "pwd",
    "echo",
)

BLOCKED_TERMS = (
    "sudo",
    "rm -rf",
    "shutdown",
    "reboot",
    "mkfs",
)


def run_shell(cmd: str, allowed_root: Path) -> str:
    lowered = cmd.lower()
    if any(term in lowered for term in BLOCKED_TERMS):
        return f"Refused unsafe command: {cmd}"

    stripped = cmd.strip()
    if stripped and not stripped.startswith(SAFE_PREFIXES):
        return f"Refused command outside allowlist: {cmd}"

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=False,
            cwd=allowed_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        return result.stdout
    except Exception as exc:
        return f"Error running command: {exc}"
