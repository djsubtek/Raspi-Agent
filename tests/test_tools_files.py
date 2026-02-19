from pathlib import Path

from src.tools.files import apply_file_edit


def test_path_traversal_refused(tmp_path: Path):
    result = apply_file_edit(
        {"path": "../evil.txt", "action": "write", "content": "x"},
        tmp_path,
    )
    assert "Refused path traversal" in result


def test_backup_created_on_overwrite(tmp_path: Path):
    file_path = tmp_path / "a.txt"
    file_path.write_text("old", encoding="utf-8")

    result = apply_file_edit(
        {"path": "a.txt", "action": "write", "content": "new"},
        tmp_path,
    )

    assert result.startswith("write ->")
    assert file_path.read_text(encoding="utf-8") == "new"
    assert (tmp_path / "a.txt.bak").read_text(encoding="utf-8") == "old"
