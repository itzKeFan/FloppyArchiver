import sys
from dataclasses import dataclass, field
from pathlib import Path

POLL_INTERVAL_SEC = 0.8
KEY_POLL_SEC = 0.05
SETTLE_SEC = 0.4
READ_CHUNK = 16 * 1024
PROGRESS_REDRAW_SEC = 0.15
TOGGLE_DEBOUNCE_SEC = 0.6
SKIP_DIRS = {"system volume information", ".trashes", ".spotlight-v100", ".fseventsd"}
MERGE_PREFIX = "merge_"
TEMP_SUFFIXES = (".partial", ".merging", ".swap")
INVALID_PATH_CHARS = set('<>:"|?*')
STAMP_FORMAT = "%H%M_%d%m%y"


def default_drive() -> Path:
    if sys.platform == "win32":
        return Path("A:/")
    if sys.platform == "darwin":
        return Path("/Volumes/NO NAME")
    return Path("/media/floppy")


def default_archive_root() -> Path:
    return Path.home() / "FloppyArchive"


@dataclass
class Settings:
    drive: Path = field(default_factory=default_drive)
    archive_root: Path = field(default_factory=default_archive_root)
    overwrite: bool = False


settings = Settings()
