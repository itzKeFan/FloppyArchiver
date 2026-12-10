import argparse
import os
import re
import sys
from pathlib import Path

from . import __version__
from .app import run
from .config import default_archive_root, default_drive, settings
from .keyboard import raw_keys
from .terminal import alternate_screen, enable_windows_ansi
from .theme import DIM, RESET

DRIVE_ENV = "FLOPPY_ARCHIVER_DRIVE"
ARCHIVE_ENV = "FLOPPY_ARCHIVER_ROOT"
OVERWRITE_ENV = "FLOPPY_ARCHIVER_OVERWRITE"


def drive_path(text: str) -> Path:
    if sys.platform == "win32" and re.fullmatch(r"[A-Za-z]:", text):
        text += "/"
    return Path(text)


def env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="floppy-archiver",
        description="Copy floppy disks one after another into an archive folder.",
    )
    parser.add_argument(
        "-d", "--drive",
        type=drive_path,
        default=os.environ.get(DRIVE_ENV) or str(default_drive()),
        help=f"floppy drive or mount point to read from (default: {default_drive()}, env: {DRIVE_ENV})",
    )
    parser.add_argument(
        "-a", "--archive",
        type=Path,
        default=os.environ.get(ARCHIVE_ENV) or str(default_archive_root()),
        help=f"folder the disks are archived into (default: {default_archive_root()}, env: {ARCHIVE_ENV})",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        default=env_flag(OVERWRITE_ENV),
        help=f"overwrite files that already exist in the archive (env: {OVERWRITE_ENV}=1)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    settings.drive = args.drive
    settings.archive_root = args.archive.expanduser().resolve()
    settings.overwrite = args.overwrite
    enable_windows_ansi()
    try:
        with alternate_screen(), raw_keys():
            run()
    except KeyboardInterrupt:
        pass
    print(f"{DIM}Exited.{RESET}")
