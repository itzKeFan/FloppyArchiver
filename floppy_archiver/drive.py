import os
import shutil
import sys
import time
from pathlib import Path
from typing import Callable

from .config import POLL_INTERVAL_SEC, READ_CHUNK, SKIP_DIRS, settings
from .files import discard
from .prompts import ask_key
from .state import runtime
from .theme import BOLD, RED, RESET, keys_line


def is_disk_ready(drive_path: Path) -> bool:
    try:
        if not drive_path.exists():
            return False
        if sys.platform != "win32" and not os.path.ismount(drive_path):
            return False
        next(drive_path.iterdir(), None)
        return True
    except OSError:
        return False


def drive_watcher() -> None:
    while True:
        if not runtime.copying:
            runtime.disk_present = is_disk_ready(settings.drive)
        time.sleep(POLL_INTERVAL_SEC)


def scan_disk_files(src_root: Path) -> list[Path]:
    found: list[Path] = []
    for root, dirs, files in os.walk(src_root):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS)
        rel_root = Path(root).relative_to(src_root)
        for filename in sorted(files):
            found.append(rel_root / filename)
    return found


def ask_read_error(src_file: Path, exc: OSError) -> str:
    removed = not is_disk_ready(settings.drive)
    reason = "The disk was removed while reading." if removed else f"{exc}"
    retry = "retry (insert the disk first)" if removed else "retry"
    prompt = (
        f"  {RED}{BOLD}Could not read {src_file}{RESET}\n"
        f"  {RED}{reason}{RESET}\n"
        + keys_line(("R", retry), ("S", "skip this file"), ("A", "stop reading this disk"))
    )
    return ask_key(prompt, "rsa")


def copy_file(src: Path, dst: Path, progress: Callable[[int], None] | None = None) -> str:
    if dst.exists() and not settings.overwrite:
        return "exists"
    tmp = dst.with_name(dst.name + ".partial")
    while True:
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            with src.open("rb") as f_in, tmp.open("wb") as f_out:
                done = 0
                if progress:
                    progress(0)
                while chunk := f_in.read(READ_CHUNK):
                    f_out.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done)
            shutil.copystat(src, tmp)
            os.replace(tmp, dst)
            return "copied"
        except OSError as exc:
            discard(tmp)
            choice = ask_read_error(src, exc)
            if choice == "s":
                return "failed"
            if choice == "a":
                return "aborted"
        except BaseException:
            discard(tmp)
            raise
