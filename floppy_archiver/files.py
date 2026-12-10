from pathlib import Path

from .config import settings
from .state import session, stats

SIZE_WIDTH = 11


def file_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def source_size(path: Path) -> int | None:
    try:
        return path.stat().st_size
    except OSError:
        return None


def fmt_size(num_bytes: int | None) -> str:
    if num_bytes is None:
        return "?"
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):,.2f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:,.2f} KB"
    return f"{num_bytes} B"


def discard(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def prune_empty_dirs(start: Path, stop: Path) -> None:
    while start != stop and stop in start.parents:
        try:
            start.rmdir()
        except OSError:
            break
        start = start.parent


def normalize_subdir(text: str) -> list[str]:
    parts = [p.strip().rstrip(".") for p in text.replace("\\", "/").split("/")]
    return [p for p in parts if p and p not in (".", "..")]


def remove_file(path: Path, counted: bool) -> bool:
    size = file_size(path)
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        return False
    if counted:
        stats["files"] -= 1
        stats["bytes"] -= size
    in_session = session["active"] and session["folder"] in path.parents
    prune_empty_dirs(path.parent, session["folder"] if in_session else settings.archive_root)
    return True
