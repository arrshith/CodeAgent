from __future__ import annotations

from pathlib import Path

from langchain.tools import tool

from .config import SETTINGS

PROJECT_ROOT = SETTINGS.project_root.resolve()


def safe_path_for_project(path: str) -> Path:
    """Resolve a relative path and ensure it remains inside PROJECT_ROOT."""
    candidate = (PROJECT_ROOT / path).resolve()
    try:
        candidate.relative_to(PROJECT_ROOT)
    except ValueError as exc:
        raise ValueError("Attempt to access path outside project root") from exc
    return candidate


@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file inside the project root."""
    file_path = safe_path_for_project(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Atomic replace avoids partially written files if the process is interrupted.
    temp_path = file_path.with_suffix(f"{file_path.suffix}.tmp")
    temp_path.write_text(content, encoding="utf-8")
    temp_path.replace(file_path)

    return f"WROTE:{file_path.relative_to(PROJECT_ROOT)}"


@tool
def read_file(path: str) -> str:
    """Read and return file content from the project root."""
    file_path = safe_path_for_project(path)
    if not file_path.exists():
        return ""
    return file_path.read_text(encoding="utf-8")


@tool
def get_current_directory() -> str:
    """Return the absolute generated project directory."""
    return str(PROJECT_ROOT)


@tool
def list_files(directory: str = ".") -> str:
    """List all files under a directory inside the project root."""
    dir_path = safe_path_for_project(directory)
    if not dir_path.exists():
        return f"ERROR: {directory} does not exist"
    if not dir_path.is_dir():
        return f"ERROR: {directory} is not a directory"

    files = [
        str(path.relative_to(PROJECT_ROOT))
        for path in sorted(dir_path.rglob("*"))
        if path.is_file()
    ]
    return "\n".join(files) if files else "No files found."


def init_project_root() -> str:
    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
    return str(PROJECT_ROOT)
