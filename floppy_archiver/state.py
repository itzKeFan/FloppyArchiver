from pathlib import Path
from types import SimpleNamespace

from .config import settings

subdir_parts: list[str] = []

stats = {"disks": 0, "files": 0, "bytes": 0, "errors": 0}

ui = {
    "reader": "EMPTY",
    "disk_num": 1,
    "banner": "",
    "banner_level": "info",
    "notice": "",
    "notice_level": "info",
    "files": None,
    "prompt": "",
    "edit": False,
    "cursor": 0,
    "grid_rows": 1,
}

last_disk: dict = {"num": 0, "files": [], "label": "", "counted": True, "tab": "", "merge": None}

session: dict = {
    "active": False,
    "folder": None,
    "phase": "scan",
    "parts": [],
    "edit": False,
    "cursor": 0,
    "picker": None,
    "pick": 0,
    "notice": "",
    "notice_level": "info",
}

runtime = SimpleNamespace(copying=False, disk_present=False, last_toggle=0.0)


def destination_root() -> Path:
    return settings.archive_root.joinpath(*subdir_parts)


def notify(text: str, level: str = "info") -> None:
    ui["notice"], ui["notice_level"] = text, level


def merge_notify(text: str, level: str = "info") -> None:
    session["notice"], session["notice_level"] = text, level


def last_disk_live() -> list[dict]:
    if last_disk["merge"] != (session["folder"] if session["active"] else None):
        return []
    return [rec for rec in last_disk["files"] if not rec["deleted"]]


def editable_indices() -> list[int]:
    if not last_disk_live() or not ui["files"]:
        return []
    recs = {id(rec) for rec in last_disk["files"]}
    return [i for i, entry in enumerate(ui["files"]) if entry.get("rec") is not None and id(entry["rec"]) in recs]


def mark_deleted(path: Path) -> None:
    for rec in last_disk["files"]:
        if rec["path"] == path:
            rec["deleted"] = True
