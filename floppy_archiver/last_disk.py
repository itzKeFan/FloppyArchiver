import shutil
from pathlib import Path

from .config import settings
from .files import normalize_subdir, prune_empty_dirs, remove_file
from .merging import forget_part, renumber_parts
from .prompts import ask_key, ask_new_name, ask_text
from .state import editable_indices, last_disk, last_disk_live, notify, session, ui
from .theme import BOLD, DIM, RED, RESET


def delete_rec(rec: dict) -> bool:
    if not remove_file(rec["path"], counted=last_disk["counted"]):
        return False
    forget_part(rec["path"])
    rec["deleted"] = True
    return True


def move_rec(rec: dict, target: Path) -> bool:
    if target == rec["path"]:
        return True
    if target.exists() and not settings.overwrite:
        return False
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(rec["path"]), str(target))
    except OSError:
        return False
    prune_empty_dirs(rec["path"].parent, settings.archive_root)
    rec["path"] = target
    return True


def ask_move_folder(what: str) -> list[str] | None:
    text = ask_text(
        f"  {BOLD}Move {what} to folder{RESET} "
        f"{DIM}(Enter move, Esc cancel, Tab = {last_disk['tab']}){RESET}: ",
        tab_text=last_disk["tab"],
    )
    return None if text is None else normalize_subdir(text)


def remove_last_disk() -> None:
    files, label = last_disk_live(), last_disk["label"]
    if not files:
        notify("Nothing to delete: no files were copied from the last disk.", "info")
        return
    answer = ask_key(f"  {RED}{BOLD}Delete {len(files)} file(s) of {label}?{RESET} {DIM}[y/N]{RESET} ")
    if answer != "y":
        notify("Nothing deleted.", "info")
        return
    kept = [rec for rec in files if not delete_rec(rec)]
    if session["active"]:
        renumber_parts()
    deleted = len(files) - len(kept)
    if kept:
        notify(f"Deleted {deleted} file(s) of {label}, {len(kept)} could not be deleted.", "error")
    else:
        notify(f"Deleted all {deleted} file(s) of {label}.", "ok")


def move_last_disk() -> None:
    files, label = last_disk_live(), last_disk["label"]
    if not files:
        notify("Nothing to move: no files were copied from the last disk.", "info")
        return
    parts = ask_move_folder(f"all {len(files)} file(s) of {label}")
    if parts is None:
        return
    target_root = settings.archive_root.joinpath(*parts)
    moved, failed = 0, 0
    for rec in files:
        if move_rec(rec, target_root / rec["rel"]):
            rec["moved"] = None
            moved += 1
        else:
            failed += 1
    where = " / ".join(parts) or "the archive root"
    if failed:
        notify(f"Moved {moved} file(s) of {label} to {where}, {failed} could not be moved.", "error")
    else:
        notify(f"Moved {moved} file(s) of {label} to {where}.", "ok")


def start_file_edit() -> None:
    indices = editable_indices()
    if not indices:
        if last_disk_live():
            notify(f"{last_disk['label']} has no list to edit: use D or V for it.", "info")
        else:
            notify("No files of the last disk to edit.", "info")
        return
    ui.update(edit=True, cursor=indices[0])
    notify("")


def rename_rec(rec: dict) -> None:
    new = ask_new_name(rec["path"].name, rec["path"].name, rec["path"].parent, notify)
    if new is None:
        return
    target = rec["path"].with_name(new)
    try:
        rec["path"].rename(target)
    except OSError as exc:
        notify(f"Could not rename {rec['path'].name}: {exc}", "error")
        return
    old = rec["path"].name
    rec["path"] = target
    rec["rel"] = rec["rel"].with_name(new)
    notify(f"Renamed {old} to {new}.", "ok")


def move_one_rec(rec: dict) -> None:
    parts = ask_move_folder(rec["path"].name)
    if parts is None:
        return
    where = " / ".join(parts) or "archive root"
    if move_rec(rec, settings.archive_root.joinpath(*parts) / rec["path"].name):
        rec["moved"] = where
        notify(f"Moved {rec['path'].name} to {where}.", "ok")
    else:
        notify(f"Could not move {rec['path'].name} to {where} (a file with that name may already be there).",
               "error")


def delete_one_rec(rec: dict) -> None:
    name = rec["path"].name
    if delete_rec(rec):
        notify(f"Deleted {name}.", "ok")
    else:
        notify(f"Could not delete {name}.", "error")


def move_cursor(indices: list[int], cur: int, k: str) -> None:
    if k in ("UP", "DOWN"):
        pos = indices.index(cur) + (-1 if k == "UP" else 1)
        ui["cursor"] = indices[max(0, min(len(indices) - 1, pos))]
        return
    target = cur + (-1 if k == "LEFT" else 1) * ui["grid_rows"]
    if 0 <= target < len(ui["files"]):
        ui["cursor"] = min(indices, key=lambda i: abs(i - target))


REC_ACTIONS = {"r": rename_rec, "m": move_one_rec, "d": delete_one_rec}


def file_edit_key(k: str) -> None:
    indices = editable_indices()
    if not indices:
        ui["edit"] = False
        return
    cur = ui["cursor"] if ui["cursor"] in indices else indices[0]
    rec = ui["files"][cur]["rec"]
    if k in ("UP", "DOWN", "LEFT", "RIGHT"):
        move_cursor(indices, cur, k)
    elif k in ("e", "ESC"):
        ui["edit"] = False
    elif k in REC_ACTIONS:
        if rec["deleted"]:
            notify(f"{rec['path'].name} is already deleted.", "info")
        else:
            REC_ACTIONS[k](rec)
