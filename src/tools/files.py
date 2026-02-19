from pathlib import Path


def _resolve_safe_path(rel_path: str, allowed_root: Path) -> Path:
    candidate = (allowed_root / rel_path).resolve()
    root_resolved = allowed_root.resolve()
    if candidate == root_resolved:
        return candidate
    if root_resolved not in candidate.parents:
        raise ValueError(f"Refused path traversal: {rel_path}")
    return candidate


def apply_file_edit(edit: dict, allowed_root: Path) -> str:
    rel_path = edit.get("path", "")
    action = edit.get("action", "write")
    content = edit.get("content", "")

    if not rel_path:
        return "Refused empty path"

    try:
        full_path = _resolve_safe_path(rel_path, allowed_root)
    except ValueError as exc:
        return str(exc)

    full_path.parent.mkdir(parents=True, exist_ok=True)

    if action == "write" and full_path.exists():
        backup = full_path.with_suffix(full_path.suffix + ".bak")
        backup.write_text(full_path.read_text(encoding="utf-8"), encoding="utf-8")

    try:
        if action == "append":
            with open(full_path, "a", encoding="utf-8") as handle:
                handle.write(content)
        else:
            with open(full_path, "w", encoding="utf-8") as handle:
                handle.write(content)
        return f"{action} -> {full_path}"
    except Exception as exc:
        return f"Error editing {full_path}: {exc}"
