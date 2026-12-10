import threading
import time

from .config import KEY_POLL_SEC, SETTLE_SEC, settings
from .controller import handle_keys
from .drive import drive_watcher, is_disk_ready
from .reader import read_disk
from .render import render
from .state import runtime, stats, ui


def wait_for_disk(present: bool) -> None:
    while runtime.disk_present != present:
        handle_keys()
        time.sleep(KEY_POLL_SEC)


def run() -> None:
    settings.archive_root.mkdir(parents=True, exist_ok=True)
    runtime.disk_present = is_disk_ready(settings.drive)
    threading.Thread(target=drive_watcher, daemon=True).start()
    while True:
        disk_num = stats["disks"] + 1
        ui.update(reader="EMPTY", disk_num=disk_num, files=None,
                  banner=f"Insert Disk #{disk_num:03d} into {settings.drive}", banner_level="info")
        render()
        wait_for_disk(True)
        time.sleep(SETTLE_SEC)
        read_disk(disk_num)
        wait_for_disk(False)
