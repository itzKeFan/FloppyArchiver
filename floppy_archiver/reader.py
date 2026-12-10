import time
from pathlib import Path
from typing import Callable

from .config import PROGRESS_REDRAW_SEC, STAMP_FORMAT, settings
from .controller import handle_keys
from .drive import copy_file, scan_disk_files
from .files import file_size, source_size
from .merging import add_part, part_file
from .render import render
from .state import destination_root, last_disk, merge_notify, runtime, session, stats, ui
from .theme import FILE_MARKS


def store_file(src: Path, rel: Path, dest: Path, disk_num: int,
               progress: Callable[[int], None] | None = None) -> tuple[str, Path]:
    if not session["active"]:
        dst = dest / rel
        return copy_file(src, dst, progress), dst
    part_path = part_file(len(session["parts"]), rel.name)
    result = copy_file(src, part_path, progress)
    if result == "copied":
        add_part(rel.name, part_path, disk=disk_num, counted=True)
    return result, part_path


def read_progress(entry: dict) -> Callable[[int], None]:
    last = [0.0]

    def update(done: int) -> None:
        entry["done"] = done
        now = time.monotonic()
        if now - last[0] >= PROGRESS_REDRAW_SEC:
            last[0] = now
            render()
            handle_keys()

    return update


def copy_entries(entries: list[dict], dest: Path, disk_num: int) -> None:
    for i, entry in enumerate(entries):
        entry["state"] = "reading"
        ui.update(banner=f"Reading Disk #{disk_num:03d}... ({i + 1}/{len(entries)})", banner_level="info")
        render()
        handle_keys()
        result, path = store_file(settings.drive / entry["rel"], entry["rel"], dest, disk_num,
                                  progress=read_progress(entry))
        entry.pop("done", None)
        entry["state"] = "failed" if result == "aborted" else result
        if result == "copied":
            stats["files"] += 1
            stats["bytes"] += file_size(path)
            entry["rec"] = {"path": path, "rel": entry["rel"], "orig": entry["rel"], "moved": None,
                            "deleted": False}
            last_disk["files"].append(entry["rec"])
        elif result in ("failed", "aborted"):
            stats["errors"] += 1
        if result == "aborted":
            for rest in entries[i + 1:]:
                rest["state"] = "skipped"
            return


def show_summary(entries: list[dict], disk_num: int) -> None:
    count = {s: sum(1 for e in entries if e["state"] == s) for s in FILE_MARKS}
    summary = [f"{count['copied']} copied"]
    if count["exists"]:
        summary.append(f"{count['exists']} already there")
    if count["failed"]:
        summary.append(f"{count['failed']} failed")
    if count["skipped"]:
        summary.append(f"{count['skipped']} not read")
    level = "error" if count["failed"] or count["skipped"] else "ok"
    ui.update(banner=f"Disk #{disk_num:03d} done: {', '.join(summary)}. Remove the disk.", banner_level=level)
    render()


def read_disk(disk_num: int) -> None:
    ui.update(reader="ACTIVE", disk_num=disk_num, notice="", files=[], edit=False, cursor=0)
    session.update(edit=False, picker=None)
    if session["active"]:
        merge_notify("")
    try:
        rels = scan_disk_files(settings.drive)
    except OSError as exc:
        stats["errors"] += 1
        ui.update(banner=f"Could not read Disk #{disk_num:03d}: {exc}. Remove the disk.", banner_level="error",
                  files=None)
        render()
        return
    entries = [{"name": str(rel), "rel": rel, "state": "waiting", "size": source_size(settings.drive / rel)}
               for rel in rels]
    ui["files"] = entries
    last_disk.update(num=disk_num, files=[], label=f"Disk #{disk_num:03d}", counted=True,
                     tab=f"{disk_num:03d}_{time.strftime(STAMP_FORMAT)}",
                     merge=session["folder"] if session["active"] else None)
    dest = destination_root()
    runtime.copying = True
    try:
        copy_entries(entries, dest, disk_num)
    finally:
        runtime.copying = False
    stats["disks"] += 1
    show_summary(entries, disk_num)
